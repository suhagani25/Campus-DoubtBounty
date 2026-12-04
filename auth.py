
import jwt
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from database import get_conn


SECRET_KEY = "doubt_bounty_secret_key"
ALGORITHM = "HS256"

security = HTTPBearer(auto_error=False)


# 1. JWT Token Generate
def create_token(user):

    payload = {
        "sub": str(user["id"]),
        "role": user["role"],
        "exp": datetime.now(timezone.utc) + timedelta(minutes=30)
    }

    token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return token


# 2. JWT Token Verify
def verify_token(token):

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        return payload

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )


# 3. Current Logged-in User
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):

    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Token missing"
        )

    token = credentials.credentials

    payload = verify_token(token)

    user_id = payload["sub"]

    conn = get_conn()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT id, name, email, role
            FROM users
            WHERE id = %s
            """,
            (user_id,)
        )

        user = cur.fetchone()

        if user is None:
            raise HTTPException(
                status_code=401,
                detail="User not found"
            )

        return {
            "id": user[0],
            "name": user[1],
            "email": user[2],
            "role": user[3]
        }

    finally:
        cur.close()
        conn.close()


# 4. Role Permission Check
def require_roles(*roles):

    def check_role(user=Depends(get_current_user)):

        if user["role"] not in roles:
            raise HTTPException(
                status_code=403,
                detail="You do not have permission"
            )

        return user

    return check_role
