import base64
import hashlib
import hmac
import json
import os
from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.database import get_conn

try:
    import jwt as pyjwt
    HAS_PYJWT = True
except ImportError:
    HAS_PYJWT = False

SECRET_KEY = os.getenv("JWT_SECRET_KEY", "doubt_bounty_secret_key")
ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "30"))

security = HTTPBearer(auto_error=False)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def _encode_hs256(payload: dict, secret: str) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    to_sign_payload = {}
    for k, v in payload.items():
        if isinstance(v, datetime):
            to_sign_payload[k] = int(v.timestamp())
        else:
            to_sign_payload[k] = v
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(to_sign_payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def _decode_hs256(token: str, secret: str) -> dict:
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Invalid token format")
    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    actual_sig = _b64url_decode(sig_b64)
    if not hmac.compare_digest(expected_sig, actual_sig):
        raise ValueError("Invalid signature")
    payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    exp = payload.get("exp")
    if exp is None or datetime.now(timezone.utc).timestamp() > float(exp):
        raise ValueError("Token expired")
    return payload


# 1. JWT Token Generate (BR-17: 30 min expiry, carries user id, role, campus_id)
def create_token(user: dict) -> str:
    payload = {
        "sub": str(user["id"]),
        "role": user["role"],
        "campus_id": user["campus_id"],
        "exp": datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRE_MINUTES),
    }
    if HAS_PYJWT:
        return pyjwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return _encode_hs256(payload, SECRET_KEY)


# 2. JWT Token Verify
def verify_token(token: str) -> dict:
    try:
        if HAS_PYJWT:
            return pyjwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return _decode_hs256(token, SECRET_KEY)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


# 3. Current Logged-in User
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Token missing")

    payload = verify_token(credentials.credentials)
    user_id = int(payload["sub"])

    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT u.id, u.name, u.email, u.role, u.campus_id, c.name, u.is_active
            FROM users u
            JOIN campuses c ON c.id = u.campus_id
            WHERE u.id = %s
            """,
            (user_id,),
        )
        user = cur.fetchone()
        if user is None or not user[6]:
            raise HTTPException(status_code=401, detail="User not found or inactive")

        return {
            "id": user[0],
            "name": user[1],
            "email": user[2],
            "role": user[3],
            "campus_id": user[4],
            "campus_name": user[5],
            "is_active": bool(user[6]),
        }
    finally:
        cur.close()
        conn.close()


# 4. Role Permission Check
def require_roles(*roles):
    def check_role(user=Depends(get_current_user)):
        if user["role"] not in roles:
            raise HTTPException(status_code=403, detail="You do not have permission")
        return user

    return check_role
