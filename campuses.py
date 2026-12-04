
from fastapi import APIRouter, HTTPException, Depends

from database import get_conn
from auth import get_current_user, require_roles


router = APIRouter(prefix="/campuses", tags=["Campuses"])


# Get all campuses
@router.get("/")
def get_campuses():

    conn = get_conn()
    cur = conn.cursor()

    try:
        cur.execute(
            "SELECT id, name, location FROM campuses ORDER BY id"
        )

        campuses = cur.fetchall()

        return [
            {
                "id": campus[0],
                "name": campus[1],
                "location": campus[2]
            }
            for campus in campuses
        ]

    finally:
        cur.close()
        conn.close()


# Add a new campus (org_admin only)
@router.post("/")
def create_campus(
    name: str,
    location: str,
    user=Depends(require_roles("org_admin"))
):

    conn = get_conn()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            INSERT INTO campuses (name, location)
            VALUES (%s, %s)
            RETURNING id, name, location
            """,
            (name, location)
        )

        campus = cur.fetchone()
        conn.commit()

        return {
            "message": "Campus created successfully",
            "campus": {
                "id": campus[0],
                "name": campus[1],
                "location": campus[2]
            }
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()
