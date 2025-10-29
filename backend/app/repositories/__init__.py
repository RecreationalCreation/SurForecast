"""
Export all repositories for easy importing.
"""

from app.repositories.user import UserRepository
from app.repositories.beach import BeachRepository
from app.repositories.forecast import ForecastRepository

__all__ = ["UserRepository", "BeachRepository", "ForecastRepository"]
