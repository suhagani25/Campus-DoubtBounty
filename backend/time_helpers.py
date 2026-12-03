
from datetime import datetime, timedelta, timezone


# Check if doubt can be withdrawn within 15 minutes
def can_withdraw(created_at):
    current_time = datetime.now(timezone.utc)

    time_difference = current_time - created_at

    return time_difference <= timedelta(minutes=15)


# Check if doubt has expired after 7 days
def is_expired(created_at):
    current_time = datetime.now(timezone.utc)

    time_difference = current_time - created_at

    return time_difference >= timedelta(days=7)
