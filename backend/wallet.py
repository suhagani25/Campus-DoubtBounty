
from datetime import datetime, timezone

WEEKLY_POINTS = 20


def create_wallet():
    return {
        "points": WEEKLY_POINTS,
        "week_start": datetime.now(timezone.utc)
    }


def deduct_points(wallet, points):
    if points <= 0:
        return False

    if wallet["points"] < points:
        return False

    wallet["points"] -= points
    return True


def refund_points(wallet, points):
    if points <= 0:
        return False

    wallet["points"] += points
    return True
