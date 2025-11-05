import os
import logging
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.api import forecastApi as forecast_router
from app.api import beachApi as beach_router
from app.api import savedForecastApi as saved_forecast_router
from app.api import userApi as user_router
from app.services.rate_limiter import RateLimitMiddleware

# Configure logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=LOG_LEVEL,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

logger = logging.getLogger(__name__)
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")


# ============================================================================
# FASTAPI LIFESPAN EVENTS
# ============================================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI lifespan context manager for startup and shutdown events.
    
    - Startup: Initialize Supabase client
    - Shutdown: Cleanup
    """
    # Startup
    logger.info("Starting SurfForecast API...")
    logger.info("✅ Ready with Supabase backend")
    yield
    # Shutdown
    logger.info("Shutting down SurfForecast API...")
    logger.info("✅ Goodbye!")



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
app.include_router(saved_forecast_router.router)
app.include_router(user_router.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(RateLimitMiddleware)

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

