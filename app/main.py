from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import auth, settings, monitoring, debts
from app.services.scheduler import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title="Debt Tracker API",
    description="Personal debt tracking and monitoring system",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(auth.router)
app.include_router(settings.router)
app.include_router(monitoring.router)
app.include_router(debts.router)


@app.get("/")
async def root():
    return {"message": "Debt Tracker API"}
