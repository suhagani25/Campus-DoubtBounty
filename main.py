
from fastapi import FastAPI

from routers import accounts

from fastapi import FastAPI

from routers import accounts, campuses, subjects

app = FastAPI(title="DoubtBounty")

app.include_router(accounts.router)
app.include_router(campuses.router)
app.include_router(subjects.router)
