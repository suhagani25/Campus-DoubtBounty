

def get_leaderboard(students):
    """
    Return students ranked by total points.
    Highest points student comes first.
    """

    leaderboard = sorted(
        students,
        key=lambda student: student["total_points"],
        reverse=True
    )

    # Add rank to every student
    for rank, student in enumerate(leaderboard, start=1):
        student["rank"] = rank

    return leaderboard


def get_top_helpers(students):
    """
    Return students ranked by accepted answers.
    """

    top_helpers = sorted(
        students,
        key=lambda student: student["accepted_answers"],
        reverse=True
    )

    return top_helpers[:10]


# Sample data for testing
if __name__ == "__main__":

    students = [
        {
            "name": "Anshika",
            "total_points": 100,
            "accepted_answers": 8
        },
        {
            "name": "Rahul",
            "total_points": 150,
            "accepted_answers": 12
        },
        {
            "name": "Priya",
            "total_points": 80,
            "accepted_answers": 5
        }
    ]

    print("LEADERBOARD:")
    print(get_leaderboard(students))

    print("\nTOP HELPERS:")
    print(get_top_helpers(students))
