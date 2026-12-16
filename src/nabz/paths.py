"""Centralized filesystem paths for Nabz."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PROJECT_ROOT / "config"
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
SEED_DATA_DIR = DATA_DIR / "seed"
DB_PATH = DATA_DIR / "nabz.db"
DOCS_DIR = PROJECT_ROOT / "docs"
SITE_DIR = PROJECT_ROOT / "site"
OUTPUT_DIR = PROJECT_ROOT / "output"
BRIEFS_DIR = OUTPUT_DIR / "briefs"
EXPORTS_DIR = OUTPUT_DIR / "exports"
MIGRATIONS_DIR = Path(__file__).resolve().parent / "db" / "migrations"
