import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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

_default_origins = [
    "http://127.0.0.1:5500",
    "http://localhost:5500",
]
_cors_env = os.getenv("CORS_ORIGINS", "")
allow_origins = [o.strip() for o in _cors_env.split(",") if o.strip()] or _default_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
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
