"""
SavedForecast model: user-saved forecasts (persistent).
"""

from datetime import datetime
from sqlalchemy import Column, Integer, ForeignKey, DateTime, Text, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class SavedForecast(BaseModel):
    """
    Forecast saved by a user for permanent storage.
    
    When a user saves a forecast, it is marked as persistent
    and will never be auto-deleted by cleanup jobs.
    
    Stores:
    - User and forecast references
    - Timestamp of when saved
    - Optional user notes/annotations
    """
    
    __tablename__ = "saved_forecasts"
    
    # Foreign Keys
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    forecast_id = Column(Integer, ForeignKey("forecasts.id", ondelete="CASCADE"), nullable=False)
    
    # Metadata
    saved_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    notes = Column(Text, nullable=True)  # User-provided notes (e.g., "best session of 2025")
    
    # Relationships
    user = relationship("User", back_populates="saved_forecasts")
    forecast = relationship("Forecast", back_populates="saved_by_users")
    
    # Constraints
    __table_args__ = (
        UniqueConstraint("user_id", "forecast_id", name="uq_user_saved_forecast"),
        Index("idx_saved_forecasts_user", "user_id"),
    )
    
    def __repr__(self):
        return f"<SavedForecast user_id={self.user_id} forecast_id={self.forecast_id}>"
