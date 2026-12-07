"""
Simple CLI front door for DoubtBounty.
Communicates exclusively with the FastAPI HTTP API (never directly with the DB).

Usage:
    python cli.py
"""
import os
import httpx

API_URL = os.getenv("DOUBTBOUNTY_API_URL", "http://127.0.0.1:8000").rstrip("/")


class DoubtBountyCLI:
    def __init__(self, base_url: str = API_URL):
        self.base_url = base_url
        self.token: str | None = None

    def _headers(self) -> dict:
        if not self.token:
            return {}
        return {"Authorization": f"Bearer {self.token}"}

    def login(self):
        email = input("Email: ").strip()
        password = input("Password: ").strip()
        resp = httpx.post(
            f"{self.base_url}/auth/login",
            json={"email": email, "password": password},
            timeout=10,
        )
        if resp.status_code == 200:
            self.token = resp.json()["access_token"]
            print("Logged in successfully.")
        else:
            print(f"Login failed ({resp.status_code}): {resp.text}")

    def show_me(self):
        resp = httpx.get(f"{self.base_url}/me", headers=self._headers(), timeout=10)
        if resp.status_code == 200:
            me = resp.json()
            print(
                f"\nUser: {me['name']} ({me['role']}) | Campus: {me['campus']} | "
                f"Weekly Left: {me['current_weekly_bounty_left']} | Earned: {me['total_earned_points']}"
            )
        else:
            print(f"Error ({resp.status_code}): {resp.text}")

    def list_doubts(self):
        subject_id = input("Filter subject_id (Enter for all): ").strip()
        status = input("Filter status [open/solved/expired] (Enter for all): ").strip()
        params = {}
        if subject_id:
            params["subject_id"] = int(subject_id)
        if status:
            params["status"] = status
        resp = httpx.get(
            f"{self.base_url}/doubts",
            headers=self._headers(),
            params=params,
            timeout=10,
        )
        if resp.status_code != 200:
            print(f"Error ({resp.status_code}): {resp.text}")
            return
        items = resp.json()["items"]
        print("\nID  | Status | Bounty | Subject    | Answers | Title")
        print("-" * 75)
        for d in items:
            print(
                f"{d['id']:<3} | {d['status']:<6} | {d['bounty_points']:<6} | "
                f"{d['subject_slug']:<10} | {d['answer_count']:<7} | {d['title'][:35]}"
            )

    def view_doubt(self):
        doubt_id = int(input("Doubt ID: ").strip())
        resp = httpx.get(
            f"{self.base_url}/doubts/{doubt_id}",
            headers=self._headers(),
            timeout=10,
        )
        if resp.status_code != 200:
            print(f"Error ({resp.status_code}): {resp.text}")
            return
        d = resp.json()
        print(f"\n[{d['status'].upper()}] {d['title']} (Bounty: {d['bounty_points']})")
        print(f"Subject: {d['subject_name']} | Campus: {d['campus_name']} | Asker: {d['asker_name']}")
        print(f"Description: {d['description']}")
        print(f"What I Tried: {d['what_i_tried']}")
        print("\nAnswers:")
        print("ID  | Author           | Upvotes | Accepted | Verified | Body")
        print("-" * 75)
        for a in d["answers"]:
            print(
                f"{a['id']:<3} | {a['author_name'][:16]:<16} | {a['upvotes']:<7} | "
                f"{str(a['is_accepted']):<8} | {str(a['mentor_verified']):<8} | {a['body'][:30]}"
            )

    def post_doubt(self):
        subject_id = int(input("Subject ID: ").strip())
        title = input("Title (10-150 chars): ").strip()
        description = input("Description (20-3000 chars): ").strip()
        what_i_tried = input("What I Tried (20-2000 chars): ").strip()
        bounty = int(input("Bounty (1-10): ").strip())
        resp = httpx.post(
            f"{self.base_url}/doubts",
            headers=self._headers(),
            json={
                "subject_id": subject_id,
                "title": title,
                "description": description,
                "what_i_tried": what_i_tried,
                "bounty_points": bounty,
            },
            timeout=10,
        )
        print(f"Response ({resp.status_code}): {resp.json()}")

    def post_answer(self):
        doubt_id = int(input("Doubt ID: ").strip())
        body = input("Answer body (20-4000 chars): ").strip()
        resp = httpx.post(
            f"{self.base_url}/doubts/{doubt_id}/answers",
            headers=self._headers(),
            json={"body": body},
            timeout=10,
        )
        print(f"Response ({resp.status_code}): {resp.json()}")

    def upvote_answer(self):
        answer_id = int(input("Answer ID: ").strip())
        resp = httpx.post(
            f"{self.base_url}/answers/{answer_id}/upvote",
            headers=self._headers(),
            timeout=10,
        )
        print(f"Response ({resp.status_code}): {resp.json()}")

    def accept_answer(self):
        doubt_id = int(input("Doubt ID: ").strip())
        answer_id = int(input("Answer ID: ").strip())
        resp = httpx.post(
            f"{self.base_url}/doubts/{doubt_id}/accept/{answer_id}",
            headers=self._headers(),
            timeout=10,
        )
        print(f"Response ({resp.status_code}): {resp.json()}")

    def show_leaderboard(self):
        week = input("Week key (e.g. 2026-W49, Enter for current): ").strip()
        params = {"week": week} if week else {}
        resp = httpx.get(
            f"{self.base_url}/leaderboard",
            headers=self._headers(),
            params=params,
            timeout=10,
        )
        if resp.status_code != 200:
            print(f"Error ({resp.status_code}): {resp.text}")
            return
        data = resp.json()
        print(f"\nLeaderboard ({data['week']}):")
        print("Rank | Name              | Campus      | Score | Accepted | Verified | Upvotes")
        print("-" * 80)
        for e in data["items"]:
            print(
                f"{e['rank']:<4} | {e['name'][:17]:<17} | {e['campus_name'][:11]:<11} | "
                f"{e['score']:<5} | {e['accepted_answers']:<8} | {e['verified_answers']:<8} | {e['upvotes_received']}"
            )

    def run(self):
        print(f"DoubtBounty CLI (API: {self.base_url})")
        while True:
            print(
                "\n1. Login  2. My Profile  3. Doubt Board  4. View Doubt\n"
                "5. Post Doubt  6. Post Answer  7. Upvote  8. Accept  9. Leaderboard  0. Exit"
            )
            choice = input("Choose: ").strip()
            if choice == "0":
                break
            elif choice == "1":
                self.login()
            elif choice == "2":
                self.show_me()
            elif choice == "3":
                self.list_doubts()
            elif choice == "4":
                self.view_doubt()
            elif choice == "5":
                self.post_doubt()
            elif choice == "6":
                self.post_answer()
            elif choice == "7":
                self.upvote_answer()
            elif choice == "8":
                self.accept_answer()
            elif choice == "9":
                self.show_leaderboard()
            else:
                print("Invalid choice.")


if __name__ == "__main__":
    DoubtBountyCLI().run()
