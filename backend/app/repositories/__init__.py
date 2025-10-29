"""
Export all repositories for easy importing.
"""

from app.repositories.user import UserRepository
from app.repositories.beach import BeachRepository
from app.repositories.forecast import ForecastRepository
from app.repositories.saved_forecast import SavedForecastRepository
from app.repositories.favorite_beach import FavoriteBeachRepository

__all__ = [
    "UserRepository",
    "BeachRepository",
    "ForecastRepository",
    "SavedForecastRepository",
    "FavoriteBeachRepository",
]
