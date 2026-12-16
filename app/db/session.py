from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings

connect_args = {"check_same_thread": False} if (
    settings.database_url.startswith("sqlite")) else {}
engine = create_async_engine(settings.database_url, echo=False,
                             connect_args=connect_args)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
