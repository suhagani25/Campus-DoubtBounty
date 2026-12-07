"""
BR-10: Standalone CLI script to expire open doubts older than 7 full days (168 hours).

Usage:
    python expire_doubts.py
"""
from datetime import datetime
from backend.database import get_conn
from backend.time_helpers import get_ist_week_key, is_expired, now_utc
from backend.wallet import record_ledger_entry


def run_expiry_sweep(current_time: datetime | None = None) -> dict:
    """
    Mark open doubts older than 168 hours as 'expired'.
    - Same IST week: refund bounty to asker's weekly budget ('expiry_refund').
    - Earlier IST week: record 'expiry_forfeit' without inflating new week's 20-pt cap.
    Safe to run multiple times (idempotent).
    """
    now = current_time or now_utc()
    current_week = get_ist_week_key(now)

    conn = get_conn()
    cur = conn.cursor()
    expired_count = 0
    refunded_count = 0
    forfeited_count = 0

    try:
        cur.execute(
            """
            SELECT id, asker_id, bounty_points, week_key, created_at
            FROM doubts
            WHERE status = 'open'
            FOR UPDATE
            """
        )
        open_doubts = cur.fetchall()

        for doubt_id, asker_id, bounty_points, doubt_week_key, created_at in open_doubts:
            if not is_expired(created_at, now):
                continue

            cur.execute(
                "UPDATE doubts SET status = 'expired' WHERE id = %s AND status = 'open'",
                (doubt_id,),
            )
            if cur.rowcount == 0:
                continue

            expired_count += 1
            if doubt_week_key == current_week:
                record_ledger_entry(
                    cur,
                    user_id=asker_id,
                    doubt_id=doubt_id,
                    week_key=current_week,
                    delta=bounty_points,
                    entry_type="expiry_refund",
                    created_at=now,
                )
                refunded_count += 1
            else:
                record_ledger_entry(
                    cur,
                    user_id=asker_id,
                    doubt_id=doubt_id,
                    week_key=doubt_week_key,
                    delta=0,
                    entry_type="expiry_forfeit",
                    created_at=now,
                )
                forfeited_count += 1

        conn.commit()
        return {
            "expired_count": expired_count,
            "refunded_count": refunded_count,
            "forfeited_count": forfeited_count,
            "week_key": current_week,
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    summary = run_expiry_sweep()
    print(
        f"Expiry sweep complete ({summary['week_key']}): "
        f"{summary['expired_count']} expired, "
        f"{summary['refunded_count']} same-week refunds, "
        f"{summary['forfeited_count']} prior-week forfeits."
    )
