"""
ORM models for SurfForecast database.

Exports all models to ensure they are loaded by SQLAlchemy.
"""

from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.beach import Beach
from app.models.forecast import Forecast

__all__ = ["User", "UserProfile", "Beach", "Forecast"]
