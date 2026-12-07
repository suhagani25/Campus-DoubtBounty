
from datetime import datetime, timezone, timedelta


def can_withdraw(created_at):
    return datetime.now(timezone.utc) - created_at <= timedelta(minutes=15)


def is_expired(created_at):
    return datetime.now(timezone.utc) - created_at >= timedelta(days=7)
