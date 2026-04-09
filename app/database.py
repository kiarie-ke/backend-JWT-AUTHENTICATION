from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from .config import settings

db_url = settings.DATABASE_URL

def get_async_db_url() -> str:
    if not db_url:
        raise ValueError("DATABASE_URL has not been set up")

    if db_url.startswith("postgresql+asyncpg://"):
        return db_url.split('?')[0]

    elif db_url.startswith("postgresql://"):
        return db_url.replace("postgresql://", "postgresql+asyncpg://", 1).split('?')[0]

    else:
        raise ValueError(f"Unsupported DATABASE_URL scheme: {db_url}")


engine = create_async_engine(
    get_async_db_url(),
    echo=True,
    connect_args={"ssl": True}
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

class Base(DeclarativeBase):
    pass

async def get_async_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
