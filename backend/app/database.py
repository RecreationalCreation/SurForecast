"""
Database configuration and session management for SurfForecast.

Provides:
- Async SQLAlchemy engine and session factory
- Declarative base for ORM models
- Dependency injection for FastAPI routes
- Connection pool management
"""

from typing import AsyncGenerator, Optional
import logging

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    async_sessionmaker,
)
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool, QueuePool

from app.config import get_settings

logger = logging.getLogger(__name__)

# Declarative base for all ORM models
Base = declarative_base()

# Global engine and session factory (initialized at app startup)
_engine = None
_AsyncSessionLocal = None


async def init_db() -> None:
    """
    Initialize database engine and session factory at application startup.
    Should be called once in app.on_event("startup").
    """
    global _engine, _AsyncSessionLocal
    
    settings = get_settings()
    database_url = settings.database_url
    
    logger.info(f"Initializing database: {database_url.split('@')[1] if '@' in database_url else 'sqlite'}")
    
    # Configure pool based on environment
    # Use NullPool for SQLite (testing), QueuePool for PostgreSQL (production)
    if "sqlite" in database_url:
        pool_class = NullPool
        pool_kwargs = {}
    else:
        pool_class = QueuePool
        pool_kwargs = {
            "pool_size": settings.db_pool_size,
            "max_overflow": settings.db_max_overflow,
            "pool_recycle": settings.db_pool_recycle,
            "pool_pre_ping": True,  # Test connections before using
        }
    
    _engine = create_async_engine(
        database_url,
        echo=settings.db_echo,
        pool_class=pool_class,
        **pool_kwargs,
    )
    
    _AsyncSessionLocal = async_sessionmaker(
        _engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    
    logger.info("Database initialized successfully")


async def close_db() -> None:
    """
    Close database connections at application shutdown.
    Should be called in app.on_event("shutdown").
    """
    global _engine
    
    if _engine is None:
        return
    
    logger.info("Closing database connections...")
    await _engine.dispose()
    logger.info("Database connections closed")


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency injection for FastAPI routes to get async database session.
    
    Usage in route:
        async def my_route(session: AsyncSession = Depends(get_session)):
            ...
    """
    global _AsyncSessionLocal
    
    if _AsyncSessionLocal is None:
        raise RuntimeError("Database not initialized. Call init_db() at startup.")
    
    async with _AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def create_all_tables() -> None:
    """
    Create all database tables defined by ORM models.
    Useful for initialization scripts or testing.
    """
    global _engine
    
    if _engine is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")
    
    logger.info("Creating all database tables...")
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created successfully")


async def drop_all_tables() -> None:
    """
    Drop all database tables.
    WARNING: Use only in testing/development environments!
    """
    global _engine
    
    if _engine is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")
    
    logger.warning("Dropping all database tables... (This is a destructive operation)")
    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    logger.info("All database tables dropped")
