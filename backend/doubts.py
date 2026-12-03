
from datetime import datetime, timezone

# Store all doubts
doubts = []


# Post a new doubt
def post_doubt(user_id, title, description, subject_id, campus_id):
    doubt = {
        "user_id": user_id,
        "title": title,
        "description": description,
        "subject_id": subject_id,
        "campus_id": campus_id,
        "created_at": datetime.now(timezone.utc),
        "status": "active"
    }

    doubts.append(doubt)
    return doubt


# Get all doubts
def get_doubts():
    return doubts


# Search doubts
def search_doubts(keyword):
    return [
        doubt for doubt in doubts
        if keyword.lower() in doubt["title"].lower()
        or keyword.lower() in doubt["description"].lower()
    ]


# Filter doubts
def filter_doubts(subject_id=None, campus_id=None):
    result = doubts

    if subject_id:
        result = [
            d for d in result if d["subject_id"] == subject_id
        ]

    if campus_id:
        result = [
            d for d in result if d["campus_id"] == campus_id
        ]

    return result

from wallet import refund_points
from time_helpers import can_withdraw


def withdraw_doubt(user_id, doubt, wallet):
    if doubt["user_id"] != user_id:
        return "You cannot withdraw this doubt"

    if doubt["status"] != "active":
        return "Doubt is not active"

    if not can_withdraw(doubt["created_at"]):
        return "15 minutes have passed"

    doubt["status"] = "withdrawn"
    refund_points(wallet, 1)

    return "Doubt withdrawn and point refunded"




