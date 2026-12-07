from tests.conftest import login_headers


def _post_doubt(client, headers, subject_id, bounty=5):
    resp = client.post(
        "/doubts",
        json={
            "subject_id": subject_id,
            "title": "Understanding Python recursion trace",
            "description": "I need help tracing the call stack for recursive fibonacci.",
            "what_i_tried": "I drew a recursion tree for n=4 and got confused on return order.",
            "bounty_points": bounty,
        },
        headers=headers,
    )
    assert resp.status_code == 201
    return resp.json()["id"]


def test_cannot_answer_own_doubt_409_and_max_two_answers(client, base_data):
    """Mandatory test: answering own doubt -> 409; max 2 answers per doubt -> 409."""
    asha_h = login_headers(client, "asha@ng.org")
    ravi_h = login_headers(client, "ravi@ng.org")
    did = _post_doubt(client, asha_h, base_data["subjects"]["python"])

    # Own doubt -> 409
    self_ans = client.post(
        f"/doubts/{did}/answers",
        json={"body": "Trying to answer my own doubt with enough characters."},
        headers=asha_h,
    )
    assert self_ans.status_code == 409

    # Too short -> 422
    short_ans = client.post(
        f"/doubts/{did}/answers",
        json={"body": "Too short"},
        headers=ravi_h,
    )
    assert short_ans.status_code == 422

    # 2 answers allowed, 3rd -> 409
    body = {"body": "Here is a clear step-by-step trace of the recursion tree."}
    assert client.post(f"/doubts/{did}/answers", json=body, headers=ravi_h).status_code == 201
    assert client.post(f"/doubts/{did}/answers", json=body, headers=ravi_h).status_code == 201
    assert client.post(f"/doubts/{did}/answers", json=body, headers=ravi_h).status_code == 409


def test_upvote_toggle_and_own_answer_409(client, base_data):
    asha_h = login_headers(client, "asha@ng.org")
    ravi_h = login_headers(client, "ravi@ng.org")
    meera_h = login_headers(client, "meera@ng.org")
    did = _post_doubt(client, asha_h, base_data["subjects"]["python"])

    aid = client.post(
        f"/doubts/{did}/answers",
        json={"body": "Step-by-step explanation with a clear example table."},
        headers=ravi_h,
    ).json()["id"]

    # Own answer upvote -> 409
    assert client.post(f"/answers/{aid}/upvote", headers=ravi_h).status_code == 409

    # Toggle on and off
    u1 = client.post(f"/answers/{aid}/upvote", headers=meera_h)
    assert u1.status_code == 200 and u1.json()["upvoted"] is True and u1.json()["upvotes"] == 1
    u2 = client.post(f"/answers/{aid}/upvote", headers=meera_h)
    assert u2.status_code == 200 and u2.json()["upvoted"] is False and u2.json()["upvotes"] == 0


def test_accept_answer_atomically_solves_credits_and_blocks_second_409(client, base_data):
    """Mandatory test: accept sets solved, credits helper, blocks second acceptance with 409."""
    asha_h = login_headers(client, "asha@ng.org")
    ravi_h = login_headers(client, "ravi@ng.org")
    meera_h = login_headers(client, "meera@ng.org")
    did = _post_doubt(client, asha_h, base_data["subjects"]["python"], bounty=7)

    a1 = client.post(
        f"/doubts/{did}/answers",
        json={"body": "First detailed answer with enough characters to be valid."},
        headers=ravi_h,
    ).json()["id"]
    a2 = client.post(
        f"/doubts/{did}/answers",
        json={"body": "Second detailed answer with enough characters to be valid."},
        headers=meera_h,
    ).json()["id"]

    # Non-asker cannot accept -> 403
    assert client.post(f"/doubts/{did}/accept/{a1}", headers=ravi_h).status_code == 403

    # Asker accepts a1
    acc = client.post(f"/doubts/{did}/accept/{a1}", headers=asha_h)
    assert acc.status_code == 200
    assert acc.json()["status"] == "solved"
    assert acc.json()["bounty_transferred"] == 7

    # Ravi's earned points updated
    ravi_me = client.get("/me", headers=ravi_h).json()
    assert ravi_me["total_earned_points"] == 7

    # Second acceptance blocked with 409
    assert client.post(f"/doubts/{did}/accept/{a2}", headers=asha_h).status_code == 409


def test_edit_answer_locked_after_accept_or_verify(client, base_data):
    asha_h = login_headers(client, "asha@ng.org")
    ravi_h = login_headers(client, "ravi@ng.org")
    pune_admin_h = login_headers(client, "pune_admin@ng.org")
    did = _post_doubt(client, asha_h, base_data["subjects"]["python"], bounty=4)

    aid = client.post(
        f"/doubts/{did}/answers",
        json={"body": "Initial answer body with more than twenty characters."},
        headers=ravi_h,
    ).json()["id"]

    # Non-author -> 403
    assert (
        client.patch(
            f"/answers/{aid}",
            json={"body": "Hacked answer body with more than twenty characters."},
            headers=asha_h,
        ).status_code
        == 403
    )

    # Author can edit while open & unlocked
    ok = client.patch(
        f"/answers/{aid}",
        json={"body": "Updated answer body with more than twenty characters."},
        headers=ravi_h,
    )
    assert ok.status_code == 200

    # Mentor verifies (Pune admin for Pune doubt)
    assert client.post(f"/answers/{aid}/verify", headers=pune_admin_h).status_code == 200

    # Edit now locked -> 409
    assert (
        client.patch(
            f"/answers/{aid}",
            json={"body": "Another edit attempt after mentor verification."},
            headers=ravi_h,
        ).status_code
        == 409
    )


def test_campus_admin_cannot_verify_outside_campus_403(client, base_data):
    """Mandatory test (part 1): campus admin cannot verify answer outside campus scope (403)."""
    asha_h = login_headers(client, "asha@ng.org")  # Pune
    ravi_h = login_headers(client, "ravi@ng.org")  # Bengaluru
    blr_admin_h = login_headers(client, "blr_admin@ng.org")
    org_h = login_headers(client, "org@ng.org")

    did = _post_doubt(client, asha_h, base_data["subjects"]["python"])
    aid = client.post(
        f"/doubts/{did}/answers",
        json={"body": "Answer from Ravi to Asha's Pune doubt for verification test."},
        headers=ravi_h,
    ).json()["id"]

    # BLR admin cannot verify Pune doubt's answer -> 403
    assert client.post(f"/answers/{aid}/verify", headers=blr_admin_h).status_code == 403

    # Org admin can verify any campus
    assert client.post(f"/answers/{aid}/verify", headers=org_h).status_code == 200


def test_cannot_answer_solved_doubt_409(client, base_data):
    asha_h = login_headers(client, "asha@ng.org")
    ravi_h = login_headers(client, "ravi@ng.org")
    meera_h = login_headers(client, "meera@ng.org")
    did = _post_doubt(client, asha_h, base_data["subjects"]["python"], bounty=3)

    aid = client.post(
        f"/doubts/{did}/answers",
        json={"body": "Accepted answer that solves this doubt completely."},
        headers=ravi_h,
    ).json()["id"]
    assert client.post(f"/doubts/{did}/accept/{aid}", headers=asha_h).status_code == 200

    # Answering a solved doubt -> 409
    late = client.post(
        f"/doubts/{did}/answers",
        json={"body": "Late answer after the doubt was already marked solved."},
        headers=meera_h,
    )
    assert late.status_code == 409
