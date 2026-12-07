"""
Seed script for DoubtBounty.
Populates 4 campuses, 7 subjects, ~60 users, and ~200 doubts across 3 IST weeks
with answers, upvotes, bounties, abuse reports, and collusion pairs.

Usage:
    python seed.py
"""
import random
from datetime import timedelta
import bcrypt

from backend.database import get_conn
from backend.time_helpers import get_ist_week_key, now_utc

CAMPUSES = [
    ("Pune", "Maharashtra"),
    ("Bengaluru", "Karnataka"),
    ("Dantewada", "Chhattisgarh"),
    ("Dharamshala", "Himachal Pradesh"),
]

SUBJECTS = [
    ("python", "Python"),
    ("sql", "SQL"),
    ("dsa", "Data Structures & Algorithms"),
    ("math", "Mathematics"),
    ("economics", "Economics"),
    ("english", "English"),
    ("management", "Management"),
]

SAMPLE_TITLES = [
    "Why does RANK() differ from DENSE_RANK() on ties?",
    "How to trace recursive merge sort stack depth?",
    "Python list comprehension vs generator memory usage",
    "Understanding SQL LEFT JOIN vs WHERE filter behavior",
    "Time complexity of binary search on rotated array",
    "Elasticity of demand calculation edge case",
    "Structuring a clear technical summary paragraph",
    "Critical path method in project management",
]


def seed_database(rng_seed: int = 42) -> dict:
    rng = random.Random(rng_seed)
    conn = get_conn()
    cur = conn.cursor()

    try:
        cur.execute("SELECT COUNT(*) FROM users")
        if cur.fetchone()[0] > 0:
            return {"status": "skipped", "reason": "Database already contains users"}

        base_now = now_utc()
        pw_hash = bcrypt.hashpw(b"password123", bcrypt.gensalt()).decode("utf-8")

        # 1. Campuses (4)
        campus_ids = []
        for name, location in CAMPUSES:
            cur.execute(
                "INSERT INTO campuses (name, location, created_at) VALUES (%s, %s, %s) RETURNING id",
                (name, location, base_now - timedelta(days=30)),
            )
            campus_ids.append(cur.fetchone()[0])

        # 2. Subjects (7)
        subject_ids = []
        for slug, name in SUBJECTS:
            cur.execute(
                "INSERT INTO subjects (slug, name, is_active, created_at) VALUES (%s, %s, TRUE, %s) RETURNING id",
                (slug, name, base_now - timedelta(days=30)),
            )
            subject_ids.append(cur.fetchone()[0])

        # 3. Users (~60: 1 org_admin, 4 campus_admin, 55 members)
        user_ids = []
        cur.execute(
            """
            INSERT INTO users (name, email, password_hash, role, campus_id, created_at)
            VALUES (%s, %s, %s, 'org_admin', %s, %s) RETURNING id
            """,
            ("Org Admin", "orgadmin@navgurukul.org", pw_hash, campus_ids[0], base_now - timedelta(days=25)),
        )
        org_admin_id = cur.fetchone()[0]
        user_ids.append(org_admin_id)

        campus_admins = []
        for idx, cid in enumerate(campus_ids):
            cur.execute(
                """
                INSERT INTO users (name, email, password_hash, role, campus_id, created_at)
                VALUES (%s, %s, %s, 'campus_admin', %s, %s) RETURNING id
                """,
                (f"Mentor {CAMPUSES[idx][0]}", f"admin{idx+1}@navgurukul.org", pw_hash, cid, base_now - timedelta(days=25)),
            )
            aid = cur.fetchone()[0]
            campus_admins.append((aid, cid))
            user_ids.append(aid)

        member_ids = []
        member_campus = {}
        for i in range(1, 56):
            cid = campus_ids[(i - 1) % len(campus_ids)]
            cur.execute(
                """
                INSERT INTO users (name, email, password_hash, role, campus_id, created_at)
                VALUES (%s, %s, %s, 'member', %s, %s) RETURNING id
                """,
                (f"Learner {i}", f"learner{i}@navgurukul.org", pw_hash, cid, base_now - timedelta(days=25)),
            )
            uid = cur.fetchone()[0]
            member_ids.append(uid)
            member_campus[uid] = cid
            user_ids.append(uid)

        # 4. Doubts (~200 across 3 weeks), answers, upvotes, ledger, reports
        doubt_ids = []
        answer_ids = []
        week_offsets = [18, 17, 15, 14, 11, 10, 8, 7, 5, 4, 2, 1, 0]

        for i in range(200):
            asker_id = member_ids[i % len(member_ids)]
            cid = member_campus[asker_id]
            sid = subject_ids[i % len(subject_ids)]
            days_ago = week_offsets[i % len(week_offsets)]
            created_at = base_now - timedelta(days=days_ago, hours=rng.randint(1, 12))
            wkey = get_ist_week_key(created_at)
            bounty = rng.randint(1, 6)
            title = f"{SAMPLE_TITLES[i % len(SAMPLE_TITLES)]} #{i+1}"
            desc = (
                "I am working through this concept and noticed unexpected output on edge cases. "
                "Could someone walk through the exact step-by-step reasoning?"
            )
            tried = (
                "I traced the input by hand on a 5-row example and tested two variations in my local editor, "
                "but I still get the wrong boundary result."
            )

            cur.execute(
                """
                INSERT INTO doubts (
                    asker_id, campus_id, subject_id, title, description,
                    what_i_tried, bounty_points, week_key, status, created_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'open', %s)
                RETURNING id
                """,
                (asker_id, cid, sid, title, desc, tried, bounty, wkey, created_at),
            )
            did = cur.fetchone()[0]
            doubt_ids.append(did)

            cur.execute(
                """
                INSERT INTO bounty_ledger (user_id, doubt_id, week_key, delta, entry_type, created_at)
                VALUES (%s, %s, %s, %s, 'doubt_lock', %s)
                """,
                (asker_id, did, wkey, -bounty, created_at),
            )

            # Add 1-2 answers for most doubts
            if i % 5 != 0:
                helper_id = member_ids[(i + 7) % len(member_ids)]
                ans_time = created_at + timedelta(hours=rng.randint(1, 8))
                is_solved = (i % 3 != 0)
                is_verified = (i % 4 == 0)
                verifier = campus_admins[0][0] if is_verified else None

                cur.execute(
                    """
                    INSERT INTO answers (
                        doubt_id, author_id, body, is_accepted, mentor_verified,
                        verified_by, created_at, updated_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (
                        did,
                        helper_id,
                        "Here is a step-by-step explanation: first check the base condition, "
                        "then trace each iteration with a small sample input to verify.",
                        is_solved,
                        is_verified,
                        verifier,
                        ans_time,
                        ans_time,
                    ),
                )
                aid = cur.fetchone()[0]
                answer_ids.append(aid)

                if is_solved:
                    cur.execute(
                        "UPDATE doubts SET status = 'solved', accepted_answer_id = %s, solved_at = %s WHERE id = %s",
                        (aid, ans_time + timedelta(minutes=30), did),
                    )
                    cur.execute(
                        """
                        INSERT INTO bounty_ledger (user_id, doubt_id, week_key, delta, entry_type, created_at)
                        VALUES (%s, %s, %s, %s, 'bounty_earned', %s)
                        """,
                        (helper_id, did, get_ist_week_key(ans_time), bounty, ans_time + timedelta(minutes=30)),
                    )

                # Add upvotes
                for u_off in range(rng.randint(0, 3)):
                    voter_id = member_ids[(i + 15 + u_off) % len(member_ids)]
                    if voter_id != helper_id:
                        cur.execute(
                            """
                            INSERT INTO answer_upvotes (answer_id, user_id, created_at)
                            VALUES (%s, %s, %s)
                            ON CONFLICT DO NOTHING
                            """,
                            (aid, voter_id, ans_time + timedelta(minutes=15)),
                        )

        # 5. Add a reciprocal collusion pair in the current week (member 0 <-> member 1)
        m_a, m_b = member_ids[0], member_ids[1]
        cur_week = get_ist_week_key(base_now)
        for k in range(2):
            for asker, helper in [(m_a, m_b), (m_b, m_a)]:
                t_c = base_now - timedelta(hours=4 + k)
                cur.execute(
                    """
                    INSERT INTO doubts (
                        asker_id, campus_id, subject_id, title, description,
                        what_i_tried, bounty_points, week_key, status, created_at, solved_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, 2, %s, 'solved', %s, %s)
                    RETURNING id
                    """,
                    (
                        asker,
                        member_campus[asker],
                        subject_ids[0],
                        f"Collusion demo doubt {asker}->{helper} #{k+1}",
                        "Detailed description for testing reciprocal acceptance flags in moderation.",
                        "Tried multiple approaches and documented the exact error trace here.",
                        cur_week,
                        t_c,
                        t_c + timedelta(minutes=20),
                    ),
                )
                cdid = cur.fetchone()[0]
                cur.execute(
                    """
                    INSERT INTO answers (doubt_id, author_id, body, is_accepted, created_at, updated_at)
                    VALUES (%s, %s, %s, TRUE, %s, %s)
                    RETURNING id
                    """,
                    (
                        cdid,
                        helper,
                        "Step by step explanation that satisfies the minimum answer length requirement.",
                        t_c + timedelta(minutes=10),
                        t_c + timedelta(minutes=10),
                    ),
                )
                caid = cur.fetchone()[0]
                cur.execute("UPDATE doubts SET accepted_answer_id = %s WHERE id = %s", (caid, cdid))

        # 6. Add sample abuse reports (3 reports on 1 doubt -> hidden, 1 open report on another)
        target_hidden_doubt = doubt_ids[-1]
        for rep_idx in range(3):
            cur.execute(
                """
                INSERT INTO reports (target_type, target_id, reporter_id, reason, status, created_at)
                VALUES ('doubt', %s, %s, 'Low quality / spam', 'open', %s)
                ON CONFLICT DO NOTHING
                """,
                (target_hidden_doubt, member_ids[10 + rep_idx], base_now - timedelta(hours=1)),
            )
        cur.execute("UPDATE doubts SET status = 'hidden' WHERE id = %s", (target_hidden_doubt,))

        cur.execute(
            """
            INSERT INTO reports (target_type, target_id, reporter_id, reason, status, created_at)
            VALUES ('doubt', %s, %s, 'Unclear question needs review', 'open', %s)
            ON CONFLICT DO NOTHING
            """,
            (doubt_ids[-2], member_ids[14], base_now - timedelta(minutes=30)),
        )

        conn.commit()
        return {
            "status": "seeded",
            "campuses": len(campus_ids),
            "subjects": len(subject_ids),
            "users": len(user_ids),
            "doubts": len(doubt_ids) + 4,
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    result = seed_database()
    print("Seed result:", result)
