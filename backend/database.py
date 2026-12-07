import os
import re
import sqlite3
from dotenv import load_dotenv

load_dotenv()

try:
    import psycopg
    HAS_PSYCOPG3 = True
except ImportError:
    HAS_PSYCOPG3 = False

try:
    import psycopg2
    HAS_PSYCOPG2 = True
except ImportError:
    HAS_PSYCOPG2 = False


def is_sqlite() -> bool:
    return os.getenv("USE_SQLITE", "0") == "1"


def _translate_sql_for_sqlite(query: str) -> str:
    # Translate PostgreSQL placeholders and minor syntax differences for SQLite test runs
    sql = query.replace("%s", "?")
    sql = re.sub(r"\bILIKE\b", "LIKE", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\bFOR\s+UPDATE\b", "", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\bNOW\(\)", "CURRENT_TIMESTAMP", sql, flags=re.IGNORECASE)
    sql = re.sub(r"::jsonb\b", "", sql, flags=re.IGNORECASE)
    sql = re.sub(r"::timestamptz\b", "", sql, flags=re.IGNORECASE)
    return sql


class SQLiteCursorWrapper:
    def __init__(self, cursor: sqlite3.Cursor):
        self._cur = cursor

    def execute(self, query: str, params=None):
        sql = _translate_sql_for_sqlite(query)
        if params is None:
            return self._cur.execute(sql)
        # Convert datetime objects to ISO strings for consistent SQLite storage
        norm_params = tuple(
            p.isoformat() if hasattr(p, "isoformat") else p
            for p in params
        )
        return self._cur.execute(sql, norm_params)

    def executemany(self, query: str, seq_of_params):
        sql = _translate_sql_for_sqlite(query)
        return self._cur.executemany(sql, seq_of_params)

    def fetchone(self):
        return self._cur.fetchone()

    def fetchall(self):
        return self._cur.fetchall()

    @property
    def rowcount(self):
        return self._cur.rowcount

    def close(self):
        self._cur.close()


class SQLiteConnectionWrapper:
    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    def cursor(self):
        return SQLiteCursorWrapper(self._conn.cursor())

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()


def get_conn():
    if is_sqlite():
        db_path = os.getenv("SQLITE_DB_PATH", "test_doubtbounty.db")
        conn = sqlite3.connect(db_path, check_same_thread=False)
        conn.execute("PRAGMA foreign_keys = ON")
        return SQLiteConnectionWrapper(conn)

    database_url = os.getenv("DATABASE_URL")
    if HAS_PSYCOPG3:
        if database_url:
            return psycopg.connect(database_url)
        return psycopg.connect(
            dbname=os.getenv("DB_NAME", "doubtbounty"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "postgres"),
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432"),
        )

    if HAS_PSYCOPG2:
        if database_url:
            return psycopg2.connect(database_url)
        return psycopg2.connect(
            dbname=os.getenv("DB_NAME", "doubtbounty"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "postgres"),
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432"),
        )

    raise RuntimeError("No PostgreSQL driver found. Install psycopg[binary] or psycopg2-binary.")
