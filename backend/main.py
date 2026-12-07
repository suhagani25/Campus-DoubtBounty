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

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="DoubtBounty", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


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
