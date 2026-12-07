from fastapi import FastAPI

from backend.routers import (
    accounts,
    answers,
    campuses,
    doubts,
    leaderboard,
    moderation,
    subjects,
)

app = FastAPI(title="DoubtBounty", version="1.0.0")


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}


app.include_router(accounts.router)
app.include_router(campuses.router)
app.include_router(subjects.router)
app.include_router(doubts.router)
app.include_router(answers.router)
app.include_router(leaderboard.router)
app.include_router(moderation.router)
