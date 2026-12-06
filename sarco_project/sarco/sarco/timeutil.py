from datetime import datetime, timedelta, timezone
# Asia/Tashkent is a fixed UTC+5 (no DST), so no tz database is needed.
TASHKENT = timezone(timedelta(hours=5))
def now_utc() -> datetime:
    return datetime.now(timezone.utc)
def new_year_unlock(year: int) -> datetime:
    """Moment letters open: 1 January <year> 00:00 Asia/Tashkent."""
    return datetime(year, 1, 1, 0, 0, tzinfo=TASHKENT)
