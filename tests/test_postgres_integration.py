"""
Live PostgreSQL integration tests against the database configured in .env.
Run with:
    $env:RUN_PG_TESTS="1"; $env:USE_SQLITE="0"; python -m pytest tests/test_postgres_integration.py -v

Creates isolated `pgtest_<uuid>` records and cleans up only its own rows,
leaving all existing seeded demo data untouched.
"""
import os
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_PG_TESTS") != "1",
    reason="Set RUN_PG_TESTS=1 to run live PostgreSQL integration tests",
)

from backend.database import get_conn
from backend.main import app
from expire_doubts import run_expiry_sweep


def _login(client: TestClient, email: str, password: str = "pgtestpass123") -> dict:
    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="module")
def pg_env():
    tag = uuid.uuid4().hex[:8]
    conn = get_conn()
    cur = conn.cursor()
    pw_hash = bcrypt.hashpw(b"pgtestpass123", bcrypt.gensalt()).decode("utf-8")

    created_campuses = []
    created_subjects = []
    created_users = []

    try:
        # 2 isolated campuses
        cur.execute(
            "INSERT INTO campuses (name, location) VALUES (%s, %s) RETURNING id",
            (f"pgtest_campus_a_{tag}", "LocA"),
        )
        c_a = cur.fetchone()[0]
        created_campuses.append(c_a)

        cur.execute(
            "INSERT INTO campuses (name, location) VALUES (%s, %s) RETURNING id",
            (f"pgtest_campus_b_{tag}", "LocB"),
        )
        c_b = cur.fetchone()[0]
        created_campuses.append(c_b)

        # 1 isolated active subject
        cur.execute(
            "INSERT INTO subjects (slug, name, is_active) VALUES (%s, %s, TRUE) RETURNING id",
            (f"pgtest_subj_{tag}", f"PGTest Subject {tag}"),
        )
        subj_id = cur.fetchone()[0]
        created_subjects.append(subj_id)

        # Isolated users: org_admin, campus_admin (A & B), 4 members
        users = {}
        specs = [
            ("org_admin", f"PG Org {tag}", f"pgtest_org_{tag}@ng.org", "org_admin", c_a),
            ("admin_a", f"PG AdminA {tag}", f"pgtest_admina_{tag}@ng.org", "campus_admin", c_a),
            ("admin_b", f"PG AdminB {tag}", f"pgtest_adminb_{tag}@ng.org", "campus_admin", c_b),
            ("m1", f"PG M1 {tag}", f"pgtest_m1_{tag}@ng.org", "member", c_a),
            ("m2", f"PG M2 {tag}", f"pgtest_m2_{tag}@ng.org", "member", c_b),
            ("m3", f"PG M3 {tag}", f"pgtest_m3_{tag}@ng.org", "member", c_a),
            ("m4", f"PG M4 {tag}", f"pgtest_m4_{tag}@ng.org", "member", c_a),
        ]
        for key, name, email, role, cid in specs:
            cur.execute(
                """
                INSERT INTO users (name, email, password_hash, role, campus_id)
                VALUES (%s, %s, %s, %s, %s) RETURNING id
                """,
                (name, email, pw_hash, role, cid),
            )
            uid = cur.fetchone()[0]
            created_users.append(uid)
            users[key] = {"id": uid, "email": email, "campus_id": cid, "role": role}

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

    with TestClient(app) as client:
        yield {
            "tag": tag,
            "campuses": {"a": c_a, "b": c_b},
            "subject_id": subj_id,
            "users": users,
            "client": client,
        }

    # Cleanup ONLY rows created by this test module
    clean_conn = get_conn()
    clean_cur = clean_conn.cursor()
    try:
        user_ids = tuple(created_users)
        clean_cur.execute(
            "DELETE FROM notifications WHERE user_id = ANY(%s)",
            (list(user_ids),),
        )
        clean_cur.execute(
            "DELETE FROM reports WHERE reporter_id = ANY(%s)",
            (list(user_ids),),
        )
        clean_cur.execute(
            "DELETE FROM answer_upvotes WHERE user_id = ANY(%s) OR answer_id IN (SELECT id FROM answers WHERE author_id = ANY(%s))",
            (list(user_ids), list(user_ids)),
        )
        clean_cur.execute(
            "DELETE FROM bounty_ledger WHERE user_id = ANY(%s)",
            (list(user_ids),),
        )
        clean_cur.execute(
            "DELETE FROM answers WHERE author_id = ANY(%s) OR doubt_id IN (SELECT id FROM doubts WHERE asker_id = ANY(%s))",
            (list(user_ids), list(user_ids)),
        )
        clean_cur.execute(
            "DELETE FROM doubts WHERE asker_id = ANY(%s)",
            (list(user_ids),),
        )
        clean_cur.execute(
            "DELETE FROM digests WHERE campus_id = ANY(%s)",
            (created_campuses,),
        )
        clean_cur.execute(
            "DELETE FROM users WHERE id = ANY(%s)",
            (list(user_ids),),
        )
        clean_cur.execute(
            "DELETE FROM subjects WHERE id = ANY(%s)",
            (created_subjects,),
        )
        clean_cur.execute(
            "DELETE FROM campuses WHERE id = ANY(%s)",
            (created_campuses,),
        )
        clean_conn.commit()
    finally:
        clean_cur.close()
        clean_conn.close()


def test_pg_connection_and_for_update_locking(pg_env):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("SELECT current_database()")
        db_name = cur.fetchone()[0]
        assert db_name == os.getenv("DB_NAME", "doubtbounty")

        cur.execute("SELECT id FROM users WHERE id = %s FOR UPDATE", (pg_env["users"]["m1"]["id"],))
        assert cur.fetchone()[0] == pg_env["users"]["m1"]["id"]
        conn.commit()
    finally:
        cur.close()
        conn.close()


def test_pg_auth_and_rbac(pg_env):
    client = pg_env["client"]
    m1_h = _login(client, pg_env["users"]["m1"]["email"])
    assert client.get("/me", headers=m1_h).json()["current_weekly_bounty_left"] == 20
    assert client.get("/me").status_code == 401
    assert (
        client.post(
            "/campuses",
            json={"name": f"forbidden_{pg_env['tag']}", "location": "X"},
            headers=m1_h,
        ).status_code
        == 403
    )


def test_pg_doubt_answer_upvote_accept_verify_flow(pg_env):
    client = pg_env["client"]
    subj_id = pg_env["subject_id"]
    m1_h = _login(client, pg_env["users"]["m1"]["email"])
    m2_h = _login(client, pg_env["users"]["m2"]["email"])
    m3_h = _login(client, pg_env["users"]["m3"]["email"])
    admin_a_h = _login(client, pg_env["users"]["admin_a"]["email"])
    admin_b_h = _login(client, pg_env["users"]["admin_b"]["email"])

    # Create doubt (bounty 6) -> remaining 14
    d = client.post(
        "/doubts",
        json={
            "subject_id": subj_id,
            "title": "PG integration test doubt title",
            "description": "Detailed description of the PostgreSQL integration test doubt.",
            "what_i_tried": "I tested the query locally and verified the input edge cases.",
            "bounty_points": 6,
        },
        headers=m1_h,
    )
    assert d.status_code == 201, d.text
    did = d.json()["id"]
    assert d.json()["remaining_weekly_bounty"] == 14

    # Self-answer -> 409
    assert (
        client.post(
            f"/doubts/{did}/answers",
            json={"body": "Self answer attempt with more than twenty characters."},
            headers=m1_h,
        ).status_code
        == 409
    )

    # m2 posts answer, edits it
    a = client.post(
        f"/doubts/{did}/answers",
        json={"body": "Initial PostgreSQL answer body with sufficient length."},
        headers=m2_h,
    )
    assert a.status_code == 201, a.text
    aid = a.json()["id"]

    edit = client.patch(
        f"/answers/{aid}",
        json={"body": "Edited PostgreSQL answer body with sufficient length."},
        headers=m2_h,
    )
    assert edit.status_code == 200

    # Upvote: self -> 409; m3 toggle on -> 1
    assert client.post(f"/answers/{aid}/upvote", headers=m2_h).status_code == 409
    up = client.post(f"/answers/{aid}/upvote", headers=m3_h)
    assert up.status_code == 200 and up.json()["upvotes"] == 1

    # Accept answer -> solved, m2 earns 6, second accept -> 409
    acc = client.post(f"/doubts/{did}/accept/{aid}", headers=m1_h)
    assert acc.status_code == 200 and acc.json()["status"] == "solved"
    assert client.get("/me", headers=m2_h).json()["total_earned_points"] >= 6
    assert client.post(f"/doubts/{did}/accept/{aid}", headers=m1_h).status_code == 409

    # Mentor verification: admin_b (outside campus A) -> 403; admin_a -> 200
    assert client.post(f"/answers/{aid}/verify", headers=admin_b_h).status_code == 403
    assert client.post(f"/answers/{aid}/verify", headers=admin_a_h).status_code == 200


def test_pg_leaderboard_reports_digest_and_expiry(pg_env):
    client = pg_env["client"]
    subj_id = pg_env["subject_id"]
    m1_h = _login(client, pg_env["users"]["m1"]["email"])
    m2_h = _login(client, pg_env["users"]["m2"]["email"])
    m3_h = _login(client, pg_env["users"]["m3"]["email"])
    m4_h = _login(client, pg_env["users"]["m4"]["email"])
    admin_a_h = _login(client, pg_env["users"]["admin_a"]["email"])
    org_h = _login(client, pg_env["users"]["org_admin"]["email"])

    # Leaderboard returns m2 from previous test
    lb = client.get(
        "/leaderboard",
        params={"campus_id": pg_env["campuses"]["b"], "subject_id": subj_id},
        headers=m1_h,
    )
    assert lb.status_code == 200
    assert len(lb.json()["items"]) >= 1

    # Post a doubt to test 3-report auto-hide + restore
    d2 = client.post(
        "/doubts",
        json={
            "subject_id": subj_id,
            "title": "PG report moderation test doubt",
            "description": "Testing 3-report auto-hide and campus admin moderation restore.",
            "what_i_tried": "Tried reviewing the documentation and reproducing the issue.",
            "bounty_points": 2,
        },
        headers=m1_h,
    ).json()["id"]

    r1 = client.post(
        "/reports",
        json={"target_type": "doubt", "target_id": d2, "reason": "Test report 1"},
        headers=m2_h,
    )
    assert r1.status_code == 201
    rep_id = r1.json()["id"]
    assert (
        client.post(
            "/reports",
            json={"target_type": "doubt", "target_id": d2, "reason": "Dup"},
            headers=m2_h,
        ).status_code
        == 409
    )
    r2 = client.post("/reports", json={"target_type": "doubt", "target_id": d2, "reason": "Reason 2"}, headers=m3_h)
    assert r2.status_code == 201, r2.text
    r3 = client.post("/reports", json={"target_type": "doubt", "target_id": d2, "reason": "Reason 3"}, headers=m4_h)
    assert r3.status_code == 201, r3.text
    assert r3.json()["auto_hidden"] is True
    assert client.get(f"/doubts/{d2}", headers=m2_h).status_code == 404

    assert (
        client.post(
            f"/moderation/reports/{rep_id}/resolve",
            json={"resolution": "restore"},
            headers=admin_a_h,
        ).status_code
        == 200
    )
    assert client.get(f"/doubts/{d2}", headers=m2_h).status_code == 200

    # Generate campus digest twice (replaces cleanly)
    dg1 = client.post(
        "/digest/generate",
        json={"campus_id": pg_env["campuses"]["a"]},
        headers=org_h,
    )
    dg2 = client.post(
        "/digest/generate",
        json={"campus_id": pg_env["campuses"]["a"]},
        headers=org_h,
    )
    assert dg1.status_code == 200 and dg2.status_code == 200

    # Insert an old (169h) open doubt for m1 and verify expire_doubts.run_expiry_sweep
    old_time = datetime.now(timezone.utc) - timedelta(hours=169)
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            INSERT INTO doubts (
                asker_id, campus_id, subject_id, title, description,
                what_i_tried, bounty_points, week_key, status, created_at
            )
            VALUES (%s, %s, %s, 'PG expiry test doubt', 'Old doubt description over 20 chars',
                    'Old what i tried section over 20 chars', 3, '2026-W01', 'open', %s)
            RETURNING id
            """,
            (pg_env["users"]["m1"]["id"], pg_env["campuses"]["a"], subj_id, old_time),
        )
        old_did = cur.fetchone()[0]
        conn.commit()
    finally:
        cur.close()
        conn.close()

    sweep = run_expiry_sweep()
    assert sweep["expired_count"] >= 1
    assert client.get(f"/doubts/{old_did}", headers=m1_h).json()["status"] == "expired"
