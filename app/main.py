from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import settings
from app.db.init_db import init_db
from app.services.events import close_redis


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Create the local database and tables automatically on first launch.
    await init_db()
    yield
    await close_redis()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Asynchronous task-management API with JWT authentication and duration estimates.",
    lifespan=lifespan,
)
app.include_router(api_router, prefix="/api/v1")


@app.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
