from datetime import timedelta
from tests.conftest import login_headers


def _post_doubt(client, headers, subject_id, bounty=5, title="Leaderboard test doubt title"):
    resp = client.post(
        "/doubts",
        json={
            "subject_id": subject_id,
            "title": title,
            "description": "Detailed description of the problem we are solving in this test.",
            "what_i_tried": "Tried solving this step by step and documented all intermediate values.",
            "bounty_points": bounty,
        },
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def test_leaderboard_scoring_br11_and_tiebreak_br12(client, base_data, clock):
    """Mandatory test: leaderboard ordering follows BR-11 and breaks ties per BR-12."""
    asha_h = login_headers(client, "asha@ng.org")
    ravi_h = login_headers(client, "ravi@ng.org")
    meera_h = login_headers(client, "meera@ng.org")
    kabir_h = login_headers(client, "kabir@ng.org")
    py_id = base_data["subjects"]["python"]

    # Both Ravi and Meera will get exactly 1 accepted answer with bounty=4 (score = 4 + 2 = 6)
    # Ravi's answer is accepted EARLIER than Meera's -> Ravi must win tie-break!
    d1 = _post_doubt(client, asha_h, py_id, bounty=4, title="Doubt 1 for tie break test")
    a1 = client.post(
        f"/doubts/{d1}/answers",
        json={"body": "Ravi's explanation with clear steps for tie-break testing."},
        headers=ravi_h,
    ).json()["id"]
    client.post(f"/doubts/{d1}/accept/{a1}", headers=asha_h)

    clock.set(clock.now() + timedelta(minutes=10))
    d2 = _post_doubt(client, kabir_h, py_id, bounty=4, title="Doubt 2 for tie break test")
    a2 = client.post(
        f"/doubts/{d2}/answers",
        json={"body": "Meera's explanation with clear steps for tie-break testing."},
        headers=meera_h,
    ).json()["id"]
    client.post(f"/doubts/{d2}/accept/{a2}", headers=kabir_h)

    lb = client.get("/leaderboard", headers=asha_h).json()["items"]
    assert len(lb) == 2
    assert lb[0]["name"] == "Ravi"
    assert lb[0]["score"] == 6.0
    assert lb[1]["name"] == "Meera"
    assert lb[1]["score"] == 6.0

    # Now Meera gets 1 upvote (+0.5) -> Meera's score becomes 6.5 > 6.0 and overtakes Ravi
    client.post(f"/answers/{a2}/upvote", headers=asha_h)
    lb2 = client.get("/leaderboard", headers=asha_h).json()["items"]
    assert lb2[0]["name"] == "Meera"
    assert lb2[0]["score"] == 6.5


def test_abuse_reports_auto_hide_at_3_and_campus_scope_403(client, base_data):
    """Mandatory test: 3 reports auto-hide; campus admin cannot resolve outside scope (403)."""
    asha_h = login_headers(client, "asha@ng.org")  # Pune
    ravi_h = login_headers(client, "ravi@ng.org")
    meera_h = login_headers(client, "meera@ng.org")
    kabir_h = login_headers(client, "kabir@ng.org")
    blr_admin_h = login_headers(client, "blr_admin@ng.org")
    pune_admin_h = login_headers(client, "pune_admin@ng.org")

    did = _post_doubt(client, asha_h, base_data["subjects"]["python"])

    # First report by Ravi
    r1 = client.post(
        "/reports",
        json={"target_type": "doubt", "target_id": did, "reason": "Spam content"},
        headers=ravi_h,
    )
    assert r1.status_code == 201 and r1.json()["auto_hidden"] is False
    rep_id = r1.json()["id"]

    # Duplicate report by Ravi -> 409
    assert (
        client.post(
            "/reports",
            json={"target_type": "doubt", "target_id": did, "reason": "Again"},
            headers=ravi_h,
        ).status_code
        == 409
    )

    # 2nd and 3rd reports -> auto-hides
    client.post(
        "/reports",
        json={"target_type": "doubt", "target_id": did, "reason": "Off-topic"},
        headers=meera_h,
    )
    r3 = client.post(
        "/reports",
        json={"target_type": "doubt", "target_id": did, "reason": "Abuse"},
        headers=kabir_h,
    )
    assert r3.status_code == 201 and r3.json()["auto_hidden"] is True

    # Hidden doubt returns 404 to non-moderator
    assert client.get(f"/doubts/{did}", headers=ravi_h).status_code == 404

    # BLR admin cannot resolve Pune doubt report -> 403
    assert (
        client.post(
            f"/moderation/reports/{rep_id}/resolve",
            json={"resolution": "restore"},
            headers=blr_admin_h,
        ).status_code
        == 403
    )

    # Pune admin restores it -> visible again
    res = client.post(
        f"/moderation/reports/{rep_id}/resolve",
        json={"resolution": "restore"},
        headers=pune_admin_h,
    )
    assert res.status_code == 200
    assert client.get(f"/doubts/{did}", headers=ravi_h).status_code == 200


def test_collusion_flags_br13(client, base_data):
    asha_h = login_headers(client, "asha@ng.org")
    ravi_h = login_headers(client, "ravi@ng.org")
    org_h = login_headers(client, "org@ng.org")
    py_id = base_data["subjects"]["python"]

    # Asha accepts 2 of Ravi's answers, Ravi accepts 2 of Asha's answers
    for _ in range(2):
        d_a = _post_doubt(client, asha_h, py_id, bounty=2, title="Asha asks Ravi for collusion")
        ans_r = client.post(
            f"/doubts/{d_a}/answers",
            json={"body": "Ravi answers Asha with enough characters to pass."},
            headers=ravi_h,
        ).json()["id"]
        client.post(f"/doubts/{d_a}/accept/{ans_r}", headers=asha_h)

        d_r = _post_doubt(client, ravi_h, py_id, bounty=2, title="Ravi asks Asha for collusion")
        ans_a = client.post(
            f"/doubts/{d_r}/answers",
            json={"body": "Asha answers Ravi with enough characters to pass."},
            headers=asha_h,
        ).json()["id"]
        client.post(f"/doubts/{d_r}/accept/{ans_a}", headers=ravi_h)

    flags = client.get("/moderation/flags", headers=org_h)
    assert flags.status_code == 200
    assert len(flags.json()["flags"]) == 1


def test_weekly_digest_regenerate_replaces_existing(client, base_data):
    """Mandatory test: regenerating a weekly digest for same week and campus replaces existing."""
    asha_h = login_headers(client, "asha@ng.org")
    org_h = login_headers(client, "org@ng.org")
    pune_id = base_data["campuses"]["pune"]
    py_id = base_data["subjects"]["python"]

    _post_doubt(client, asha_h, py_id, bounty=2, title="Digest test doubt number one")
    d1 = client.post(
        "/digest/generate",
        json={"week": "2026-W49", "campus_id": pune_id},
        headers=org_h,
    )
    assert d1.status_code == 200
    assert d1.json()["payload"]["total_doubts_posted"] == 1

    # Post a 2nd doubt and regenerate
    _post_doubt(client, asha_h, py_id, bounty=2, title="Digest test doubt number two")
    d2 = client.post(
        "/digest/generate",
        json={"week": "2026-W49", "campus_id": pune_id},
        headers=org_h,
    )
    assert d2.status_code == 200
    assert d2.json()["payload"]["total_doubts_posted"] == 2

    fetched = client.get("/digest", params={"week": "2026-W49", "campus_id": pune_id}, headers=asha_h)
    assert fetched.status_code == 200
    assert fetched.json()["payload"]["total_doubts_posted"] == 2

    # Org-wide digest (campus_id=None) also works and replaces cleanly
    org_d1 = client.post("/digest/generate", json={"week": "2026-W49"}, headers=org_h)
    org_d2 = client.post("/digest/generate", json={"week": "2026-W49"}, headers=org_h)
    assert org_d1.status_code == 200 and org_d2.status_code == 200


def test_user_profile_notifications_and_subject_stats(client, base_data):
    asha_h = login_headers(client, "asha@ng.org")
    ravi_h = login_headers(client, "ravi@ng.org")
    ravi_id = base_data["users"]["m2"]["id"]

    did = _post_doubt(client, asha_h, base_data["subjects"]["python"], bounty=5)
    aid = client.post(
        f"/doubts/{did}/answers",
        json={"body": "Answer for profile and notification verification test."},
        headers=ravi_h,
    ).json()["id"]
    client.post(f"/doubts/{did}/accept/{aid}", headers=asha_h)

    # Asha has answer_posted notification, Ravi has answer_accepted notification
    ravi_notifs = client.get("/notifications", headers=ravi_h).json()
    assert len(ravi_notifs) == 1
    client.post(
        "/notifications/read",
        json={"notification_ids": [ravi_notifs[0]["id"]]},
        headers=ravi_h,
    )
    assert client.get("/notifications", headers=ravi_h).json() == []

    prof = client.get(f"/users/{ravi_id}/profile", headers=asha_h)
    assert prof.status_code == 200
    assert prof.json()["total_earned_points"] == 5
    assert prof.json()["accepted_answers_count"] == 1

    stats = client.get("/stats/subjects", headers=asha_h)
    assert stats.status_code == 200
    assert len(stats.json()) == 2
