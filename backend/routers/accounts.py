import bcrypt
from fastapi import APIRouter, Depends, HTTPException

from backend.auth import create_token, get_current_user
from backend.database import get_conn
from backend.schemas import LoginRequest, RegisterRequest
from backend.time_helpers import get_ist_week_key, now_utc
from backend.wallet import get_earned_points, get_remaining_weekly_bounty

router = APIRouter(tags=["Authentication"])


@router.post("/auth/register", status_code=201)
def register(user: RegisterRequest):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id FROM campuses WHERE id = %s", (user.campus_id,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=404, detail="Campus not found")

        cur.execute("SELECT id FROM users WHERE LOWER(email) = LOWER(%s)", (user.email,))
        if cur.fetchone() is not None:
            raise HTTPException(status_code=409, detail="Email already registered")

        hashed_password = bcrypt.hashpw(
            user.password.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")

        cur.execute(
            """
            INSERT INTO users (name, email, password_hash, role, campus_id, created_at)
            VALUES (%s, %s, %s, 'member', %s, %s)
            RETURNING id, name, email, role, campus_id
            """,
            (user.name, user.email, hashed_password, user.campus_id, now_utc()),
        )
        new_user = cur.fetchone()
        conn.commit()

        return {
            "message": "Registration successful",
            "user": {
                "id": new_user[0],
                "name": new_user[1],
                "email": new_user[2],
                "role": new_user[3],
                "campus_id": new_user[4],
            },
        }
    except HTTPException:
        conn.rollback()
        raise
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


@router.post("/auth/login")
def login(user: LoginRequest):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT id, name, email, password_hash, role, campus_id, is_active
            FROM users
            WHERE LOWER(email) = LOWER(%s)
            """,
            (user.email,),
        )
        existing_user = cur.fetchone()
        if existing_user is None or not existing_user[6]:
            raise HTTPException(status_code=401, detail="Invalid email or password")

        password_check = bcrypt.checkpw(
            user.password.encode("utf-8"),
            existing_user[3].encode("utf-8"),
        )
        if not password_check:
            raise HTTPException(status_code=401, detail="Invalid email or password")

        token = create_token(
            {
                "id": existing_user[0],
                "role": existing_user[4],
                "campus_id": existing_user[5],
            }
        )
        return {
            "message": "Login successful",
            "access_token": token,
            "token_type": "bearer",
        }
    finally:
        cur.close()
        conn.close()


def _build_me_response(user: dict) -> dict:
    conn = get_conn()
    cur = conn.cursor()
    try:
        week_key = get_ist_week_key()
        remaining = get_remaining_weekly_bounty(cur, user["id"], week_key)
        earned = get_earned_points(cur, user["id"])
        return {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "role": user["role"],
            "campus_id": user["campus_id"],
            "campus": user["campus_name"],
            "week_key": week_key,
            "current_weekly_bounty_left": remaining,
            "total_earned_points": earned,
        }
    finally:
        cur.close()
        conn.close()


@router.get("/me")
def me(user=Depends(get_current_user)):
    return _build_me_response(user)


@router.get("/auth/me")
def auth_me(user=Depends(get_current_user)):
    return _build_me_response(user)
