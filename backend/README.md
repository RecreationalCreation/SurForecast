# SurfForecast Backend

FastAPI backend for SurfForecast - global deterministic surf forecasting assistant.

## Features

- **Async-first architecture** with FastAPI and SQLAlchemy
- **Deterministic forecasting** using Stormglass API
- **Beach orientation analysis** using OpenStreetMap data
- **Personalized recommendations** based on user preferences
- **PostgreSQL/SQLite** database support with Alembic migrations

## Quick Start

```bash
# Install dependencies
pip install -e .

# Run migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Documentation

- `docs/DATABASE_SETUP.md` - Database configuration guide
- `docs/QUICK_START.md` - Quick start guide
- `TROUBLESHOOTING.md` - Troubleshooting guide

## Testing

```bash
pytest -v
```

## API Endpoints

- `GET /health` - Health check
- `POST /api/forecast/point` - Get forecast for location
- `POST /api/beach/resolve` - Resolve beach location and orientation
- `POST /api/chat/ask` - Chat interface

## Stack

- **Framework**: FastAPI
- **ORM**: SQLAlchemy 2.0 (async)
- **Database**: PostgreSQL / SQLite
- **Migrations**: Alembic
- **Testing**: pytest + pytest-asyncio
- **Async Drivers**: asyncpg (PostgreSQL), aiosqlite (SQLite)
