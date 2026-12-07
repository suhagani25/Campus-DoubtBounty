from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))


def now_utc() -> datetime:
    """Return the current UTC datetime (can be monkeypatched in tests)."""
    return datetime.now(timezone.utc)


def parse_dt(value) -> datetime:
    """Parse an ISO timestamp string or normalize a naive datetime to UTC."""
    if isinstance(value, str):
        dt = datetime.fromisoformat(value)
    else:
        dt = value
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def to_ist(dt: datetime | str | None = None) -> datetime:
    if dt is None:
        dt = now_utc()
    return parse_dt(dt).astimezone(IST)


def now_ist() -> datetime:
    return to_ist(now_utc())


def get_ist_week_key(dt: datetime | str | None = None) -> str:
    """Return the ISO week key in IST, e.g. '2026-W49'."""
    dt_ist = to_ist(dt)
    iso_year, iso_week, _ = dt_ist.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


def get_ist_day_bounds_utc(dt: datetime | str | None = None) -> tuple[datetime, datetime]:
    """Return (start_utc, end_utc) for the IST calendar day containing dt."""
    dt_ist = to_ist(dt)
    start_ist = dt_ist.replace(hour=0, minute=0, second=0, microsecond=0)
    end_ist = start_ist + timedelta(days=1)
    return start_ist.astimezone(timezone.utc), end_ist.astimezone(timezone.utc)


def get_ist_week_bounds_utc(week_key: str) -> tuple[datetime, datetime]:
    """Return (start_utc, end_utc) for an IST ISO week key like '2026-W49'."""
    year_str, week_str = week_key.split("-W")
    monday_date = datetime.fromisocalendar(int(year_str), int(week_str), 1)
    start_ist = monday_date.replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=IST)
    end_ist = start_ist + timedelta(days=7)
    return start_ist.astimezone(timezone.utc), end_ist.astimezone(timezone.utc)


def can_withdraw(created_at: datetime | str, current_time: datetime | None = None) -> bool:
    """BR-8: Withdraw allowed within 15 minutes of creation."""
    now = current_time or now_utc()
    created = parse_dt(created_at)
    return (now - created) <= timedelta(minutes=15)


def is_expired(created_at: datetime | str, current_time: datetime | None = None) -> bool:
    """BR-10: Open doubts older than 7 full days (168 hours) expire."""
    now = current_time or now_utc()
    created = parse_dt(created_at)
    return (now - created) > timedelta(hours=168)
