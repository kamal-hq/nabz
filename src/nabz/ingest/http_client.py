"""Polite HTTP client with robots.txt compliance, throttling, and disk caching."""

from __future__ import annotations

import hashlib
import ipaddress
import json
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

from nabz.paths import RAW_DATA_DIR

DEFAULT_USER_AGENT = (
    "NabzResearchBot/0.1 (Educational PSX market intelligence portfolio project; <=1 req/s)"
)


@dataclass(frozen=True)
class FetchResult:
    """Result of a polite HTTP GET request."""

    url: str
    status_code: int | None
    content: bytes | None
    from_cache: bool
    blocked_by_robots: bool
    error: str | None = None

    @property
    def ok(self) -> bool:
        """Return True if request succeeded with HTTP 200 and content."""
        return (
            not self.blocked_by_robots
            and self.error is None
            and self.status_code == 200
            and self.content is not None
        )

    def text(self, encoding: str = "utf-8") -> str:
        """Decode content bytes safely."""
        if self.content is None:
            return ""
        return self.content.decode(encoding, errors="replace")

    def json(self) -> object:
        """Parse response content as JSON."""
        return json.loads(self.text())


class PoliteClient:
    """HTTP client enforcing robots.txt, <=1 req/s rate limiting, and disk cache."""

    def __init__(
        self,
        cache_dir: Path = RAW_DATA_DIR,
        user_agent: str = DEFAULT_USER_AGENT,
        min_interval_seconds: float = 1.05,
        timeout_seconds: float = 20.0,
        max_response_bytes: int = 10 * 1024 * 1024,
        allow_private_hosts: bool = False,
        session: requests.Session | None = None,
    ) -> None:
        self.cache_dir = cache_dir
        self.user_agent = user_agent
        self.min_interval_seconds = min_interval_seconds
        self.timeout_seconds = timeout_seconds
        self.max_response_bytes = max_response_bytes
        self.allow_private_hosts = allow_private_hosts
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": self.user_agent})
        self._last_request_ts: float = 0.0
        self._robots_cache: dict[str, RobotFileParser | None] = {}

    def _validate_url(self, url: str) -> str | None:
        """Return an error reason if URL scheme or host violates SSRF guardrails."""
        parsed = urlparse(url)
        if parsed.scheme.lower() not in {"http", "https"}:
            return f"Blocked unsupported URL scheme: {parsed.scheme or 'none'}"
        host = (parsed.hostname or "").strip().lower()
        if not host:
            return "Blocked URL with empty host"
        if self.allow_private_hosts:
            return None
        if host == "localhost" or host.endswith(".local") or host.endswith(".internal"):
            return f"Blocked internal/local host: {host}"
        try:
            ip_obj = ipaddress.ip_address(host)
        except ValueError:
            return None
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        ):
            return f"Blocked non-public IP address: {host}"
        return None

    def _read_bounded_content(self, resp: object) -> tuple[bytes | None, str | None]:
        """Read HTTP response bytes up to max_response_bytes."""
        iter_fn = getattr(resp, "iter_content", None)
        if callable(iter_fn):
            chunks: list[bytes] = []
            total = 0
            for chunk in iter_fn(chunk_size=65536):
                if not chunk:
                    continue
                total += len(chunk)
                if total > self.max_response_bytes:
                    close_fn = getattr(resp, "close", None)
                    if callable(close_fn):
                        close_fn()
                    return None, "Response exceeded max_response_bytes limit"
                chunks.append(chunk)
            return b"".join(chunks), None
        raw = getattr(resp, "content", b"")
        if len(raw) > self.max_response_bytes:
            return None, "Response exceeded max_response_bytes limit"
        return raw, None

    def _throttle(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last_request_ts
        if self._last_request_ts > 0 and elapsed < self.min_interval_seconds:
            time.sleep(self.min_interval_seconds - elapsed)
        self._last_request_ts = time.monotonic()

    def _cache_paths(self, url: str) -> tuple[Path, Path]:
        parsed = urlparse(url)
        host = parsed.netloc.replace(":", "_") or "unknown"
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
        slug = parsed.path.strip("/").replace("/", "_") or "root"
        slug = "".join(c if c.isalnum() or c in "-_" else "_" for c in slug)[:60]
        base = self.cache_dir / host / f"{slug}_{digest}"
        return base.with_suffix(".body"), base.with_suffix(".meta.json")

    def _get_robots_parser(self, base_url: str) -> RobotFileParser | None:
        if base_url in self._robots_cache:
            return self._robots_cache[base_url]
        robots_url = f"{base_url}/robots.txt"
        body_path, meta_path = self._cache_paths(robots_url)
        robots_text: str | None = None
        if body_path.exists() and meta_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if meta.get("status_code") == 200:
                robots_text = body_path.read_text(encoding="utf-8", errors="replace")
        else:
            try:
                self._throttle()
                resp = self.session.get(
                    robots_url, timeout=self.timeout_seconds, stream=True
                )
                content, size_err = self._read_bounded_content(resp)
                if size_err or content is None:
                    self._robots_cache[base_url] = None
                    return None
                body_path.parent.mkdir(parents=True, exist_ok=True)
                body_path.write_bytes(content)
                meta_path.write_text(
                    json.dumps({"url": robots_url, "status_code": resp.status_code}),
                    encoding="utf-8",
                )
                if resp.status_code == 200:
                    robots_text = content.decode("utf-8", errors="replace")
            except requests.RequestException:
                self._robots_cache[base_url] = None
                return None

        if robots_text is None:
            self._robots_cache[base_url] = None
            return None

        parser = RobotFileParser()
        parser.parse(robots_text.splitlines())
        self._robots_cache[base_url] = parser
        return parser

    def is_allowed(self, url: str) -> bool:
        """Check robots.txt permission for our User-Agent."""
        parsed = urlparse(url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        parser = self._get_robots_parser(base_url)
        if parser is None:
            return True
        return parser.can_fetch(self.user_agent, url)

    def get(
        self,
        url: str,
        use_cache: bool = True,
        headers: dict[str, str] | None = None,
    ) -> FetchResult:
        """Fetch a URL politely, enforcing SSRF guardrails, robots.txt, and size limits."""
        url_err = self._validate_url(url)
        if url_err:
            return FetchResult(
                url=url,
                status_code=None,
                content=None,
                from_cache=False,
                blocked_by_robots=False,
                error=url_err,
            )

        body_path, meta_path = self._cache_paths(url)
        if use_cache and body_path.exists() and meta_path.exists():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if meta.get("status_code") == 200:
                return FetchResult(
                    url=url,
                    status_code=meta.get("status_code"),
                    content=body_path.read_bytes(),
                    from_cache=True,
                    blocked_by_robots=bool(meta.get("blocked_by_robots", False)),
                    error=meta.get("error"),
                )

        if not self.is_allowed(url):
            return FetchResult(
                url=url,
                status_code=None,
                content=None,
                from_cache=False,
                blocked_by_robots=True,
                error="Disallowed by robots.txt",
            )

        try:
            self._throttle()
            resp = self.session.get(
                url, headers=headers, timeout=self.timeout_seconds, stream=True
            )
            content, size_err = self._read_bounded_content(resp)
            if size_err or content is None:
                return FetchResult(
                    url=url,
                    status_code=resp.status_code,
                    content=None,
                    from_cache=False,
                    blocked_by_robots=False,
                    error=size_err or "Empty response",
                )
            body_path.parent.mkdir(parents=True, exist_ok=True)
            body_path.write_bytes(content)
            meta_path.write_text(
                json.dumps(
                    {
                        "url": url,
                        "status_code": resp.status_code,
                        "blocked_by_robots": False,
                        "fetched_at": time.time(),
                    }
                ),
                encoding="utf-8",
            )
            return FetchResult(
                url=url,
                status_code=resp.status_code,
                content=content,
                from_cache=False,
                blocked_by_robots=False,
            )
        except requests.RequestException as exc:
            return FetchResult(
                url=url,
                status_code=None,
                content=None,
                from_cache=False,
                blocked_by_robots=False,
                error=str(exc),
            )
