import os
import logging
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import forecastApi as forecast_router
from app.api import beachOrientationApi as beach_router
from app.api import personalizationApi as personalization_router
from app.database import init_db, close_db, get_session

logger = logging.getLogger(__name__)
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")


# ============================================================================
# FASTAPI LIFESPAN EVENTS
# ============================================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI lifespan context manager for startup and shutdown events.
    
    - Startup: Initialize database connection pool
    - Shutdown: Close all connections
    """
    # Startup
    logger.info("Starting SurfForecast API...")
    await init_db()
    logger.info("Database initialized successfully")
    yield
    # Shutdown
    logger.info("Shutting down SurfForecast API...")
    await close_db()
    logger.info("Database connections closed")


# ============================================================================
# FASTAPI APP
# ============================================================================
app = FastAPI(
    title="SurfForecast API",
    version="0.1.0",
    description="Global deterministic surf forecasting assistant",
    lifespan=lifespan,
)

app.include_router(forecast_router.router)
app.include_router(beach_router.router)
app.include_router(personalization_router.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Chat mock models / endpoint (existing)
class ChatAskRequest(BaseModel):
    text: str = Field(..., description="User question (surf-only)")
    lat: Optional[float] = None
    lon: Optional[float] = None
    date: Optional[str] = Field(None, description="YYYY-MM-DD")

class ChatAskResponse(BaseModel):
    answer: str
    used_location: Optional[dict] = None
    used_date: Optional[str] = None
    orientation: Optional[dict] = None
    best_windows: Optional[list] = None
    debug: Optional[dict] = None

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/api/chat/ask", response_model=ChatAskResponse)
async def chat_ask(body: ChatAskRequest):
    if not body.text or len(body.text.strip()) == 0:
        raise HTTPException(status_code=400, detail="Question text is required.")
    # Mock response — will be replaced later by real orchestration
    return ChatAskResponse(
        answer="Example response. Soon this will use beach orientation and real forecast data.",
        used_location=({"lat": body.lat, "lon": body.lon} if body.lat and body.lon else None),
        used_date=body.date,
        orientation=None,
        best_windows=[],
        debug={"note": "mock response"},
    )

