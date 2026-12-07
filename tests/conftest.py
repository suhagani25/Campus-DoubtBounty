import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import bcrypt
import pytest
from fastapi.testclient import TestClient

# Ensure SQLite mode is active for unit tests unless running live PostgreSQL tests
if os.getenv("RUN_PG_TESTS") != "1":
    os.environ["USE_SQLITE"] = "1"

from backend.main import app
import backend.time_helpers as time_helpers
import backend.wallet as wallet_mod
import backend.routers.accounts as accounts_router
import backend.routers.campuses as campuses_router
import backend.routers.subjects as subjects_router
import backend.routers.doubts as doubts_router
import backend.routers.answers as answers_router
import backend.routers.moderation as moderation_router
import expire_doubts


SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schema.sql"


def _adapt_schema_for_sqlite(sql: str) -> str:
    sql = re.sub(r"\bSERIAL\s+PRIMARY\s+KEY\b", "INTEGER PRIMARY KEY AUTOINCREMENT", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\bTIMESTAMPTZ\b", "TIMESTAMP", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\bJSONB\b", "TEXT", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\bNOW\(\)", "CURRENT_TIMESTAMP", sql, flags=re.IGNORECASE)
    return sql


class FakeClock:
    def __init__(self, initial: datetime):
        self.current = initial

    def now(self) -> datetime:
        return self.current

    def set(self, dt: datetime):
        self.current = dt


@pytest.fixture
def clock(monkeypatch):
    # Default: Wednesday 2026-12-02 10:00 UTC (15:30 IST, 2026-W49)
    fc = FakeClock(datetime(2026, 12, 2, 10, 0, 0, tzinfo=timezone.utc))
    for mod in (
        time_helpers,
        wallet_mod,
        accounts_router,
        campuses_router,
        subjects_router,
        doubts_router,
        answers_router,
        moderation_router,
        expire_doubts,
    ):
        if hasattr(mod, "now_utc"):
            monkeypatch.setattr(mod, "now_utc", fc.now)
    return fc


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = str(tmp_path / "test_db.sqlite")
    monkeypatch.setenv("USE_SQLITE", "1")
    monkeypatch.setenv("SQLITE_DB_PATH", path)

    raw_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    sqlite_sql = _adapt_schema_for_sqlite(raw_sql)

    conn = sqlite3.connect(path)
    conn.executescript(sqlite_sql)
    conn.commit()
    conn.close()
    return path


@pytest.fixture
def client(db_path, clock):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def base_data(db_path):
    """Create 2 campuses, 2 subjects, and 6 users (org_admin, 2 campus_admins, 4 members)."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    pw_hash = bcrypt.hashpw(b"password123", bcrypt.gensalt()).decode("utf-8")

    cur.execute("INSERT INTO campuses (name, location) VALUES ('Pune', 'MH')")
    pune_id = cur.lastrowid
    cur.execute("INSERT INTO campuses (name, location) VALUES ('Bengaluru', 'KA')")
    blr_id = cur.lastrowid

    cur.execute("INSERT INTO subjects (slug, name, is_active) VALUES ('python', 'Python', 1)")
    py_id = cur.lastrowid
    cur.execute("INSERT INTO subjects (slug, name, is_active) VALUES ('sql', 'SQL', 1)")
    sql_id = cur.lastrowid
    cur.execute("INSERT INTO subjects (slug, name, is_active) VALUES ('archived', 'Archived', 0)")
    inactive_id = cur.lastrowid

    users = {}
    specs = [
        ("org_admin", "Org Admin", "org@ng.org", "org_admin", pune_id),
        ("pune_admin", "Pune Admin", "pune_admin@ng.org", "campus_admin", pune_id),
        ("blr_admin", "BLR Admin", "blr_admin@ng.org", "campus_admin", blr_id),
        ("m1", "Asha", "asha@ng.org", "member", pune_id),
        ("m2", "Ravi", "ravi@ng.org", "member", blr_id),
        ("m3", "Meera", "meera@ng.org", "member", pune_id),
        ("m4", "Kabir", "kabir@ng.org", "member", pune_id),
    ]
    for key, name, email, role, cid in specs:
        cur.execute(
            "INSERT INTO users (name, email, password_hash, role, campus_id) VALUES (?, ?, ?, ?, ?)",
            (name, email, pw_hash, role, cid),
        )
        users[key] = {"id": cur.lastrowid, "email": email, "campus_id": cid, "role": role}

    conn.commit()
    conn.close()
    return {
        "campuses": {"pune": pune_id, "blr": blr_id},
        "subjects": {"python": py_id, "sql": sql_id, "inactive": inactive_id},
        "users": users,
    }


def login_headers(client: TestClient, email: str, password: str = "password123") -> dict:
    resp = client.post("/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
