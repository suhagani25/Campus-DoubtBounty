from tests.conftest import login_headers


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_register_always_member_and_duplicate_409(client, base_data):
    pune_id = base_data["campuses"]["pune"]
    resp = client.post(
        "/auth/register",
        json={
            "name": "New Student",
            "email": "New.Student@ng.org",
            "password": "securepassword",
            "campus_id": pune_id,
        },
    )
    assert resp.status_code == 201
    data = resp.json()["user"]
    assert data["role"] == "member"
    assert data["email"] == "new.student@ng.org"

    # Duplicate email (case-insensitive) -> 409
    dup = client.post(
        "/auth/register",
        json={
            "name": "Dup",
            "email": "new.student@ng.org",
            "password": "securepassword",
            "campus_id": pune_id,
        },
    )
    assert dup.status_code == 409


def test_login_wrong_password_and_unknown_email_return_401(client, base_data):
    r1 = client.post("/auth/login", json={"email": "asha@ng.org", "password": "wrongpassword"})
    r2 = client.post("/auth/login", json={"email": "nobody@ng.org", "password": "password123"})
    assert r1.status_code == 401
    assert r2.status_code == 401


def test_me_requires_auth_and_returns_bounty_info(client, base_data):
    assert client.get("/me").status_code == 401
    headers = login_headers(client, "asha@ng.org")
    resp = client.get("/me", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["role"] == "member"
    assert body["campus"] == "Pune"
    assert body["current_weekly_bounty_left"] == 20
    assert body["total_earned_points"] == 0


def test_campuses_and_subjects_rbac(client, base_data):
    member_h = login_headers(client, "asha@ng.org")
    org_h = login_headers(client, "org@ng.org")

    # Public campuses list
    assert client.get("/campuses").status_code == 200

    # Member cannot create campus (403)
    assert (
        client.post("/campuses", json={"name": "Dantewada", "location": "CG"}, headers=member_h).status_code
        == 403
    )

    # Org admin creates campus, duplicate -> 409
    assert (
        client.post("/campuses", json={"name": "Dantewada", "location": "CG"}, headers=org_h).status_code
        == 201
    )
    assert (
        client.post("/campuses", json={"name": "Dantewada", "location": "CG"}, headers=org_h).status_code
        == 409
    )

    # Member can list active subjects (2 active, 1 archived)
    subs = client.get("/subjects", headers=member_h)
    assert subs.status_code == 200
    assert len(subs.json()) == 2

    # Member cannot create subject (403)
    assert (
        client.post("/subjects", json={"name": "DSA", "slug": "dsa"}, headers=member_h).status_code
        == 403
    )

    # Org admin creates and toggles subject
    c_sub = client.post("/subjects", json={"name": "DSA", "slug": "dsa"}, headers=org_h)
    assert c_sub.status_code == 201
    sid = c_sub.json()["subject"]["id"]
    t_sub = client.patch(f"/subjects/{sid}", json={"is_active": False}, headers=org_h)
    assert t_sub.status_code == 200
    assert t_sub.json()["subject"]["is_active"] is False


def test_invalid_or_missing_jwt_returns_401(client):
    assert client.get("/me", headers={"Authorization": "Bearer invalid.token.here"}).status_code == 401
    assert client.get("/subjects").status_code == 401
