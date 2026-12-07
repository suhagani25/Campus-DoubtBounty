from datetime import datetime, timezone

from wallet import create_wallet, deduct_points, refund_points
from time_helpers import can_withdraw, is_expired


doubts = []
wallets = {}

MAX_DOUBTS_PER_DAY = 4
MIN_BOUNTY = 1
MAX_BOUNTY = 10


def get_user_wallet(user_id):

    if user_id not in wallets:
        wallets[user_id] = create_wallet()

    return wallets[user_id]


def post_doubt(user_id, title, description, subject_id, campus_id, bounty=1):

    # Validate title
    if len(title) < 10 or len(title) > 150:
        return "Title must be between 10 and 150 characters"

    # Validate bounty
    if bounty < MIN_BOUNTY or bounty > MAX_BOUNTY:
        return "Bounty must be between 1 and 10 points"

    # Check daily doubt limit
    today = datetime.now(timezone.utc).date()

    daily_count = 0

    for doubt in doubts:
        if (
            doubt["asker_id"] == user_id
            and doubt["created_at"].date() == today
        ):
            daily_count += 1

    if daily_count >= MAX_DOUBTS_PER_DAY:
        return "You can post only 4 doubts per day"

    # Get user wallet
    wallet = get_user_wallet(user_id)

    # Deduct bounty points
    if not deduct_points(wallet, bounty):
        return "Not enough points"

    # Create doubt
    doubt = {
        "id": len(doubts) + 1,
        "asker_id": user_id,
        "title": title,
        "description": description,
        "subject_id": subject_id,
        "campus_id": campus_id,
        "bounty": bounty,
        "created_at": datetime.now(timezone.utc),
        "status": "open",
        "accepted_answer_id": None
    }

    doubts.append(doubt)

    return doubt


def get_doubts():

    for doubt in doubts:

        if doubt["status"] == "open" and is_expired(doubt["created_at"]):
            doubt["status"] = "expired"

    return doubts


def search_doubts(keyword):

    return [
        doubt for doubt in get_doubts()
        if doubt["status"] == "open"
        and (
            keyword.lower() in doubt["title"].lower()
            or keyword.lower() in doubt["description"].lower()
        )
    ]


def filter_doubts(subject_id=None, campus_id=None):

    return [
        doubt for doubt in get_doubts()
        if doubt["status"] == "open"
        and (subject_id is None or doubt["subject_id"] == subject_id)
        and (campus_id is None or doubt["campus_id"] == campus_id)
    ]


def withdraw_doubt(user_id, doubt):

    if doubt["asker_id"] != user_id:
        return "You cannot withdraw this doubt"

    if doubt["status"] != "open":
        return "Cannot withdraw doubt"

    if not can_withdraw(doubt["created_at"]):
        return "15 minutes have passed"

    doubt["status"] = "withdrawn"

    refund_points(
        get_user_wallet(user_id),
        doubt["bounty"]
    )

    return "Doubt withdrawn and points refunded"