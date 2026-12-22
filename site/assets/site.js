(function () {
  "use strict";

  // 1. Mobile navigation drawer
  var menuBtn = document.getElementById("mobile-menu-toggle");
  var mobileNav = document.getElementById("mobile-nav");
  if (menuBtn && mobileNav) {
    menuBtn.addEventListener("click", function () {
      var isOpen = menuBtn.getAttribute("aria-expanded") === "true";
      menuBtn.setAttribute("aria-expanded", String(!isOpen));
      menuBtn.setAttribute("aria-label", isOpen ? "Open menu" : "Close menu");
      mobileNav.hidden = isOpen;
    });
  }

  // 2. Native <dialog> waitlist modal
  var dialog = document.getElementById("waitlist-dialog");
  var tierSelect = document.getElementById("waitlist-tier-select");
  var form = document.getElementById("waitlist-form");
  var errorBox = document.getElementById("waitlist-error");
  var doneBox = document.getElementById("waitlist-done");
  var doneText = document.getElementById("waitlist-done-text");
  var lastOpener = null;

  document.querySelectorAll("[data-open-waitlist]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      if (!dialog) return;
      lastOpener = btn;
      var tier = btn.getAttribute("data-waitlist-tier") || "Free";
      if (tierSelect) tierSelect.value = tier;
      if (form) {
        form.hidden = false;
        var submitBtn = form.querySelector('button[type="submit"]');
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.textContent = form.getAttribute("action") ? "Join waitlist" : "Preview signup";
        }
      }
      if (errorBox) {
        errorBox.hidden = true;
        errorBox.textContent = "";
      }
      if (doneBox) doneBox.hidden = true;
      if (typeof dialog.showModal === "function") dialog.showModal();
    });
  });

  document.querySelectorAll("[data-close-waitlist]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      if (dialog && typeof dialog.close === "function") dialog.close();
      if (lastOpener && typeof lastOpener.focus === "function") lastOpener.focus();
    });
  });

  if (dialog) {
    dialog.addEventListener("click", function (ev) {
      if (ev.target === dialog) {
        var r = dialog.getBoundingClientRect();
        var inside =
          ev.clientX >= r.left &&
          ev.clientX <= r.right &&
          ev.clientY >= r.top &&
          ev.clientY <= r.bottom;
        if (!inside) {
          dialog.close();
          if (lastOpener && typeof lastOpener.focus === "function") lastOpener.focus();
        }
      }
    });
  }

  if (form) {
    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var action = (form.getAttribute("action") || "").trim();
      var selected = tierSelect ? tierSelect.value : "Free";
      if (errorBox) {
        errorBox.hidden = true;
        errorBox.textContent = "";
      }

      if (!action) {
        var emailInput = form.querySelector('input[name="email"]');
        var emailVal = emailInput ? emailInput.value.trim() : "";
        try {
          window.localStorage.setItem(
            "nabz_waitlist_entry",
            JSON.stringify({
              email: emailVal,
              plan: selected,
              savedAt: new Date().toISOString()
            })
          );
        } catch (_err) {
          // Ignore storage restrictions in private browsing
        }
        form.hidden = true;
        if (doneBox) doneBox.hidden = false;
        if (doneText) {
          doneText.textContent =
            "Thanks — your interest in the " +
            selected +
            " tier is saved locally. All MVP snapshots and daily briefs are free to explore right now.";
        }
        return;
      }

      var submitBtn = form.querySelector('button[type="submit"]');
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = "Sending...";
      }

      fetch(action, {
        method: "POST",
        body: new FormData(form),
        headers: { Accept: "application/json" }
      })
        .then(function (resp) {
          if (resp.ok) {
            form.reset();
            form.hidden = true;
            if (doneBox) doneBox.hidden = false;
            if (doneText) {
              doneText.textContent =
                "You're on the Nabz waitlist for the " +
                selected +
                " plan. We'll notify you when launches open.";
            }
            return null;
          }
          return resp.json().catch(function () { return {}; }).then(function (data) {
            var msg =
              data && Array.isArray(data.errors) && data.errors.length
                ? data.errors.map(function (e) { return e.message; }).join(" ")
                : "Could not submit right now. Please try again in a moment.";
            if (errorBox) {
              errorBox.textContent = msg;
              errorBox.hidden = false;
            }
            if (submitBtn) {
              submitBtn.disabled = false;
              submitBtn.textContent = "Join waitlist";
            }
            return null;
          });
        })
        .catch(function () {
          if (errorBox) {
            errorBox.textContent = "Could not submit right now. Please try again in a moment.";
            errorBox.hidden = false;
          }
          if (submitBtn) {
            submitBtn.disabled = false;
            submitBtn.textContent = "Join waitlist";
          }
        });
    });
  }

  // 2b. One-click copy for WhatsApp Channel briefs
  document.querySelectorAll("[data-copy-brief]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var card = btn.closest("[data-brief-card]");
      var pre = card ? card.querySelector(".brief-pre") : null;
      if (!pre) return;
      var text = pre.textContent.trim();
      var markCopied = function () {
        var orig = btn.getAttribute("data-orig-label") || btn.textContent;
        btn.setAttribute("data-orig-label", orig);
        btn.textContent = "Copied for WhatsApp";
        window.setTimeout(function () {
          btn.textContent = orig;
        }, 2000);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(markCopied).catch(function () {
          // Fallback below
          var ta = document.createElement("textarea");
          ta.value = text;
          ta.style.position = "fixed";
          ta.style.opacity = "0";
          document.body.appendChild(ta);
          ta.select();
          try { document.execCommand("copy"); markCopied(); } catch (_e) {}
          document.body.removeChild(ta);
        });
      } else {
        var ta = document.createElement("textarea");
        ta.value = text;
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        try { document.execCommand("copy"); markCopied(); } catch (_e) {}
        document.body.removeChild(ta);
      }
    });
  });

  // 3. Brief archive search filter
  var briefSearch = document.getElementById("brief-search");
  if (briefSearch) {
    var briefCards = Array.from(document.querySelectorAll("[data-brief-card]"));
    var briefEmpty = document.getElementById("brief-empty");
    briefSearch.addEventListener("input", function () {
      var q = briefSearch.value.trim().toLowerCase();
      var shown = 0;
      briefCards.forEach(function (card) {
        var hay = (card.getAttribute("data-brief-text") || "").toLowerCase();
        var match = !q || hay.indexOf(q) !== -1;
        card.hidden = !match;
        if (match) shown += 1;
      });
      if (briefEmpty) briefEmpty.hidden = shown > 0;
    });
  }

  // 4. Optional illustrative locked Student preview toggle on screener page
  var modeSelect = document.getElementById("screener-preview-mode");
  var tablePanel = document.getElementById("screener-table-panel");
  var lockedPanel = document.getElementById("screener-locked-panel");
  if (modeSelect && tablePanel && lockedPanel) {
    modeSelect.addEventListener("change", function () {
      var isLockedPreview = modeSelect.value === "locked_student";
      tablePanel.hidden = isLockedPreview;
      lockedPanel.hidden = !isLockedPreview;
    });
  }
})();
