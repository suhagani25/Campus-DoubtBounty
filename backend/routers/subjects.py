from fastapi import APIRouter, Depends, HTTPException

from backend.auth import get_current_user, require_roles
from backend.database import get_conn
from backend.schemas import SubjectCreate, SubjectStatusUpdate
from backend.time_helpers import now_utc

router = APIRouter(prefix="/subjects", tags=["Subjects"])


@router.get("")
@router.get("/")
def get_subjects(user=Depends(get_current_user)):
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
            {"id": s[0], "name": s[1], "slug": s[2], "is_active": bool(s[3])}
            for s in subjects
        ]
    finally:
        cur.close()
        conn.close()


@router.post("", status_code=201)
@router.post("/", status_code=201)
def create_subject(
    subject: SubjectCreate,
    user=Depends(require_roles("org_admin")),
):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT id FROM subjects WHERE LOWER(slug) = LOWER(%s) OR LOWER(name) = LOWER(%s)",
            (subject.slug, subject.name.strip()),
        )
        if cur.fetchone() is not None:
            raise HTTPException(status_code=409, detail="Subject already exists")

        cur.execute(
            """
            INSERT INTO subjects (name, slug, is_active, created_at)
            VALUES (%s, %s, TRUE, %s)
            RETURNING id, name, slug, is_active
            """,
            (subject.name.strip(), subject.slug, now_utc()),
        )
        new_subject = cur.fetchone()
        conn.commit()
        return {
            "message": "Subject created successfully",
            "subject": {
                "id": new_subject[0],
                "name": new_subject[1],
                "slug": new_subject[2],
                "is_active": bool(new_subject[3]),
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


def _toggle_subject_status(subject_id: int, is_active: bool) -> dict:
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
            (is_active, subject_id),
        )
        subject = cur.fetchone()
        if subject is None:
            raise HTTPException(status_code=404, detail="Subject not found")
        conn.commit()
        return {
            "message": "Subject status updated successfully",
            "subject": {
                "id": subject[0],
                "name": subject[1],
                "slug": subject[2],
                "is_active": bool(subject[3]),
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


@router.patch("/{subject_id}")
def update_subject(
    subject_id: int,
    payload: SubjectStatusUpdate,
    user=Depends(require_roles("org_admin")),
):
    return _toggle_subject_status(subject_id, payload.is_active)


@router.patch("/{subject_id}/status")
def update_subject_status(
    subject_id: int,
    is_active: bool,
    user=Depends(require_roles("org_admin")),
):
    return _toggle_subject_status(subject_id, is_active)
