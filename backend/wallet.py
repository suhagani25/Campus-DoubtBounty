from datetime import datetime
from backend.time_helpers import now_utc

WEEKLY_POINTS = 20


def get_remaining_weekly_bounty(cur, user_id: int, week_key: str) -> int:
    """Compute remaining weekly bounty budget for a user in a given IST week."""
    cur.execute(
        """
        SELECT COALESCE(SUM(delta), 0)
        FROM bounty_ledger
        WHERE user_id = %s
          AND week_key = %s
          AND entry_type IN ('weekly_grant', 'doubt_lock', 'withdraw_refund', 'expiry_refund')
        """,
        (user_id, week_key),
    )
    delta_sum = cur.fetchone()[0] or 0
    return WEEKLY_POINTS + int(delta_sum)


def get_earned_points(cur, user_id: int) -> int:
    """Compute total earned helper points accumulated on a user's profile."""
    cur.execute(
        """
        SELECT COALESCE(SUM(delta), 0)
        FROM bounty_ledger
        WHERE user_id = %s
          AND entry_type = 'bounty_earned'
        """,
        (user_id,),
    )
    return int(cur.fetchone()[0] or 0)


def record_ledger_entry(
    cur,
    user_id: int,
    doubt_id: int | None,
    week_key: str,
    delta: int,
    entry_type: str,
    created_at: datetime | None = None,
):
    ts = created_at or now_utc()
    cur.execute(
        """
        INSERT INTO bounty_ledger (user_id, doubt_id, week_key, delta, entry_type, created_at)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (user_id, doubt_id, week_key, delta, entry_type, ts),
    )
