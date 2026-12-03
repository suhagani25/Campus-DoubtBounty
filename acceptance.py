# SIRF DOUBT KA OWNER ANSWER ACCEPT KR SKE

def accept_answer(user_id, doubt, answer):

    if doubt["asker_id"] != user_id:
        return "Only the asker can accept an answer"

    if doubt["status"] != "open":
        return "Doubt is not open"
    if answer["doubt_id"] != doubt["id"]:
       return "This answer does not belong to this doubt"

    if answer["is_accepted"]:
      return "Answer is already accepted"
    

    answer["is_accepted"] = True
    doubt["accepted_answer_id"] = answer["id"]
    doubt["status"] = "solved"

    return "Answer accepted"


# ANSWER KO ADMIN KI TRF SE VERIFIED KRNA

def verify_answer(admin_id, admin_role, admin_campus_id, doubt, answer):

    if admin_role not in ["campus_admin", "org_admin"]:
        return "You are not allowed to verify answers"

    if doubt["status"] == "hidden":
        return "Cannot verify answer on hidden doubt"

    if admin_role == "campus_admin" and admin_campus_id != doubt["campus_id"]:
        return "You cannot verify answers outside your campus"

    if answer["doubt_id"] != doubt["id"]:
        return "This answer does not belong to this doubt"

    answer["mentor_verified"] = True
    answer["verified_by"] = admin_id

    return "Answer verified"