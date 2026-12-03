def post_answer(user_id, doubt, body, answers):

    if doubt["asker_id"] == user_id:
        return "You cannot answer your own doubt"

    if doubt["status"] != "open":
        return "Doubt is not open"

    if len(body) < 20 or len(body) > 4000:
        return "Answer must be between 20 and 4000 characters"

    count = 0

    for answer in answers:
        if answer["doubt_id"] == doubt["id"] and answer["author_id"] == user_id:
            count += 1

    if count >= 2:
        return "You can post only 2 answers per doubt"

    new_answer = {
        "id": len(answers) + 1,
        "doubt_id": doubt["id"],
        "author_id": user_id,
        "body": body,
        "is_accepted": False,
        "mentor_verified": False
    }

    answers.append(new_answer)

    return new_answer



# EDIT KARNE KE LIYE


def edit_answer(user_id, answer, new_body, doubt):

    if answer["author_id"] != user_id:
        return "You cannot edit this answer"

    if doubt["status"] != "open":
        return "Doubt is not open"

    if answer["is_accepted"] or answer["mentor_verified"]:
        return "Answer cannot be edited"

    if len(new_body) < 20 or len(new_body) > 4000:
        return "Answer must be between 20 and 4000 characters"

    answer["body"] = new_body

    return answer



# KISI PARTICULAR QUESTION KE ANSWER KI LIST SHOW KRNA

def list_answers(doubt_id, answers):

    result = []

    for answer in answers:
        if answer["doubt_id"] == doubt_id:
            result.append(answer)

    return result