"""
Models for SurfForecast - Pydantic Documentation Only

Nota: Modelos SQLAlchemy ORM foram removidos com a migração para Supabase.
      Este módulo agora contém apenas modelos Pydantic para documentação,
      validação e IDE support.

Importar de:
    from app.models.documentation import User, UserProfile, Beach, Forecast, ...
"""

from app.models.documentation import (
    User,
    UserProfile,
    Beach,
    Forecast,
    SavedForecast,
    ChatMessage,
    UserCreate,
    UserUpdate,
    BeachCreate,
    ForecastCreate,
    SavedForecastCreate,
    ChatMessageCreate,
)

__all__ = [
    # Models
    "User",
    "UserProfile",
    "Beach",
    "Forecast",
    "SavedForecast",
    "ChatMessage",
    # Create/Update Schemas
    "UserCreate",
    "UserUpdate",
    "BeachCreate",
    "ForecastCreate",
    "SavedForecastCreate",
    "ChatMessageCreate",
]
