
def get_user_profile(user_id, students):
    """
    Find and return a student's profile using user ID.
    """

    for student in students:
        if student["user_id"] == user_id:
            return student

    return None


def get_user_points(user_id, students):
    """
    Return total points of a student.
    """

    profile = get_user_profile(user_id, students)

    if profile is None:
        return None

    return profile["total_points"]


def get_user_statistics(user_id, students):
    """
    Return student's activity statistics.
    """

    profile = get_user_profile(user_id, students)

    if profile is None:
        return None

    return {
        "name": profile["name"],
        "total_points": profile["total_points"],
        "total_answers": profile["total_answers"],
        "accepted_answers": profile["accepted_answers"]
    }


# Sample data for testing
if __name__ == "__main__":

    students = [
        {
            "user_id": 1,
            "name": "Anshika",
            "email": "anshika@example.com",
            "total_points": 100,
            "total_answers": 10,
            "accepted_answers": 8
        },
        {
            "user_id": 2,
            "name": "Rahul",
            "email": "rahul@example.com",
            "total_points": 150,
            "total_answers": 15,
            "accepted_answers": 12
        }
    ]

    print("STUDENT PROFILE:")
    print(get_user_profile(1, students))

    print("\nSTUDENT POINTS:")
    print(get_user_points(1, students))

    print("\nSTUDENT STATISTICS:")
    print(get_user_statistics(1, students))
