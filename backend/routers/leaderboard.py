from statistics import median
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from backend.auth import get_current_user
from backend.database import get_conn
from backend.time_helpers import get_ist_week_bounds_utc, get_ist_week_key, parse_dt
from backend.wallet import get_earned_points

router = APIRouter(tags=["Leaderboards, Profiles & Stats"])


def query_leaderboard(
    cur,
    week: str,
    campus_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    limit: int = 20,
    page: int = 1,
) -> list[dict]:
    week_start, week_end = get_ist_week_bounds_utc(week)

    user_filters = ["u.is_active = TRUE"]
    user_params = []
    if campus_id is not None:
        user_filters.append("u.campus_id = %s")
        user_params.append(campus_id)

    doubt_filters = ["d.status != 'hidden'"]
    doubt_params = []
    if subject_id is not None:
        doubt_filters.append("d.subject_id = %s")
        doubt_params.append(subject_id)

    user_where = " AND ".join(user_filters)
    doubt_where = " AND ".join(doubt_filters)
    offset = (page - 1) * limit

    sql = f"""
        WITH accepted_stats AS (
            SELECT
                a.author_id AS user_id,
                COUNT(*) AS accepted_count,
                COUNT(DISTINCT d.asker_id) AS distinct_askers,
                SUM(d.bounty_points + 2) AS accepted_score,
                MAX(d.solved_at) AS latest_accepted_at
            FROM answers a
            JOIN doubts d ON d.id = a.doubt_id
            WHERE a.is_accepted = TRUE
              AND a.is_hidden = FALSE
              AND d.status = 'solved'
              AND d.solved_at >= %s AND d.solved_at < %s
              AND {doubt_where}
            GROUP BY a.author_id
        ),
        verified_stats AS (
            SELECT
                a.author_id AS user_id,
                COUNT(*) AS verified_count,
                COUNT(*) * 3 AS verified_score
            FROM answers a
            JOIN doubts d ON d.id = a.doubt_id
            WHERE a.mentor_verified = TRUE
              AND a.is_hidden = FALSE
              AND a.updated_at >= %s AND a.updated_at < %s
              AND {doubt_where}
            GROUP BY a.author_id
        ),
        upvote_stats AS (
            SELECT
                a.author_id AS user_id,
                COUNT(*) AS upvote_count,
                COUNT(*) * 0.5 AS upvote_score
            FROM answer_upvotes v
            JOIN answers a ON a.id = v.answer_id
            JOIN doubts d ON d.id = a.doubt_id
            WHERE a.is_hidden = FALSE
              AND v.created_at >= %s AND v.created_at < %s
              AND {doubt_where}
            GROUP BY a.author_id
        )
        SELECT
            u.id,
            u.name,
            u.campus_id,
            c.name AS campus_name,
            COALESCE(acc.accepted_score, 0)
              + COALESCE(ver.verified_score, 0)
              + COALESCE(upv.upvote_score, 0) AS total_score,
            COALESCE(acc.accepted_count, 0) AS accepted_answers,
            COALESCE(ver.verified_count, 0) AS verified_answers,
            COALESCE(upv.upvote_count, 0) AS upvotes_received,
            COALESCE(acc.distinct_askers, 0) AS distinct_askers_helped,
            acc.latest_accepted_at
        FROM users u
        JOIN campuses c ON c.id = u.campus_id
        LEFT JOIN accepted_stats acc ON acc.user_id = u.id
        LEFT JOIN verified_stats ver ON ver.user_id = u.id
        LEFT JOIN upvote_stats upv ON upv.user_id = u.id
        WHERE {user_where}
          AND (
            COALESCE(acc.accepted_score, 0)
            + COALESCE(ver.verified_score, 0)
            + COALESCE(upv.upvote_score, 0)
          ) > 0
        ORDER BY
            total_score DESC,
            accepted_answers DESC,
            distinct_askers_helped DESC,
            CASE WHEN acc.latest_accepted_at IS NULL THEN 1 ELSE 0 END ASC,
            acc.latest_accepted_at ASC,
            u.id ASC
        LIMIT %s OFFSET %s
    """

    params = (
        [week_start, week_end]
        + doubt_params
        + [week_start, week_end]
        + doubt_params
        + [week_start, week_end]
        + doubt_params
        + user_params
        + [limit, offset]
    )
    cur.execute(sql, tuple(params))
    rows = cur.fetchall()
    return [
        {
            "rank": offset + idx,
            "user_id": r[0],
            "name": r[1],
            "campus_id": r[2],
            "campus_name": r[3],
            "score": float(r[4]),
            "accepted_answers": int(r[5]),
            "verified_answers": int(r[6]),
            "upvotes_received": int(r[7]),
            "distinct_askers_helped": int(r[8]),
            "latest_accepted_at": str(r[9]) if r[9] else None,
        }
        for idx, r in enumerate(rows, start=1)
    ]


@router.get("/leaderboard")
def get_leaderboard(
    week: Optional[str] = None,
    campus_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    limit: int = Query(20, ge=1, le=100),
    page: int = Query(1, ge=1),
    user=Depends(get_current_user),
):
    target_week = week or get_ist_week_key()
    conn = get_conn()
    cur = conn.cursor()
    try:
        entries = query_leaderboard(
            cur,
            week=target_week,
            campus_id=campus_id,
            subject_id=subject_id,
            limit=limit,
            page=page,
        )
        return {
            "week": target_week,
            "campus_id": campus_id,
            "subject_id": subject_id,
            "page": page,
            "limit": limit,
            "items": entries,
        }
    finally:
        cur.close()
        conn.close()


@router.get("/users/{user_id}/profile")
def get_user_profile(user_id: int, user=Depends(get_current_user)):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT u.id, u.name, u.role, u.campus_id, c.name, u.created_at
            FROM users u
            JOIN campuses c ON c.id = u.campus_id
            WHERE u.id = %s
            """,
            (user_id,),
        )
        u = cur.fetchone()
        if u is None:
            raise HTTPException(status_code=404, detail="User not found")

        total_earned = get_earned_points(cur, user_id)

        cur.execute(
            """
            SELECT
                COALESCE(SUM(CASE WHEN is_accepted = TRUE THEN 1 ELSE 0 END), 0),
                COALESCE(SUM(CASE WHEN mentor_verified = TRUE THEN 1 ELSE 0 END), 0)
            FROM answers
            WHERE author_id = %s AND is_hidden = FALSE
            """,
            (user_id,),
        )
        counts = cur.fetchone()
        accepted_count = int(counts[0] or 0)
        verified_count = int(counts[1] or 0)

        cur.execute(
            """
            SELECT s.id, s.slug, s.name, COUNT(*) AS help_count
            FROM answers a
            JOIN doubts d ON d.id = a.doubt_id
            JOIN subjects s ON s.id = d.subject_id
            WHERE a.author_id = %s
              AND a.is_hidden = FALSE
              AND (a.is_accepted = TRUE OR a.mentor_verified = TRUE)
            GROUP BY s.id, s.slug, s.name
            ORDER BY help_count DESC, s.id ASC
            LIMIT 5
            """,
            (user_id,),
        )
        top_subjects = [
            {"id": r[0], "slug": r[1], "name": r[2], "count": int(r[3])}
            for r in cur.fetchall()
        ]

        cur.execute(
            """
            SELECT d.id, d.title, s.slug, d.bounty_points, d.solved_at
            FROM answers a
            JOIN doubts d ON d.id = a.doubt_id
            JOIN subjects s ON s.id = d.subject_id
            WHERE a.author_id = %s
              AND a.is_accepted = TRUE
              AND d.status = 'solved'
            ORDER BY d.solved_at DESC
            LIMIT 5
            """,
            (user_id,),
        )
        recent_solved = [
            {
                "doubt_id": r[0],
                "title": r[1],
                "subject_slug": r[2],
                "bounty_points": r[3],
                "solved_at": str(r[4]) if r[4] else None,
            }
            for r in cur.fetchall()
        ]

        return {
            "id": u[0],
            "name": u[1],
            "role": u[2],
            "campus_id": u[3],
            "campus_name": u[4],
            "created_at": str(u[5]),
            "total_earned_points": total_earned,
            "accepted_answers_count": accepted_count,
            "verified_answers_count": verified_count,
            "top_subjects_helped": top_subjects,
            "recent_solved_doubts": recent_solved,
        }
    finally:
        cur.close()
        conn.close()


@router.get("/stats/subjects")
def get_subject_stats(user=Depends(get_current_user)):
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT
                s.id,
                s.slug,
                s.name,
                COALESCE(SUM(CASE WHEN d.status = 'open' THEN 1 ELSE 0 END), 0) AS open_count,
                COALESCE(SUM(CASE WHEN d.status = 'solved' THEN 1 ELSE 0 END), 0) AS solved_count,
                COALESCE(SUM(
                    CASE WHEN d.status = 'open' AND NOT EXISTS (
                        SELECT 1 FROM answers a WHERE a.doubt_id = d.id AND a.is_hidden = FALSE
                    ) THEN 1 ELSE 0 END
                ), 0) AS unanswered_backlog
            FROM subjects s
            LEFT JOIN doubts d ON d.subject_id = s.id
            WHERE s.is_active = TRUE
            GROUP BY s.id, s.slug, s.name
            ORDER BY s.id ASC
            """
        )
        subj_rows = cur.fetchall()

        cur.execute(
            """
            SELECT subject_id, created_at, solved_at
            FROM doubts
            WHERE status = 'solved' AND solved_at IS NOT NULL
            """
        )
        res_hours_by_subj: dict[int, list[float]] = {}
        for sid, created_at, solved_at in cur.fetchall():
            hours = (parse_dt(solved_at) - parse_dt(created_at)).total_seconds() / 3600.0
            res_hours_by_subj.setdefault(sid, []).append(round(max(hours, 0.0), 2))

        return [
            {
                "subject_id": r[0],
                "slug": r[1],
                "name": r[2],
                "open_count": int(r[3]),
                "solved_count": int(r[4]),
                "unanswered_backlog": int(r[5]),
                "median_resolution_hours": (
                    round(median(res_hours_by_subj[r[0]]), 2)
                    if r[0] in res_hours_by_subj
                    else None
                ),
            }
            for r in subj_rows
        ]
    finally:
        cur.close()
        conn.close()
