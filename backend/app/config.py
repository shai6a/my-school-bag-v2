"""Application configuration (override with environment variables)."""
import os

SCHOOL_URL = os.getenv(
    "MSB_SCHOOL_URL",
    "https://amirpt.tik-tak.net/merchavim/%d7%9e%d7%a8%d7%97%d7%91-%d7%9b%d7%99%d7%aa%d7%94-%d7%952/",
)
CLASS_NAME = os.getenv("MSB_CLASS_NAME", "ו2")
TIMEZONE = "Asia/Jerusalem"
CACHE_TTL_SECONDS = int(os.getenv("MSB_CACHE_TTL", "600"))      # 10 minutes
MAX_WEEK_STEPS = int(os.getenv("MSB_MAX_WEEK_STEPS", "12"))      # max Previous/Next clicks
NAV_TIMEOUT_MS = int(os.getenv("MSB_NAV_TIMEOUT_MS", "30000"))
WEEK_CHANGE_TIMEOUT_S = float(os.getenv("MSB_WEEK_CHANGE_TIMEOUT", "15"))
HEADLESS = os.getenv("MSB_HEADLESS", "1") != "0"
NEXT_WEEK_TEXT = "שבוע הבא"
PREV_WEEK_TEXT = "שבוע קודם"
USE_BROWSER = os.getenv("MSB_USE_BROWSER", "1") != "0"   # 0 = no Playwright (cannot change weeks)
