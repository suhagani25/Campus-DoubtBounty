# DoubtBounty

A collaborative subject doubt-solving and consensus explanation board for NavGurukul learners across campuses. Students post structured doubts with a weekly 20-point bounty budget, peers propose step-by-step explanations and upvote the clearest ones, askers accept solutions to transfer bounties atomically, campus mentors verify answers, and weekly digests summarize campus and organization activity.

---

## Architecture

```
+-------------------+       HTTP / JSON       +-----------------------------------+
|  CLI Front Door   | ----------------------> |         FastAPI Backend           |
|     (cli.py)      |   Bearer JWT (30 min)   |         (backend/main.py)         |
+-------------------+                         +-----------------------------------+
                                                |   |   |   |   |   |   |
                                                v   v   v   v   v   v   v
+-------------------+                         +-----------------------------------+
|  Expiry & Seed    |                         |     Routers (backend/routers/)    |
| expire_doubts.py  |                         | accounts, campuses, subjects,     |
|     seed.py       |                         | doubts, answers, leaderboard,     |
+-------------------+                         | moderation                        |
         |                                    +-----------------------------------+
         |                                                      |
         +------------------------+-----------------------------+
                                  v
                    +---------------------------+
                    |   PostgreSQL Database     |
                    |  (10 tables, schema.sql)  |
                    +---------------------------+
```

---

## Quick Start (10 Minutes)

### 1. Create Virtual Environment & Install Dependencies
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Environment
Copy `.env.example` to `.env` and update your local PostgreSQL credentials:
```bash
cp .env.example .env
```
```env
DB_NAME=doubtbounty
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432
JWT_SECRET_KEY=change_this_local_dev_secret_key
JWT_EXPIRE_MINUTES=30
```

### 3. Initialize PostgreSQL Schema & Seed Data
```bash
psql -U postgres -d doubtbounty -f schema.sql
python seed.py
```
`seed.py` creates 4 campuses (`Pune`, `Bengaluru`, `Dantewada`, `Dharamshala`), 7 subjects (`python`, `sql`, `dsa`, `math`, `economics`, `english`, `management`), 60 users (1 `org_admin`, 4 `campus_admin`, 55 `member`), and 204 doubts across 3 IST weeks with answers, upvotes, bounties, abuse reports, and a collusion pair.

Demo credentials (all seeded users share password `password123`):
- Org Admin: `orgadmin@navgurukul.org`
- Campus Admin (Pune): `admin1@navgurukul.org`
- Learner: `learner1@navgurukul.org`

### 4. Run the FastAPI Server
```bash
uvicorn backend.main:app --reload
```
Interactive Swagger docs: http://127.0.0.1:8000/docs

### 5. Launch the CLI Front Door
In a second terminal:
```bash
python cli.py
```

### 6. Run the Expiry Sweep Script
```bash
python expire_doubts.py
```

### 7. Run the Test Suite
```bash
python -m pytest -v
```
*(The test suite uses `USE_SQLITE=1` with temporary per-test SQLite databases initialized from `schema.sql` and deterministic clock injection so tests run fast without `time.sleep()` or requiring a live PostgreSQL server.)*

---

## Main Flow Examples

### 1. Register & Login
```bash
curl -X POST http://127.0.0.1:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name":"Asha","email":"asha.new@navgurukul.org","password":"password123","campus_id":1}'

curl -X POST http://127.0.0.1:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"learner1@navgurukul.org","password":"password123"}'
```

### 2. Post a Doubt (with `what_i_tried` & Bounty)
```bash
curl -X POST http://127.0.0.1:8000/doubts \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "subject_id": 2,
    "title": "RANK() vs DENSE_RANK() on tied rows",
    "description": "Why does RANK() skip numbers after ties while DENSE_RANK() does not?",
    "what_i_tried": "I ran both on a 5-row sample table and compared the rank column outputs.",
    "bounty_points": 5
  }'
```

### 3. Answer, Upvote, and Accept
```bash
# Post answer
curl -X POST http://127.0.0.1:8000/doubts/1/answers \
  -H "Authorization: Bearer <HELPER_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"body":"RANK() leaves gaps equal to tie count; DENSE_RANK() increments by 1."}'

# Upvote answer
curl -X POST http://127.0.0.1:8000/answers/1/upvote \
  -H "Authorization: Bearer <OTHER_TOKEN>"

# Accept answer (transfers bounty atomically)
curl -X POST http://127.0.0.1:8000/doubts/1/accept/1 \
  -H "Authorization: Bearer <ASKER_TOKEN>"
```

### 4. Leaderboard, Moderation & Weekly Digest
```bash
# Weekly leaderboard
curl http://127.0.0.1:8000/leaderboard -H "Authorization: Bearer <TOKEN>"

# Generate weekly digest (org_admin)
curl -X POST http://127.0.0.1:8000/digest/generate \
  -H "Authorization: Bearer <ORG_ADMIN_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"campus_id": 1}'
```

---

## Project Structure

```
.
├── .env.example
├── .gitignore
├── AI_LOG.md
├── DECISIONS.md
├── README.md
├── cli.py
├── expire_doubts.py
├── requirements.txt
├── schema.sql
├── seed.py
├── backend/
│   ├── __init__.py
│   ├── auth.py
│   ├── database.py
│   ├── main.py
│   ├── schemas.py
│   ├── time_helpers.py
│   ├── wallet.py
│   └── routers/
│       ├── __init__.py
│       ├── accounts.py
│       ├── answers.py
│       ├── campuses.py
│       ├── doubts.py
│       ├── leaderboard.py
│       ├── moderation.py
│       └── subjects.py
└── tests/
    ├── conftest.py
    ├── test_answers_voting_accept.py
    ├── test_auth_campuses_subjects.py
    ├── test_doubts_wallet.py
    ├── test_expiry_and_seed.py
    └── test_leaderboard_moderation_digest.py
```

---

## Team Responsibilities

| Member | Responsibility | Integrated Modules |
| :--- | :--- | :--- |
| **Person 1** | Authentication, accounts, JWT, roles, campuses & subjects | `backend/auth.py`, `backend/database.py`, `backend/schemas.py`, `backend/main.py`, `backend/routers/{accounts,campuses,subjects}.py` |
| **Person 2** | Doubts, IST week helper, weekly bounty wallet & withdrawal | `backend/time_helpers.py`, `backend/wallet.py`, `backend/routers/doubts.py` |
| **Person 3** | Answers, upvote toggles, editing, acceptance & verification | `backend/routers/answers.py` |
| **Person 4** | Leaderboard, profiles, moderation, collusion flags & digest | `backend/routers/leaderboard.py`, `backend/routers/moderation.py` |
| **Person 5** | Integration, `seed.py`, `expire_doubts.py`, `pytest`, CLI & docs | `schema.sql`, `seed.py`, `expire_doubts.py`, `cli.py`, `tests/`, `README.md`, `DECISIONS.md`, `AI_LOG.md` |
