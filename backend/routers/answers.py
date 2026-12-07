from fastapi import APIRouter, Depends, HTTPException

from backend.auth import get_current_user, require_roles
from backend.database import get_conn
from backend.schemas import AnswerCreate, AnswerUpdate
from backend.time_helpers import get_ist_week_key, now_utc
from backend.wallet import record_ledger_entry

router = APIRouter(tags=["Answers & Voting"])


@router.post("/doubts/{doubt_id}/answers", status_code=201)
def post_answer(doubt_id: int, payload: AnswerCreate, user=Depends(get_current_user)):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT id, asker_id, status FROM doubts WHERE id = %s",
            (doubt_id,),
        )
        doubt = cur.fetchone()
        if doubt is None:
            raise HTTPException(status_code=404, detail="Doubt not found")

        _, asker_id, status = doubt
        if asker_id == user["id"]:
            raise HTTPException(status_code=409, detail="You cannot answer your own doubt")

        if status != "open":
            raise HTTPException(status_code=409, detail="Doubt is not open")

        cur.execute(
            "SELECT COUNT(*) FROM answers WHERE doubt_id = %s AND author_id = %s",
            (doubt_id, user["id"]),
        )
        if cur.fetchone()[0] >= 2:
            raise HTTPException(
                status_code=409,
                detail="You cannot post more than 2 answers on the same doubt",
            )

        current_time = now_utc()
        cur.execute(
            """
            INSERT INTO answers (doubt_id, author_id, body, created_at, updated_at)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id, doubt_id, author_id, body, is_accepted, mentor_verified, created_at, updated_at
            """,
            (doubt_id, user["id"], payload.body.strip(), current_time, current_time),
        )
        ans = cur.fetchone()

        cur.execute(
            """
            INSERT INTO notifications (user_id, doubt_id, kind, is_read, created_at)
            VALUES (%s, %s, 'answer_posted', FALSE, %s)
            """,
            (asker_id, doubt_id, current_time),
        )

        conn.commit()
        return {
            "id": ans[0],
            "doubt_id": ans[1],
            "author_id": ans[2],
            "body": ans[3],
            "is_accepted": bool(ans[4]),
            "mentor_verified": bool(ans[5]),
            "created_at": str(ans[6]),
            "updated_at": str(ans[7]),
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


@router.patch("/answers/{answer_id}")
def edit_answer(answer_id: int, payload: AnswerUpdate, user=Depends(get_current_user)):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT a.id, a.author_id, a.is_accepted, a.mentor_verified, a.is_hidden, d.status
            FROM answers a
            JOIN doubts d ON d.id = a.doubt_id
            WHERE a.id = %s
            """,
            (answer_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Answer not found")

        _, author_id, is_accepted, mentor_verified, is_hidden, doubt_status = row
        if author_id != user["id"]:
            raise HTTPException(status_code=403, detail="Only the author can edit this answer")

        if doubt_status != "open" or is_accepted or mentor_verified or is_hidden:
            raise HTTPException(
                status_code=409,
                detail="Answer cannot be edited after acceptance, verification, or doubt closure",
            )

        current_time = now_utc()
        cur.execute(
            """
            UPDATE answers
            SET body = %s, updated_at = %s
            WHERE id = %s
            RETURNING id, doubt_id, author_id, body, is_accepted, mentor_verified, created_at, updated_at
            """,
            (payload.body.strip(), current_time, answer_id),
        )
        updated = cur.fetchone()
        conn.commit()
        return {
            "id": updated[0],
            "doubt_id": updated[1],
            "author_id": updated[2],
            "body": updated[3],
            "is_accepted": bool(updated[4]),
            "mentor_verified": bool(updated[5]),
            "created_at": str(updated[6]),
            "updated_at": str(updated[7]),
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


@router.post("/answers/{answer_id}/upvote")
def toggle_upvote(answer_id: int, user=Depends(get_current_user)):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT a.id, a.author_id, a.is_hidden, d.status
            FROM answers a
            JOIN doubts d ON d.id = a.doubt_id
            WHERE a.id = %s
            """,
            (answer_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Answer not found")

        _, author_id, is_hidden, doubt_status = row
        if author_id == user["id"]:
            raise HTTPException(status_code=409, detail="You cannot upvote your own answer")

        if doubt_status == "hidden" or is_hidden:
            raise HTTPException(status_code=409, detail="Cannot upvote answers on a hidden item")

        cur.execute(
            "SELECT 1 FROM answer_upvotes WHERE answer_id = %s AND user_id = %s",
            (answer_id, user["id"]),
        )
        existing = cur.fetchone()
        if existing:
            cur.execute(
                "DELETE FROM answer_upvotes WHERE answer_id = %s AND user_id = %s",
                (answer_id, user["id"]),
            )
            upvoted = False
        else:
            cur.execute(
                "INSERT INTO answer_upvotes (answer_id, user_id, created_at) VALUES (%s, %s, %s)",
                (answer_id, user["id"], now_utc()),
            )
            upvoted = True

        cur.execute(
            "SELECT COUNT(*) FROM answer_upvotes WHERE answer_id = %s",
            (answer_id,),
        )
        count = cur.fetchone()[0]
        conn.commit()
        return {
            "answer_id": answer_id,
            "upvoted": upvoted,
            "upvotes": count,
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


@router.post("/doubts/{doubt_id}/accept/{answer_id}")
def accept_answer(doubt_id: int, answer_id: int, user=Depends(get_current_user)):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT id, asker_id, bounty_points, status
            FROM doubts
            WHERE id = %s
            FOR UPDATE
            """,
            (doubt_id,),
        )
        doubt = cur.fetchone()
        if doubt is None:
            raise HTTPException(status_code=404, detail="Doubt not found")

        _, asker_id, bounty_points, status = doubt
        if asker_id != user["id"]:
            raise HTTPException(status_code=403, detail="Only the asker can accept an answer")

        if status != "open":
            raise HTTPException(status_code=409, detail="Doubt is not open")

        cur.execute(
            """
            SELECT id, author_id, is_accepted, is_hidden
            FROM answers
            WHERE id = %s AND doubt_id = %s
            """,
            (answer_id, doubt_id),
        )
        ans = cur.fetchone()
        if ans is None:
            raise HTTPException(status_code=404, detail="Answer not found for this doubt")

        _, author_id, is_accepted, is_hidden = ans
        if is_hidden:
            raise HTTPException(status_code=409, detail="Cannot accept a hidden answer")
        if is_accepted:
            raise HTTPException(status_code=409, detail="Answer is already accepted")

        current_time = now_utc()
        cur.execute(
            "UPDATE answers SET is_accepted = TRUE, updated_at = %s WHERE id = %s",
            (current_time, answer_id),
        )
        cur.execute(
            """
            UPDATE doubts
            SET status = 'solved', accepted_answer_id = %s, solved_at = %s
            WHERE id = %s
            """,
            (answer_id, current_time, doubt_id),
        )

        record_ledger_entry(
            cur,
            user_id=author_id,
            doubt_id=doubt_id,
            week_key=get_ist_week_key(current_time),
            delta=bounty_points,
            entry_type="bounty_earned",
            created_at=current_time,
        )

        cur.execute(
            """
            INSERT INTO notifications (user_id, doubt_id, kind, is_read, created_at)
            VALUES (%s, %s, 'answer_accepted', FALSE, %s)
            """,
            (author_id, doubt_id, current_time),
        )

        conn.commit()
        return {
            "message": "Answer accepted and bounty transferred",
            "doubt_id": doubt_id,
            "answer_id": answer_id,
            "status": "solved",
            "bounty_transferred": bounty_points,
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


@router.post("/answers/{answer_id}/verify")
def verify_answer(
    answer_id: int,
    user=Depends(require_roles("campus_admin", "org_admin")),
):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT a.id, a.doubt_id, a.author_id, a.is_hidden, d.campus_id, d.status
            FROM answers a
            JOIN doubts d ON d.id = a.doubt_id
            WHERE a.id = %s
            """,
            (answer_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Answer not found")

        _, doubt_id, author_id, is_hidden, doubt_campus_id, doubt_status = row

        if user["role"] == "campus_admin" and user["campus_id"] != doubt_campus_id:
            raise HTTPException(
                status_code=403,
                detail="Campus admin cannot verify answers outside their campus",
            )

        if doubt_status == "hidden" or is_hidden:
            raise HTTPException(
                status_code=409,
                detail="Cannot verify an answer on a hidden doubt",
            )

        current_time = now_utc()
        cur.execute(
            """
            UPDATE answers
            SET mentor_verified = TRUE, verified_by = %s, updated_at = %s
            WHERE id = %s
            """,
            (user["id"], current_time, answer_id),
        )

        cur.execute(
            """
            INSERT INTO notifications (user_id, doubt_id, kind, is_read, created_at)
            VALUES (%s, %s, 'answer_verified', FALSE, %s)
            """,
            (author_id, doubt_id, current_time),
        )

        conn.commit()
        return {
            "message": "Answer mentor verified",
            "answer_id": answer_id,
            "doubt_id": doubt_id,
            "mentor_verified": True,
            "verified_by": user["id"],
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
