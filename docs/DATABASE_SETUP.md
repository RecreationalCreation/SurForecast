# Database Setup Guide

## Overview

SurfForecast uses:
- **SQLAlchemy 2.0** async for ORM (Object-Relational Mapping)
- **Alembic** for schema migrations (version control for databases)
- **PostgreSQL** for production (recommended) with async driver `asyncpg`
- **SQLite** for local development and testing with `aiosqlite`

## Local Development Setup (SQLite)

### 1. Install Dependencies

```bash
cd backend
pip install -e .  # Installs all dependencies from pyproject.toml
```

### 2. Configure Environment

The `.env` file is already configured for SQLite:

```properties
DATABASE_URL=sqlite+aiosqlite:///./surforecast_local.db
DB_ECHO=False
DB_POOL_SIZE=5
DB_MAX_OVERFLOW=10
DB_POOL_RECYCLE=3600
```

### 3. Run Migrations

```bash
alembic upgrade head
```

This creates `surforecast_local.db` with all necessary tables.

### 4. Start Backend

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Production Setup (PostgreSQL)

### 1. Create PostgreSQL Database

```bash
# Using Supabase, Render, Neon, or local PostgreSQL:
createdb -U postgres -E utf8 surforecast_db
```

### 2. Update Environment Variables

```properties
DATABASE_URL=postgresql+asyncpg://user:password@host:5432/surforecast_db
DB_ECHO=False
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=10
DB_POOL_RECYCLE=3600
```

### 3. Run Migrations

```bash
alembic upgrade head
```

## Database Schema

### Users Table
- Stores user authentication (email, username, password_hash)
- Links to UserProfile for personalization

### UserProfiles Table
- User surf preferences (skill level, wave preferences, wind tolerance)
- Linked to User (1-to-1 relationship)

### Beaches Table
- Beach locations with geographic data (lat, lon)
- Beach-facing azimuth (orientation calculated by BeachOrientationService)
- Unique constraint on (latitude, longitude)

### Forecasts Table
- Persisted forecast data from Stormglass (normalized)
- Wave/wind categorization
- Base score (physics-driven) and personalization score
- Indexed by beach_id, forecast_time, and final_score for fast queries

## Migration Workflow

### Create a New Migration

```bash
alembic revision --autogenerate -m "Description of changes"
```

This creates a new file in `migrations/versions/` with your changes.

### Apply Migrations

```bash
alembic upgrade head  # Apply all pending migrations
alembic upgrade +1    # Apply next one migration
```

### Rollback

```bash
alembic downgrade -1  # Rollback last migration
```

### View Migration Status

```bash
alembic current
alembic history
```

## Connection Pooling

### SQLite (Development)
- Uses `NullPool` (no pooling overhead for testing)
- No connection limits

### PostgreSQL (Production)
- Uses `QueuePool` with:
  - `pool_size=20` - Base connections to keep open
  - `max_overflow=10` - Extra connections for peak load
  - `pool_recycle=3600` - Recycle connections every 1 hour
  - `pool_pre_ping=True` - Test connections before using (prevents timeout errors)

## API Usage with Database

### Example: Get Database Session in Route

```python
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.repositories import BeachRepository

@app.get("/api/beaches/{beach_id}")
async def get_beach(beach_id: int, session: AsyncSession = Depends(get_session)):
    repo = BeachRepository(session)
    beach = await repo.get_by_id(beach_id)
    return beach
```

### Example: Create Data

```python
async def create_beach(session: AsyncSession = Depends(get_session)):
    repo = BeachRepository(session)
    beach = await repo.create(
        name="Praia da Costa",
        country="Portugal",
        region="Aveiro",
        latitude=40.5,
        longitude=-8.7,
        beach_facing_azimuth=90.0
    )
    await repo.commit()
    return beach
```

## Troubleshooting

### "No such table" Error
```bash
# Check migration status
alembic current

# If needed, create tables manually
alembic upgrade head
```

### Connection Pool Exhausted
Increase `pool_size` and `max_overflow` in environment variables.

### "Lost connection to MySQL/PostgreSQL server"
Increase `pool_recycle` value (default 3600 seconds = 1 hour).

### Testing with Fresh Database

```python
# In conftest.py
@pytest.fixture
async def db_session():
    await create_all_tables()  # Create schema
    yield session
    await drop_all_tables()    # Cleanup
```

## References

- [SQLAlchemy Async](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [PostgreSQL Connection Pooling](https://www.postgresql.org/docs/current/sql-createuser.html)
