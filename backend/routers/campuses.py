from fastapi import APIRouter, Depends, HTTPException

from backend.auth import require_roles
from backend.database import get_conn
from backend.schemas import CampusCreate
from backend.time_helpers import now_utc

router = APIRouter(prefix="/campuses", tags=["Campuses"])


@router.get("")
@router.get("/")
def get_campuses():
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("SELECT id, name, location FROM campuses ORDER BY id")
        campuses = cur.fetchall()
        return [
            {"id": c[0], "name": c[1], "location": c[2]}
            for c in campuses
        ]
    finally:
        cur.close()
        conn.close()


@router.post("", status_code=201)
@router.post("/", status_code=201)
def create_campus(
    payload: CampusCreate,
    user=Depends(require_roles("org_admin")),
):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT id FROM campuses WHERE LOWER(name) = LOWER(%s)",
            (payload.name.strip(),),
        )
        if cur.fetchone() is not None:
            raise HTTPException(status_code=409, detail="Campus name already exists")

        cur.execute(
            """
            INSERT INTO campuses (name, location, created_at)
            VALUES (%s, %s, %s)
            RETURNING id, name, location
            """,
            (payload.name.strip(), payload.location, now_utc()),
        )
        campus = cur.fetchone()
        conn.commit()
        return {
            "message": "Campus created successfully",
            "campus": {"id": campus[0], "name": campus[1], "location": campus[2]},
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
