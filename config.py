"""
Configuration settings for Google Maps Asphalt Sealcoating & Small Paving Scraper.
"""

import os
from pathlib import Path
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
PHOTOS_DIR = DATA_DIR / "photos"
DB_PATH = DATA_DIR / "asphalt_contractors.db"
EXCEL_PATH = DATA_DIR / "asphalt_contractors.xlsx"
JSON_PATH = DATA_DIR / "asphalt_contractors.json"

# Ensure directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
PHOTOS_DIR.mkdir(parents=True, exist_ok=True)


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

    # Download settings
    download_photos: bool = True
    max_photos_per_company: int = 50
    photo_concurrency: int = 5

    # Target limits
    max_results_per_query: int = 50
    max_scroll_attempts: int = 25

    # Gemini / LLM optional settings for deep analysis
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")


filters = FilterConfig()
scraper_settings = ScraperConfig()
