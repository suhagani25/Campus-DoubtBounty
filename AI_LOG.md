# AI Usage Log (`AI_LOG.md`)

In accordance with Section 4 & Section 5 of the DoubtBounty specification, this log records where AI assistance was used during integration and finalization.

| Area | What Was Asked | What Was Kept | What Was Changed / Verified |
| :--- | :--- | :--- | :--- |
| Branch Integration | Merge the three feature branches (`answers-voting`, `doubts-wallet`, `leaderboard`) against `schema.sql` and business rules BR-1..BR-17. | Preserved Person 1's auth/campus/subject structure, Person 2's time/wallet concepts, Person 3's answer/voting/accept logic, and Person 4's leaderboard/moderation/digest structure. | Upgraded in-memory prototypes to unified PostgreSQL queries, aligned status codes (`401/403/404/409/422/429`), and standardized `status='open'` and `bounty_ledger`. |
| Person 5 Deliverables | Implement `seed.py`, `expire_doubts.py`, `cli.py`, and `pytest` suite covering all mandatory cases. | Generated the 60-user / 200-doubt seed script, 168-hour expiry sweep, `httpx`-only CLI front door, and 26 `pytest` cases. | Verified all 26 tests pass with deterministic fake-clock time simulation (no `time.sleep()`). |
| Documentation | Produce `README.md` and `DECISIONS.md` per Section 4 & Section 6. | Architecture diagram, 10-minute quickstart, API examples, and Section 6 decision rationale. | Verified all commands, file paths, and routes match the implemented codebase. |
