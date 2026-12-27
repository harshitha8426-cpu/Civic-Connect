"""Database session management for CivicConnect."""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from ..core.config import settings

# Create async engine
engine = create_async_engine(
    settings.SQLALCHEMY_DATABASE_URL,
    echo=settings.DEBUG,
    future=True,
)

# Create session maker
AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    autoflush=False,
    autocommit=False,
)

# Base class for models
Base = declarative_base()


async def get_db_session() -> AsyncSession:
    """Get database session dependency."""
    async with AsyncSessionLocal() as session:
        yield session
        await session.close()


async def init_db() -> None:
    """Initialize database by creating all tables."""
    async with engine.begin() as conn:
        # Create all tables defined in models
        from ...app.models import models  # noqa: F401 - ensures models are registered
        await conn.run_sync(models.Base.metadata.create_all)
    print("Database tables created successfully")