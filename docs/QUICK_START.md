# SurfForecast Setup Guide

## Quick Start (Local Development)

### Prerequisites
- Python 3.11+
- Node.js 16+
- PostgreSQL (optional, for production) or SQLite (for local dev)

### 1. Clone and Enter Backend

```bash
cd backend
python -m venv .venv

# Windows:
.\.venv\Scripts\activate

# Linux/Mac:
source .venv/bin/activate

pip install -e .
```

### 2. Database Setup (Local)

The project uses **SQLite for local development** (already configured in `.env`):

```bash
alembic upgrade head
```

This creates `surforecast_local.db` with all tables (User, UserProfile, Beach, Forecast).

### 3. Run Backend

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API available at: http://localhost:8000

### 4. Frontend (in separate terminal)

```bash
cd frontend
npm install
npm run dev
```

Frontend available at: http://localhost:5173

---

## Docker Compose (Full Stack with PostgreSQL)

For production-like setup with PostgreSQL:

```bash
docker-compose up --build
```

This starts:
- **PostgreSQL** on localhost:5432 (for database)
- **Backend** on localhost:8000
- **Frontend** on localhost:5173

Migrations run automatically via Alembic.

---

## Database

### Architecture
- **Models** (ORM): `backend/app/models/`
- **Repositories** (Data Access): `backend/app/repositories/`
- **Database Config**: `backend/app/database.py`
- **Migrations**: `backend/migrations/`

### Switching Database

**To use PostgreSQL locally:**

1. Update `.env`:
   ```properties
   DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/surforecast_db
   ```

2. Start PostgreSQL (Docker or local):
   ```bash
   docker run -e POSTGRES_PASSWORD=password -d -p 5432:5432 postgres:15
   ```

3. Run migrations:
   ```bash
   alembic upgrade head
   ```

---

## Testing

```bash
cd backend
pytest -v                    # Run all tests
pytest tests/test_forecast_service.py -v  # Specific test file
pytest -m "not asyncio" -v   # Skip async tests
```

---

## Services

### Already Implemented ✅

- **ForecastService** (`backend/app/services/forecastService.py`)
  - Fetches data from Stormglass API
  - Normalizes and categorizes conditions
  - Returns neutral, objective data

- **BeachOrientationService** (`backend/app/services/beachOrientationService.py`)
  - Queries Overpass API (OpenStreetMap)
  - Calculates beach-facing azimuth
  - Detects water areas

### APIs

- `GET /health` - Health check
- `POST /api/forecast/point` - Get forecast for location
- `POST /api/beach/resolve` - Resolve beach location and orientation
- `POST /api/chat/ask` - Chat interface (mock, to be implemented)

---

## Next Steps

1. **Implement User Management**
   - Endpoints: POST /api/users/register, POST /api/users/login
   - Use repositories in `backend/app/repositories/user.py`

2. **Integrate Personalization**
   - Store user profiles in DB
   - Apply personalization factor to forecast scores

3. **Implement Chat Orchestration**
   - Parse user questions
   - Query beach/forecast data
   - Generate recommendations with LLM

---

## Documentation

- Database setup: `docs/DATABASE_SETUP.md`
- Architecture: `docs/ARCHITECTURE.md`
- Testing: `docs/testsForecastService.md`
- Examples: `docs/USAGE_EXAMPLES.md`

---

## Troubleshooting

### "No such table" Error
```bash
alembic upgrade head
```

### Connection Refused (Backend can't reach DB)
- Check `.env` DATABASE_URL
- Ensure PostgreSQL is running if using it

### Import Errors
```bash
pip install -e .  # Reinstall package in editable mode
```

### Port Already in Use
```bash
# Change port in .env or:
uvicorn app.main:app --port 8001
```
