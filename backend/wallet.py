from datetime import datetime, timezone, timedelta

WEEKLY_POINTS = 20


def create_wallet():
    return {
        "points": 20,
        "earned_points": 0,
        "week_start": datetime.now(timezone.utc)
    }


def reset_wallet(wallet):
    if datetime.now(timezone.utc) - wallet["week_start"] >= timedelta(days=7):
        wallet["points"] = WEEKLY_POINTS
        wallet["week_start"] = datetime.now(timezone.utc)


def deduct_points(wallet, points):
    reset_wallet(wallet)

    if points <= 0 or wallet["points"] < points:
        return False

    wallet["points"] -= points
    return True


def refund_points(wallet, points):
    reset_wallet(wallet)

    if points <= 0:
        return False

    wallet["points"] = min(20, wallet["points"] + points)
    return True


def award_points(wallet, points):

    if points <= 0:
        return False

    wallet["earned_points"] += points

    return True