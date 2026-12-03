
# VOTING KE LIYE

def upvote_answer(user_id, answer, votes, doubt):

    if answer["author_id"] == user_id:
        return "You cannot upvote your own answer"

    if doubt["status"] == "hidden":
        return "Cannot vote on hidden doubt"

    for vote in votes:
        if vote["answer_id"] == answer["id"] and vote["user_id"] == user_id:
            votes.remove(vote)
            return "Upvote removed"

    votes.append({
        "answer_id": answer["id"],
        "user_id": user_id
    })

    return "Upvote added"


# UPVOTE COUNT KRNA

def count_upvotes(answer_id, votes):

    count = 0

    for vote in votes:
        if vote["answer_id"] == answer_id:
            count += 1

    return count