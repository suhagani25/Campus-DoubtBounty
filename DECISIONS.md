# Design Decisions (`DECISIONS.md`)

This document records the design choices made for the open questions in Section 6 of the DoubtBounty Capstone Specification.

---

## 1. Storing & Computing the Weekly 20-Point Bounty Budget
- **Choice:** Derived from the append-only `bounty_ledger` table (`20 + SUM(delta)` for `entry_type IN ('weekly_grant', 'doubt_lock', 'withdraw_refund', 'expiry_refund')` for a given `(user_id, week_key)`). Concurrent requests are serialized by acquiring a row-level lock (`SELECT id FROM users WHERE id = %s FOR UPDATE`) at the start of `POST /doubts`.
- **Alternatives considered:** Storing a mutable `remaining_points` column on a `wallets` table.
- **Why:** An append-only ledger provides a full audit trail of every lock, withdrawal refund, expiry refund, expiry forfeit, and earned bounty, and avoids stale cached balances across IST week boundaries.

## 2. Locked Bounty Points When an Open Doubt Is Permanently Hidden
- **Choice:** When a moderator resolves reports with `hide` on an open doubt, the locked bounty points remain locked (not refunded to the asker's weekly budget).
- **Alternatives considered:** Refunding the bounty to the asker upon hiding.
- **Why:** Refunding on moderation hide would allow an asker to game the system (e.g., having friends report their doubt to bypass the 15-minute withdrawal window or answer-count lock).

## 3. Editing Doubt Title or `what_i_tried` After Answers Exist
- **Choice:** Doubts are immutable after creation (no `PATCH /doubts/{id}` endpoint is exposed).
- **Alternatives considered:** Allowing edits until the first answer is posted.
- **Why:** Disallowing post-creation edits completely prevents bait-and-switch questions where an asker changes the question after helpers have already spent effort answering.

## 4. PostgreSQL `NULL` Uniqueness on `(week_key, campus_id)` for Digests
- **Choice:** Created two partial unique indexes in `schema.sql`:
  - `uq_digests_week_campus` on `(week_key, campus_id) WHERE campus_id IS NOT NULL`
  - `uq_digests_week_org` on `(week_key) WHERE campus_id IS NULL`
  In `POST /digest/generate`, we delete any existing matching row and insert the new digest inside a single transaction.
- **Alternatives considered:** Using a sentinel `campus_id = 0` or `COALESCE(campus_id, -1)`.
- **Why:** Partial unique indexes preserve true foreign-key integrity (`campus_id REFERENCES campuses(id)`) while enforcing uniqueness for org-wide digests where `campus_id IS NULL`.

## 5. Answer Ranking on `GET /doubts/{id}`
- **Choice:** Answers are ranked by `is_accepted DESC, mentor_verified DESC, upvotes DESC, created_at ASC`.
- **Alternatives considered:** Pure upvote sorting.
- **Why:** Learners opening a solved reference doubt immediately see the accepted and mentor-verified explanations at the top, followed by the highest-upvoted community explanations.

## 6. Pagination on `GET /doubts` and `GET /leaderboard`
- **Choice:** Offset-based pagination (`page` starting at `1`, `page_size` / `limit` with default `20`, max `100`).
- **Alternatives considered:** Cursor-based pagination.
- **Why:** Offset pagination is simple, supports arbitrary sort orders (`newest`, `highest_bounty`, `most_answers`), and works cleanly with total counts for the CLI front door.

## 7. Front Door Choice
- **Choice:** A Python CLI (`cli.py`) using `httpx` that communicates exclusively with the FastAPI HTTP endpoints.
- **Alternatives considered:** A single-file HTML page or a Discord bot.
- **Why:** A terminal CLI requires no external bot tokens or browser CORS setup, runs immediately in any Python environment, and prints clean tabular doubt boards, answer threads, and leaderboards for live demos.
