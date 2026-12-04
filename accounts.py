
from fastapi import APIRouter, HTTPException, Depends
import bcrypt

from database import get_conn
from schemas import RegisterRequest, LoginRequest
from auth import create_token, get_current_user


router = APIRouter(prefix="/auth", tags=["Authentication"])


# Register API
@router.post("/register")
def register(user: RegisterRequest):

    conn = get_conn()
    cur = conn.cursor()

    try:
        cur.execute(
            "SELECT id FROM users WHERE email = %s",
            (user.email,)
        )

        existing_user = cur.fetchone()

        if existing_user:
            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            )

        hashed_password = bcrypt.hashpw(
            user.password.encode("utf-8"),
            bcrypt.gensalt()
        ).decode("utf-8")

        cur.execute(
            """
            INSERT INTO users (name, email, password_hash)
            VALUES (%s, %s, %s)
            RETURNING id, name, email, role
            """,
            (user.name, user.email, hashed_password)
        )

        new_user = cur.fetchone()
        conn.commit()

        return {
            "message": "Registration successful",
            "user": {
                "id": new_user[0],
                "name": new_user[1],
                "email": new_user[2],
                "role": new_user[3]
            }
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()


# Login API
@router.post("/login")
def login(user: LoginRequest):

    conn = get_conn()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT id, name, email, password_hash, role
            FROM users
            WHERE email = %s
            """,
            (user.email,)
        )

        existing_user = cur.fetchone()

        if existing_user is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        password_check = bcrypt.checkpw(
            user.password.encode("utf-8"),
            existing_user[3].encode("utf-8")
        )

        if not password_check:
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        user_data = {
            "id": existing_user[0],
            "role": existing_user[4]
        }

        token = create_token(user_data)

        return {
            "message": "Login successful",
            "access_token": token,
            "token_type": "bearer"
        }

    finally:
        cur.close()
        conn.close()


# Logged-in user details API
@router.get("/me")
def me(user=Depends(get_current_user)):

    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"]
    }
