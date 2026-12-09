"""
Configuration settings for Google Maps Asphalt Sealcoating & Small Paving Scraper.
"""

import os
from pathlib import Path
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
PHOTOS_DIR = DATA_DIR / "photos"
_vol_mount = (os.getenv("RAILWAY_VOLUME_MOUNT_PATH") or "").strip()
if _vol_mount:
    _vol_dir = Path(_vol_mount)
    _vol_dir.mkdir(parents=True, exist_ok=True)
    DB_PATH = _vol_dir / "asphalt_contractors.db"
else:
    DB_PATH = DATA_DIR / "asphalt_contractors.db"
EXCEL_PATH = DATA_DIR / "asphalt_contractors.xlsx"
JSON_PATH = DATA_DIR / "asphalt_contractors.json"

# PostgreSQL URL (Railway injects DATABASE_URL when Postgres is linked)
_raw_db_url = (
    os.getenv("DATABASE_URL")
    or os.getenv("DATABASE_PRIVATE_URL")
    or os.getenv("POSTGRES_URL")
    or ""
).strip()
if _raw_db_url.startswith("postgres://"):
    _raw_db_url = "postgresql://" + _raw_db_url[len("postgres://"):]
DATABASE_URL = _raw_db_url

IS_RAILWAY = bool(os.getenv("RAILWAY_ENVIRONMENT") or os.getenv("RAILWAY_PROJECT_ID"))

# Ensure directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
PHOTOS_DIR.mkdir(parents=True, exist_ok=True)


def _env_bool(name: str, default: bool) -> bool:
    val = os.getenv(name)
    if val is None or val.strip() == "":
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


class FilterConfig(BaseModel):
    # Requirement: Reviews 17 - 250 (Нижняя планка отзывов 17 шт.)
    min_reviews: int = 17
    max_reviews: int = 250

    # Rating 4.6 - 5.0
    min_rating: float = 4.6
    max_rating: float = 5.0

    # Latest review within 6 months
    max_review_age_months: int = 6

    # Average ticket > $2500
    min_avg_ticket_usd: float = 2500.0

    # Team contractor, not solo master
    require_team: bool = True

    # Website deficiency filter (no site, broken site, Facebook page, or aggregator)
    require_website_deficiency: bool = True


class ScraperConfig(BaseModel):
    # Headless browser settings
    headless: bool = True
    browser_timeout_ms: int = 35000
    action_delay_min_sec: float = 1.0
    action_delay_max_sec: float = 2.5

    # Download settings (on Railway ephemeral disk, default to False unless explicitly enabled; photo URLs are always saved in DB)
    download_photos: bool = _env_bool("DOWNLOAD_PHOTOS", not IS_RAILWAY)
    max_photos_per_company: int = 50
    photo_concurrency: int = 5

    # Target limits
    max_results_per_query: int = 50
    max_scroll_attempts: int = 25

    # Gemini / LLM optional settings for deep analysis
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")


filters = FilterConfig()
scraper_settings = ScraperConfig()
