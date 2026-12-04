
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from database import get_conn
from auth import require_roles


router = APIRouter(prefix="/subjects", tags=["Subjects"])


class SubjectCreate(BaseModel):
    name: str
    slug: str


# Get all active subjects
@router.get("/")
def get_subjects():

    conn = get_conn()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT id, name, slug, is_active
            FROM subjects
            WHERE is_active = TRUE
            ORDER BY id
            """
        )

        subjects = cur.fetchall()

        return [
            {
                "id": subject[0],
                "name": subject[1],
                "slug": subject[2],
                "is_active": subject[3]
            }
            for subject in subjects
        ]

    finally:
        cur.close()
        conn.close()


# Create a new subject (org_admin only)
@router.post("/")
def create_subject(
    subject: SubjectCreate,
    user=Depends(require_roles("org_admin"))
):

    conn = get_conn()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            INSERT INTO subjects (name, slug)
            VALUES (%s, %s)
            RETURNING id, name, slug, is_active
            """,
            (subject.name, subject.slug)
        )

        new_subject = cur.fetchone()
        conn.commit()

        return {
            "message": "Subject created successfully",
            "subject": {
                "id": new_subject[0],
                "name": new_subject[1],
                "slug": new_subject[2],
                "is_active": new_subject[3]
            }
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()


# Activate or deactivate a subject (org_admin only)
@router.patch("/{subject_id}/status")
def update_subject_status(
    subject_id: int,
    is_active: bool,
    user=Depends(require_roles("org_admin"))
):

    conn = get_conn()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            UPDATE subjects
            SET is_active = %s
            WHERE id = %s
            RETURNING id, name, slug, is_active
            """,
            (is_active, subject_id)
        )

        subject = cur.fetchone()

        if subject is None:
            raise HTTPException(
                status_code=404,
                detail="Subject not found"
            )

        conn.commit()

        return {
            "message": "Subject status updated successfully",
            "subject": {
                "id": subject[0],
                "name": subject[1],
                "slug": subject[2],
                "is_active": subject[3]
            }
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()
        conn.close()
