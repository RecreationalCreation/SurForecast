"""
UserForecastScore model: simplified match summary between user profile and forecast.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, ForeignKey, DateTime, UniqueConstraint, Index, Text
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class UserForecastScore(BaseModel):
    """
    Simplified match summary between user profile and forecast.
    
    Stores a lightweight summary of how well a forecast matches user preferences
    (calculated by the AI model layer). Only keeps essential information:
    - Whether the forecast matches the user's profile
    - A brief summary/explanation of the match
    - Timestamp of evaluation
    
    This is NOT used for scoring logic - that's handled by the AI model.
    This table is just a cache/summary of what the AI decided.
    """
    
    __tablename__ = "user_forecast_scores"
    
    # Foreign Keys
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    forecast_id = Column(Integer, ForeignKey("forecasts.id", ondelete="CASCADE"), nullable=False)
    
    # Simple match summary (brief AI evaluation)
    # e.g., "Good match: suitable wave height and offshore wind"
    # or "Not ideal: wind is too strong for this skill level"
    match_summary = Column(Text, nullable=True)
    
    # Metadata
    evaluated_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="forecast_scores")
    forecast = relationship("Forecast", back_populates="forecast_scores")
    
    # Constraints
    __table_args__ = (
        UniqueConstraint("user_id", "forecast_id", name="uq_user_forecast_score"),
        Index("idx_user_forecast_scores_user", "user_id"),
        Index("idx_user_forecast_scores_forecast", "forecast_id"),
    )
    
    def __repr__(self):
        return f"<UserForecastScore user_id={self.user_id} forecast_id={self.forecast_id}>"
