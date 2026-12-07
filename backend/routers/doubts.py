from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from backend.auth import get_current_user
from backend.database import get_conn
from backend.schemas import DoubtCreate
from backend.time_helpers import (
    can_withdraw,
    get_ist_day_bounds_utc,
    get_ist_week_key,
    now_utc,
)
from backend.wallet import get_remaining_weekly_bounty, record_ledger_entry

router = APIRouter(prefix="/doubts", tags=["Doubts"])


@router.post("", status_code=201)
@router.post("/", status_code=201)
def create_doubt(payload: DoubtCreate, user=Depends(get_current_user)):
    conn = get_conn()
    cur = conn.cursor()
    try:
        # Lock user row to prevent concurrent weekly-budget race conditions
        cur.execute("SELECT id FROM users WHERE id = %s FOR UPDATE", (user["id"],))

        # BR-3: subject_id must refer to an active subject
        cur.execute(
            "SELECT id, is_active FROM subjects WHERE id = %s",
            (payload.subject_id,),
        )
        subj = cur.fetchone()
        if subj is None or not subj[1]:
            raise HTTPException(
                status_code=422,
                detail="subject_id must refer to an active subject",
            )

        current_time = now_utc()
        week_key = get_ist_week_key(current_time)
        day_start, day_end = get_ist_day_bounds_utc(current_time)

        # BR-2: Daily doubt limit (max 4 doubts per IST day)
        cur.execute(
            """
            SELECT COUNT(*)
            FROM doubts
            WHERE asker_id = %s
              AND created_at >= %s
              AND created_at < %s
            """,
            (user["id"], day_start, day_end),
        )
        daily_count = cur.fetchone()[0]
        if daily_count >= 4:
            raise HTTPException(
                status_code=429,
                detail="Daily limit of 4 doubts per IST day reached",
            )

        # BR-1: Weekly bounty budget (20 points per IST week)
        remaining = get_remaining_weekly_bounty(cur, user["id"], week_key)
        if remaining < payload.bounty_points:
            raise HTTPException(
                status_code=409,
                detail=f"Insufficient weekly bounty budget. Remaining: {remaining}",
            )

        cur.execute(
            """
            INSERT INTO doubts (
                asker_id, campus_id, subject_id, title, description,
                what_i_tried, bounty_points, week_key, status, created_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'open', %s)
            RETURNING id, asker_id, campus_id, subject_id, title, description,
                      what_i_tried, bounty_points, week_key, status, created_at
            """,
            (
                user["id"],
                user["campus_id"],
                payload.subject_id,
                payload.title.strip(),
                payload.description.strip(),
                payload.what_i_tried.strip(),
                payload.bounty_points,
                week_key,
                current_time,
            ),
        )
        row = cur.fetchone()

        record_ledger_entry(
            cur,
            user_id=user["id"],
            doubt_id=row[0],
            week_key=week_key,
            delta=-payload.bounty_points,
            entry_type="doubt_lock",
            created_at=current_time,
        )

        conn.commit()
        new_remaining = remaining - payload.bounty_points
        return {
            "id": row[0],
            "asker_id": row[1],
            "campus_id": row[2],
            "subject_id": row[3],
            "title": row[4],
            "description": row[5],
            "what_i_tried": row[6],
            "bounty_points": row[7],
            "week_key": row[8],
            "status": row[9],
            "created_at": str(row[10]),
            "remaining_weekly_bounty": new_remaining,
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


@router.get("")
@router.get("/")
def list_doubts(
    subject_id: Optional[int] = None,
    campus_id: Optional[int] = None,
    status: Optional[str] = None,
    unanswered_only: bool = False,
    q: Optional[str] = None,
    sort: str = Query("newest", pattern="^(newest|highest_bounty|most_answers)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user=Depends(get_current_user),
):
    conn = get_conn()
    cur = conn.cursor()
    try:
        where_clauses = []
        params = []

        if user["role"] == "member":
            where_clauses.append("d.status != 'hidden'")

        if subject_id is not None:
            where_clauses.append("d.subject_id = %s")
            params.append(subject_id)

        if campus_id is not None:
            where_clauses.append("d.campus_id = %s")
            params.append(campus_id)

        if status is not None:
            where_clauses.append("d.status = %s")
            params.append(status)

        if q:
            pattern = f"%{q.strip()}%"
            where_clauses.append(
                "(d.title ILIKE %s OR d.description ILIKE %s OR d.what_i_tried ILIKE %s)"
            )
            params.extend([pattern, pattern, pattern])

        if unanswered_only:
            where_clauses.append(
                "NOT EXISTS (SELECT 1 FROM answers a2 WHERE a2.doubt_id = d.id AND a2.is_hidden = FALSE)"
            )

        where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

        order_map = {
            "newest": "d.created_at DESC, d.id DESC",
            "highest_bounty": "d.bounty_points DESC, d.created_at DESC",
            "most_answers": "answer_count DESC, d.created_at DESC",
        }
        order_sql = order_map[sort]

        cur.execute(
            f"SELECT COUNT(*) FROM doubts d {where_sql}",
            tuple(params),
        )
        total = cur.fetchone()[0]

        offset = (page - 1) * page_size
        query_params = list(params) + [page_size, offset]

        cur.execute(
            f"""
            SELECT d.id, d.asker_id, u.name, d.campus_id, c.name,
                   d.subject_id, s.slug, s.name, d.title, d.bounty_points,
                   d.week_key, d.status, d.accepted_answer_id, d.created_at,
                   d.solved_at,
                   (SELECT COUNT(*) FROM answers a WHERE a.doubt_id = d.id AND a.is_hidden = FALSE) AS answer_count
            FROM doubts d
            JOIN users u ON u.id = d.asker_id
            JOIN campuses c ON c.id = d.campus_id
            JOIN subjects s ON s.id = d.subject_id
            {where_sql}
            ORDER BY {order_sql}
            LIMIT %s OFFSET %s
            """,
            tuple(query_params),
        )
        rows = cur.fetchall()

        items = [
            {
                "id": r[0],
                "asker_id": r[1],
                "asker_name": r[2],
                "campus_id": r[3],
                "campus_name": r[4],
                "subject_id": r[5],
                "subject_slug": r[6],
                "subject_name": r[7],
                "title": r[8],
                "bounty_points": r[9],
                "week_key": r[10],
                "status": r[11],
                "accepted_answer_id": r[12],
                "created_at": str(r[13]),
                "solved_at": str(r[14]) if r[14] else None,
                "answer_count": r[15],
            }
            for r in rows
        ]
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    finally:
        cur.close()
        conn.close()


@router.get("/{doubt_id}")
def get_doubt_detail(doubt_id: int, user=Depends(get_current_user)):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT d.id, d.asker_id, u.name, d.campus_id, c.name,
                   d.subject_id, s.slug, s.name, d.title, d.description,
                   d.what_i_tried, d.bounty_points, d.week_key, d.status,
                   d.accepted_answer_id, d.created_at, d.solved_at
            FROM doubts d
            JOIN users u ON u.id = d.asker_id
            JOIN campuses c ON c.id = d.campus_id
            JOIN subjects s ON s.id = d.subject_id
            WHERE d.id = %s
            """,
            (doubt_id,),
        )
        d = cur.fetchone()
        if d is None:
            raise HTTPException(status_code=404, detail="Doubt not found")

        if d[13] == "hidden" and user["role"] == "member":
            raise HTTPException(status_code=404, detail="Doubt not found")

        hidden_filter = "AND a.is_hidden = FALSE" if user["role"] == "member" else ""
        cur.execute(
            f"""
            SELECT a.id, a.doubt_id, a.author_id, u.name, a.body,
                   a.is_accepted, a.mentor_verified, a.verified_by,
                   a.is_hidden, a.created_at, a.updated_at,
                   (SELECT COUNT(*) FROM answer_upvotes v WHERE v.answer_id = a.id) AS upvote_count
            FROM answers a
            JOIN users u ON u.id = a.author_id
            WHERE a.doubt_id = %s {hidden_filter}
            ORDER BY a.is_accepted DESC, a.mentor_verified DESC, upvote_count DESC, a.created_at ASC
            """,
            (doubt_id,),
        )
        ans_rows = cur.fetchall()

        answers = [
            {
                "id": a[0],
                "doubt_id": a[1],
                "author_id": a[2],
                "author_name": a[3],
                "body": a[4],
                "is_accepted": bool(a[5]),
                "mentor_verified": bool(a[6]),
                "verified_by": a[7],
                "is_hidden": bool(a[8]),
                "created_at": str(a[9]),
                "updated_at": str(a[10]),
                "upvotes": a[11],
            }
            for a in ans_rows
        ]

        return {
            "id": d[0],
            "asker_id": d[1],
            "asker_name": d[2],
            "campus_id": d[3],
            "campus_name": d[4],
            "subject_id": d[5],
            "subject_slug": d[6],
            "subject_name": d[7],
            "title": d[8],
            "description": d[9],
            "what_i_tried": d[10],
            "bounty_points": d[11],
            "week_key": d[12],
            "status": d[13],
            "accepted_answer_id": d[14],
            "created_at": str(d[15]),
            "solved_at": str(d[16]) if d[16] else None,
            "answers": answers,
        }
    finally:
        cur.close()
        conn.close()


@router.delete("/{doubt_id}")
def withdraw_doubt(doubt_id: int, user=Depends(get_current_user)):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT id, asker_id, bounty_points, week_key, status, created_at
            FROM doubts
            WHERE id = %s
            FOR UPDATE
            """,
            (doubt_id,),
        )
        doubt = cur.fetchone()
        if doubt is None:
            raise HTTPException(status_code=404, detail="Doubt not found")

        _, asker_id, bounty_points, _, status, created_at = doubt

        if asker_id != user["id"]:
            raise HTTPException(status_code=403, detail="Only the asker can withdraw this doubt")

        if status != "open":
            raise HTTPException(status_code=409, detail="Only open doubts can be withdrawn")

        current_time = now_utc()
        if not can_withdraw(created_at, current_time):
            raise HTTPException(status_code=409, detail="Withdrawal window (15 minutes) has passed")

        cur.execute(
            "SELECT COUNT(*) FROM answers WHERE doubt_id = %s AND is_hidden = FALSE",
            (doubt_id,),
        )
        if cur.fetchone()[0] > 0:
            raise HTTPException(status_code=409, detail="Cannot withdraw a doubt that has visible answers")

        cur.execute(
            "UPDATE doubts SET status = 'withdrawn' WHERE id = %s",
            (doubt_id,),
        )

        refund_week = get_ist_week_key(current_time)
        record_ledger_entry(
            cur,
            user_id=user["id"],
            doubt_id=doubt_id,
            week_key=refund_week,
            delta=bounty_points,
            entry_type="withdraw_refund",
            created_at=current_time,
        )

        remaining = get_remaining_weekly_bounty(cur, user["id"], refund_week)
        conn.commit()
        return {
            "message": "Doubt withdrawn and bounty refunded",
            "doubt_id": doubt_id,
            "status": "withdrawn",
            "refunded_points": bounty_points,
            "remaining_weekly_bounty": remaining,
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
