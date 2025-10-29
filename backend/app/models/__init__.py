"""
ORM models for SurfForecast database.

Exports all models to ensure they are loaded by SQLAlchemy.
"""

from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.beach import Beach
from app.models.forecast import Forecast
from app.models.user_forecast_score import UserForecastScore
from app.models.saved_forecast import SavedForecast
from app.models.favorite_beach import FavoriteBeach
from app.models.chat_message import ChatMessage

__all__ = [
    "User",
    "UserProfile",
    "Beach",
    "Forecast",
    "UserForecastScore",
    "SavedForecast",
    "FavoriteBeach",
    "ChatMessage",
]
