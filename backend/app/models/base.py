"""
Base model with common fields (id, created_at, updated_at).
"""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, DateTime
from app.database import Base


class BaseModel(Base):
    """Abstract base model with common timestamp fields."""
    
    __abstract__ = True
    
    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
