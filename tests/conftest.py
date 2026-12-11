import os
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from app.db.base import Base
from app.db.session import get_db
from app.main import app

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["REDIS_URL"] = ""


@pytest_asyncio.fixture
async def client():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app),
                           base_url="http://test") as test_client:
        yield test_client
    app.dependency_overrides.clear()
    await engine.dispose()


@pytest_asyncio.fixture
async def auth_headers(client):
    response = await client.post("/api/v1/auth/register",
                                 json={"first_name": "Ivan",
                                       "last_name": "Ivanov",
                                       "username": "test_user",
                                       "password": "strong-pass-123"})
    assert response.status_code == 201
    login = await client.post("/api/v1/auth/login",
                              json={"username": "test_user",
                                    "password": "strong-pass-123"})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}
