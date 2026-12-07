from datetime import datetime, timedelta, timezone
from tests.conftest import login_headers


def _valid_doubt_payload(subject_id: int, bounty: int = 5, suffix: str = ""):
    return {
        "subject_id": subject_id,
        "title": f"How does SQL window RANK work? {suffix}".strip(),
        "description": "I am trying to understand the difference between RANK() and DENSE_RANK() on ties.",
        "what_i_tried": "I ran both functions on a 5-row sample table and saw gaps in RANK() output.",
        "bounty_points": bounty,
    }


def test_weekly_budget_exceeded_409_and_withdraw_refunds(client, base_data, clock):
    """Mandatory test: exceeds 20-pt weekly budget -> 409; withdraw within 15 min refunds points."""
    h = login_headers(client, "asha@ng.org")
    sid = base_data["subjects"]["sql"]

    # Post 2 doubts of 10 points each = 20 points spent
    r1 = client.post("/doubts", json=_valid_doubt_payload(sid, 10, "1"), headers=h)
    assert r1.status_code == 201
    assert r1.json()["remaining_weekly_bounty"] == 10

    r2 = client.post("/doubts", json=_valid_doubt_payload(sid, 10, "2"), headers=h)
    assert r2.status_code == 201
    assert r2.json()["remaining_weekly_bounty"] == 0
    d2_id = r2.json()["id"]

    # 3rd doubt with 1 point -> 409
    r3 = client.post("/doubts", json=_valid_doubt_payload(sid, 1, "3"), headers=h)
    assert r3.status_code == 409

    # Withdraw d2 within 15 minutes -> refunds 10 points
    w = client.delete(f"/doubts/{d2_id}", headers=h)
    assert w.status_code == 200
    assert w.json()["remaining_weekly_bounty"] == 10

    # Now a new 10-point doubt succeeds
    r4 = client.post("/doubts", json=_valid_doubt_payload(sid, 10, "4"), headers=h)
    assert r4.status_code == 201
    assert r4.json()["remaining_weekly_bounty"] == 0


def test_doubt_validation_422_what_i_tried_and_inactive_subject(client, base_data):
    """Mandatory test: what_i_tried < 20 chars -> 422; inactive subject -> 422."""
    h = login_headers(client, "asha@ng.org")
    sid = base_data["subjects"]["python"]
    bad = _valid_doubt_payload(sid, 5)
    bad["what_i_tried"] = "too short"
    assert client.post("/doubts", json=bad, headers=h).status_code == 422

    inactive_sid = base_data["subjects"]["inactive"]
    assert client.post("/doubts", json=_valid_doubt_payload(inactive_sid, 5), headers=h).status_code == 422


def test_daily_doubt_limit_429(client, base_data):
    """BR-2: at most 4 doubts per IST day -> 5th fails with 429."""
    h = login_headers(client, "asha@ng.org")
    sid = base_data["subjects"]["python"]
    for i in range(4):
        r = client.post("/doubts", json=_valid_doubt_payload(sid, 2, str(i)), headers=h)
        assert r.status_code == 201

    r5 = client.post("/doubts", json=_valid_doubt_payload(sid, 2, "5th"), headers=h)
    assert r5.status_code == 429


def test_ist_week_boundary_sunday_2359_vs_monday_0000(client, base_data, clock):
    """Mandatory test: Sunday 23:59 IST and Monday 00:00 IST fall into different weeks & 20-pt budgets."""
    h = login_headers(client, "asha@ng.org")
    sid = base_data["subjects"]["python"]

    # Sunday 2026-12-06 23:59 IST == 2026-12-06 18:29 UTC (Week 2026-W49)
    clock.set(datetime(2026, 12, 6, 18, 29, 0, tzinfo=timezone.utc))
    r1 = client.post("/doubts", json=_valid_doubt_payload(sid, 10, "sun1"), headers=h)
    r2 = client.post("/doubts", json=_valid_doubt_payload(sid, 10, "sun2"), headers=h)
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r1.json()["week_key"] == "2026-W49"
    assert r2.json()["remaining_weekly_bounty"] == 0

    # Monday 2026-12-07 00:00 IST == 2026-12-06 18:30 UTC (Week 2026-W50)
    clock.set(datetime(2026, 12, 6, 18, 30, 0, tzinfo=timezone.utc))
    r3 = client.post("/doubts", json=_valid_doubt_payload(sid, 10, "mon1"), headers=h)
    assert r3.status_code == 201
    assert r3.json()["week_key"] == "2026-W50"
    assert r3.json()["remaining_weekly_bounty"] == 10


def test_withdraw_fails_after_15_min_or_with_answers_or_non_asker(client, base_data, clock):
    asha_h = login_headers(client, "asha@ng.org")
    ravi_h = login_headers(client, "ravi@ng.org")
    sid = base_data["subjects"]["python"]

    d1 = client.post("/doubts", json=_valid_doubt_payload(sid, 5, "w1"), headers=asha_h).json()["id"]
    # Non-asker -> 403
    assert client.delete(f"/doubts/{d1}", headers=ravi_h).status_code == 403

    # Advance 16 minutes -> 409
    clock.set(clock.now() + timedelta(minutes=16))
    assert client.delete(f"/doubts/{d1}", headers=asha_h).status_code == 409

    # New doubt with an answer -> 409
    d2 = client.post("/doubts", json=_valid_doubt_payload(sid, 5, "w2"), headers=asha_h).json()["id"]
    ans = client.post(
        f"/doubts/{d2}/answers",
        json={"body": "Here is a detailed step-by-step explanation of the issue."},
        headers=ravi_h,
    )
    assert ans.status_code == 201
    assert client.delete(f"/doubts/{d2}", headers=asha_h).status_code == 409


def test_browse_search_and_filter_doubts(client, base_data):
    asha_h = login_headers(client, "asha@ng.org")
    ravi_h = login_headers(client, "ravi@ng.org")
    py_id = base_data["subjects"]["python"]
    sql_id = base_data["subjects"]["sql"]

    d1 = client.post("/doubts", json=_valid_doubt_payload(py_id, 3, "PythonUnique"), headers=asha_h).json()["id"]
    d2 = client.post("/doubts", json=_valid_doubt_payload(sql_id, 8, "WindowUnique"), headers=asha_h).json()["id"]
    client.post(
        f"/doubts/{d1}/answers",
        json={"body": "Detailed Python explanation that is long enough to pass."},
        headers=ravi_h,
    )

    res = client.get("/doubts", params={"unanswered_only": True, "sort": "highest_bounty"}, headers=asha_h)
    assert res.status_code == 200
    items = res.json()["items"]
    assert len(items) == 1
    assert items[0]["id"] == d2

    search = client.get("/doubts", params={"q": "WindowUnique"}, headers=asha_h)
    assert search.status_code == 200
    assert len(search.json()["items"]) == 1
    assert search.json()["items"][0]["id"] == d2
