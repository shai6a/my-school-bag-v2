"""Date helpers – always Asia/Jerusalem."""
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from .config import TIMEZONE

TZ = ZoneInfo(TIMEZONE)
HEB_DAYS = ["שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת", "ראשון"]  # index = date.weekday()
EN_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def now_il() -> datetime:
    return datetime.now(TZ)


def today_il() -> date:
    return now_il().date()


def default_target_date(today: date | None = None) -> date:
    """Today, except Saturday -> the upcoming Sunday."""
    d = today or today_il()
    return d + timedelta(days=1) if d.weekday() == 5 else d


def week_bounds(d: date) -> tuple[date, date]:
    """Israeli school week: Sunday..Saturday."""
    start = d - timedelta(days=(d.weekday() + 1) % 7)
    return start, start + timedelta(days=6)


def heb_day(d: date) -> str:
    return HEB_DAYS[d.weekday()]


def en_day(d: date) -> str:
    return EN_DAYS[d.weekday()]
