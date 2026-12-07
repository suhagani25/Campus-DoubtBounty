import json
from statistics import median
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException

from backend.auth import get_current_user, require_roles
from backend.database import get_conn
from backend.routers.leaderboard import query_leaderboard
from backend.schemas import (
    DigestGenerateRequest,
    NotificationsRead,
    ReportCreate,
    ReportResolve,
)
from backend.time_helpers import (
    get_ist_week_bounds_utc,
    get_ist_week_key,
    now_utc,
    parse_dt,
)

router = APIRouter(tags=["Moderation, Notifications & Digest"])


@router.post("/reports", status_code=201)
def create_report(payload: ReportCreate, user=Depends(get_current_user)):
    conn = get_conn()
    cur = conn.cursor()
    try:
        if payload.target_type == "doubt":
            cur.execute("SELECT id, status FROM doubts WHERE id = %s", (payload.target_id,))
            row = cur.fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="Doubt not found")
            if row[1] == "hidden":
                raise HTTPException(status_code=409, detail="Doubt is already hidden")
        else:
            cur.execute("SELECT id, is_hidden FROM answers WHERE id = %s", (payload.target_id,))
            row = cur.fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="Answer not found")
            if row[1]:
                raise HTTPException(status_code=409, detail="Answer is already hidden")

        cur.execute(
            """
            SELECT id FROM reports
            WHERE target_type = %s AND target_id = %s AND reporter_id = %s
            """,
            (payload.target_type, payload.target_id, user["id"]),
        )
        if cur.fetchone() is not None:
            raise HTTPException(status_code=409, detail="You have already reported this item")

        current_time = now_utc()
        cur.execute(
            """
            INSERT INTO reports (target_type, target_id, reporter_id, reason, status, created_at)
            VALUES (%s, %s, %s, %s, 'open', %s)
            RETURNING id
            """,
            (payload.target_type, payload.target_id, user["id"], payload.reason.strip(), current_time),
        )
        report_id = cur.fetchone()[0]

        cur.execute(
            """
            SELECT COUNT(DISTINCT reporter_id)
            FROM reports
            WHERE target_type = %s AND target_id = %s AND status = 'open'
            """,
            (payload.target_type, payload.target_id),
        )
        report_count = cur.fetchone()[0]

        auto_hidden = False
        if report_count >= 3:
            auto_hidden = True
            if payload.target_type == "doubt":
                cur.execute(
                    "UPDATE doubts SET status = 'hidden' WHERE id = %s",
                    (payload.target_id,),
                )
            else:
                cur.execute(
                    "UPDATE answers SET is_hidden = TRUE WHERE id = %s",
                    (payload.target_id,),
                )

        conn.commit()
        return {
            "id": report_id,
            "target_type": payload.target_type,
            "target_id": payload.target_id,
            "report_count": report_count,
            "auto_hidden": auto_hidden,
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


@router.get("/moderation/reports")
def list_open_reports(user=Depends(require_roles("campus_admin", "org_admin"))):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT
                r.id,
                r.target_type,
                r.target_id,
                r.reporter_id,
                r.reason,
                r.status,
                r.created_at,
                CASE
                    WHEN r.target_type = 'doubt' THEN du.campus_id
                    ELSE au.campus_id
                END AS author_campus_id,
                CASE
                    WHEN r.target_type = 'doubt' THEN du.name
                    ELSE au.name
                END AS author_name
            FROM reports r
            LEFT JOIN doubts d ON r.target_type = 'doubt' AND d.id = r.target_id
            LEFT JOIN users du ON du.id = d.asker_id
            LEFT JOIN answers a ON r.target_type = 'answer' AND a.id = r.target_id
            LEFT JOIN users au ON au.id = a.author_id
            WHERE r.status = 'open'
            ORDER BY r.created_at DESC, r.id DESC
            """
        )
        rows = cur.fetchall()
        results = []
        for r in rows:
            author_campus_id = r[7]
            if user["role"] == "campus_admin" and author_campus_id != user["campus_id"]:
                continue
            results.append(
                {
                    "id": r[0],
                    "target_type": r[1],
                    "target_id": r[2],
                    "reporter_id": r[3],
                    "reason": r[4],
                    "status": r[5],
                    "created_at": str(r[6]),
                    "author_campus_id": author_campus_id,
                    "author_name": r[8],
                }
            )
        return results
    finally:
        cur.close()
        conn.close()


@router.post("/moderation/reports/{report_id}/resolve")
def resolve_report(
    report_id: int,
    payload: ReportResolve,
    user=Depends(require_roles("campus_admin", "org_admin")),
):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT
                r.id,
                r.target_type,
                r.target_id,
                r.status,
                CASE
                    WHEN r.target_type = 'doubt' THEN du.campus_id
                    ELSE au.campus_id
                END AS author_campus_id
            FROM reports r
            LEFT JOIN doubts d ON r.target_type = 'doubt' AND d.id = r.target_id
            LEFT JOIN users du ON du.id = d.asker_id
            LEFT JOIN answers a ON r.target_type = 'answer' AND a.id = r.target_id
            LEFT JOIN users au ON au.id = a.author_id
            WHERE r.id = %s
            """,
            (report_id,),
        )
        rep = cur.fetchone()
        if rep is None:
            raise HTTPException(status_code=404, detail="Report not found")

        _, target_type, target_id, status, author_campus_id = rep
        if user["role"] == "campus_admin" and author_campus_id != user["campus_id"]:
            raise HTTPException(
                status_code=403,
                detail="Campus admin cannot resolve reports outside their campus scope",
            )

        if payload.resolution == "hide":
            if target_type == "doubt":
                cur.execute("UPDATE doubts SET status = 'hidden' WHERE id = %s", (target_id,))
            else:
                cur.execute("UPDATE answers SET is_hidden = TRUE WHERE id = %s", (target_id,))
            cur.execute(
                """
                UPDATE reports
                SET status = 'resolved', resolution = 'hide', resolved_by = %s
                WHERE target_type = %s AND target_id = %s AND status = 'open'
                """,
                (user["id"], target_type, target_id),
            )
        elif payload.resolution == "restore":
            if target_type == "doubt":
                cur.execute(
                    """
                    UPDATE doubts
                    SET status = CASE WHEN accepted_answer_id IS NOT NULL THEN 'solved' ELSE 'open' END
                    WHERE id = %s AND status = 'hidden'
                    """,
                    (target_id,),
                )
            else:
                cur.execute("UPDATE answers SET is_hidden = FALSE WHERE id = %s", (target_id,))
            cur.execute(
                """
                UPDATE reports
                SET status = 'resolved', resolution = 'restore', resolved_by = %s
                WHERE target_type = %s AND target_id = %s AND status = 'open'
                """,
                (user["id"], target_type, target_id),
            )
        else:  # dismiss
            cur.execute(
                """
                UPDATE reports
                SET status = 'resolved', resolution = 'dismiss', resolved_by = %s
                WHERE id = %s
                """,
                (user["id"], report_id),
            )

        conn.commit()
        return {
            "message": f"Report resolved with '{payload.resolution}'",
            "report_id": report_id,
            "resolution": payload.resolution,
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


@router.get("/moderation/flags")
def get_collusion_flags(
    week: Optional[str] = None,
    user=Depends(require_roles("campus_admin", "org_admin")),
):
    target_week = week or get_ist_week_key()
    week_start, week_end = get_ist_week_bounds_utc(target_week)

    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            WITH pair_counts AS (
                SELECT
                    d.asker_id AS asker_id,
                    a.author_id AS helper_id,
                    COUNT(*) AS accept_count
                FROM doubts d
                JOIN answers a ON a.id = d.accepted_answer_id
                WHERE d.status = 'solved'
                  AND d.solved_at >= %s AND d.solved_at < %s
                GROUP BY d.asker_id, a.author_id
            )
            SELECT
                p1.asker_id AS user_a_id,
                ua.name AS user_a_name,
                ua.campus_id AS user_a_campus_id,
                p1.helper_id AS user_b_id,
                ub.name AS user_b_name,
                ub.campus_id AS user_b_campus_id,
                p1.accept_count AS a_accepted_b,
                p2.accept_count AS b_accepted_a
            FROM pair_counts p1
            JOIN pair_counts p2
              ON p1.asker_id = p2.helper_id
             AND p1.helper_id = p2.asker_id
            JOIN users ua ON ua.id = p1.asker_id
            JOIN users ub ON ub.id = p1.helper_id
            WHERE p1.asker_id < p1.helper_id
              AND p1.accept_count >= 2
              AND p2.accept_count >= 2
            ORDER BY (p1.accept_count + p2.accept_count) DESC
            """,
            (week_start, week_end),
        )
        rows = cur.fetchall()
        flags = []
        for r in rows:
            if user["role"] == "campus_admin":
                if r[2] != user["campus_id"] and r[5] != user["campus_id"]:
                    continue
            flags.append(
                {
                    "week": target_week,
                    "user_a_id": r[0],
                    "user_a_name": r[1],
                    "user_a_campus_id": r[2],
                    "user_b_id": r[3],
                    "user_b_name": r[4],
                    "user_b_campus_id": r[5],
                    "a_accepted_b": int(r[6]),
                    "b_accepted_a": int(r[7]),
                }
            )
        return {"week": target_week, "flags": flags}
    finally:
        cur.close()
        conn.close()


@router.get("/notifications")
def get_notifications(user=Depends(get_current_user)):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT id, doubt_id, kind, is_read, created_at
            FROM notifications
            WHERE user_id = %s AND is_read = FALSE
            ORDER BY created_at DESC, id DESC
            """,
            (user["id"],),
        )
        return [
            {
                "id": r[0],
                "doubt_id": r[1],
                "kind": r[2],
                "is_read": bool(r[3]),
                "created_at": str(r[4]),
            }
            for r in cur.fetchall()
        ]
    finally:
        cur.close()
        conn.close()


@router.post("/notifications/read")
def mark_notifications_read(payload: NotificationsRead, user=Depends(get_current_user)):
    if not payload.notification_ids:
        return {"marked_read": 0}
    conn = get_conn()
    cur = conn.cursor()
    try:
        placeholders = ", ".join(["%s"] * len(payload.notification_ids))
        params = [user["id"]] + payload.notification_ids
        cur.execute(
            f"""
            UPDATE notifications
            SET is_read = TRUE
            WHERE user_id = %s AND id IN ({placeholders})
            """,
            tuple(params),
        )
        updated = cur.rowcount
        conn.commit()
        return {"marked_read": updated}
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


@router.post("/digest/generate")
def generate_digest(
    payload: DigestGenerateRequest,
    user=Depends(require_roles("org_admin")),
):
    target_week = payload.week or get_ist_week_key()
    week_start, week_end = get_ist_week_bounds_utc(target_week)

    conn = get_conn()
    cur = conn.cursor()
    try:
        if payload.campus_id is not None:
            cur.execute("SELECT id FROM campuses WHERE id = %s", (payload.campus_id,))
            if cur.fetchone() is None:
                raise HTTPException(status_code=404, detail="Campus not found")

        campus_filter = "AND d.campus_id = %s" if payload.campus_id is not None else ""
        base_params = [week_start, week_end] + (
            [payload.campus_id] if payload.campus_id is not None else []
        )

        cur.execute(
            f"""
            SELECT
                COUNT(*),
                COALESCE(SUM(CASE WHEN d.status = 'solved' THEN 1 ELSE 0 END), 0)
            FROM doubts d
            WHERE d.created_at >= %s AND d.created_at < %s
              {campus_filter}
            """,
            tuple(base_params),
        )
        totals = cur.fetchone()
        total_doubts = int(totals[0] or 0)
        solved_count = int(totals[1] or 0)

        cur.execute(
            f"""
            SELECT d.created_at, d.solved_at
            FROM doubts d
            WHERE d.status = 'solved'
              AND d.solved_at IS NOT NULL
              AND d.created_at >= %s AND d.created_at < %s
              {campus_filter}
            """,
            tuple(base_params),
        )
        durations = [
            round(max((parse_dt(r[1]) - parse_dt(r[0])).total_seconds() / 3600.0, 0.0), 2)
            for r in cur.fetchall()
        ]
        median_hours = round(median(durations), 2) if durations else None

        top_3_helpers = query_leaderboard(
            cur,
            week=target_week,
            campus_id=payload.campus_id,
            limit=3,
        )

        cur.execute(
            f"""
            SELECT s.id, s.slug, s.name, COUNT(*) AS doubt_count
            FROM doubts d
            JOIN subjects s ON s.id = d.subject_id
            WHERE d.created_at >= %s AND d.created_at < %s
              {campus_filter}
            GROUP BY s.id, s.slug, s.name
            ORDER BY doubt_count DESC, s.id ASC
            LIMIT 3
            """,
            tuple(base_params),
        )
        top_3_subjects = [
            {"subject_id": r[0], "slug": r[1], "name": r[2], "doubt_count": int(r[3])}
            for r in cur.fetchall()
        ]

        digest_payload = {
            "week": target_week,
            "campus_id": payload.campus_id,
            "total_doubts_posted": total_doubts,
            "solved_count": solved_count,
            "median_hours_to_accepted_answer": median_hours,
            "top_3_helpers": top_3_helpers,
            "top_3_subjects_by_doubt_volume": top_3_subjects,
        }

        # BR-16: Replace existing digest for the same week and campus (or org-wide NULL)
        if payload.campus_id is None:
            cur.execute(
                "DELETE FROM digests WHERE week_key = %s AND campus_id IS NULL",
                (target_week,),
            )
        else:
            cur.execute(
                "DELETE FROM digests WHERE week_key = %s AND campus_id = %s",
                (target_week, payload.campus_id),
            )

        current_time = now_utc()
        cur.execute(
            """
            INSERT INTO digests (week_key, campus_id, payload, generated_at)
            VALUES (%s, %s, %s, %s)
            RETURNING id, generated_at
            """,
            (target_week, payload.campus_id, json.dumps(digest_payload), current_time),
        )
        ins = cur.fetchone()
        conn.commit()
        return {
            "id": ins[0],
            "week_key": target_week,
            "campus_id": payload.campus_id,
            "generated_at": str(ins[1]),
            "payload": digest_payload,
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


@router.get("/digest")
def get_digest(
    week: Optional[str] = None,
    campus_id: Optional[int] = None,
    user=Depends(get_current_user),
):
    conn = get_conn()
    cur = conn.cursor()
    try:
        if week is not None:
            if campus_id is None:
                cur.execute(
                    """
                    SELECT id, week_key, campus_id, payload, generated_at
                    FROM digests
                    WHERE week_key = %s AND campus_id IS NULL
                    """,
                    (week,),
                )
            else:
                cur.execute(
                    """
                    SELECT id, week_key, campus_id, payload, generated_at
                    FROM digests
                    WHERE week_key = %s AND campus_id = %s
                    """,
                    (week, campus_id),
                )
        else:
            if campus_id is None:
                cur.execute(
                    """
                    SELECT id, week_key, campus_id, payload, generated_at
                    FROM digests
                    WHERE campus_id IS NULL
                    ORDER BY generated_at DESC, id DESC
                    LIMIT 1
                    """
                )
            else:
                cur.execute(
                    """
                    SELECT id, week_key, campus_id, payload, generated_at
                    FROM digests
                    WHERE campus_id = %s
                    ORDER BY generated_at DESC, id DESC
                    LIMIT 1
                    """,
                    (campus_id,),
                )

        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Digest not found")

        payload_data = json.loads(row[3]) if isinstance(row[3], str) else row[3]
        return {
            "id": row[0],
            "week_key": row[1],
            "campus_id": row[2],
            "payload": payload_data,
            "generated_at": str(row[4]),
        }
    finally:
        cur.close()
        conn.close()
