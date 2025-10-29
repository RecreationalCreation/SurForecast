"""
UserForecastScore model: personalized forecast scores cache.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, Float, ForeignKey, DateTime, UniqueConstraint, Index, JSON
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class UserForecastScore(BaseModel):
    """
    Personalized forecast score for a user.
    
    Caches the calculated personalized score and breakdown to avoid
    re-computing on every request. Invalidated when UserProfile changes.
    
    Stores:
    - Personalized score (0-100)
    - Personalization factor (multiplier applied to base score)
    - Score breakdown (JSON with component contributions)
    """
    
    __tablename__ = "user_forecast_scores"
    
    # Foreign Keys
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    forecast_id = Column(Integer, ForeignKey("forecasts.id", ondelete="CASCADE"), nullable=False)
    
    # Personalized Score
    personalized_score = Column(Float, nullable=False)  # FinalScore (0-100)
    personalization_factor = Column(Float, nullable=False)  # Multiplier applied to base score
    
    # Score breakdown (JSON format)
    # Example: {
    #   "wave_height_match": 0.95,
    #   "wave_period_match": 0.85,
    #   "wind_penalty": -0.10,
    #   "skill_bonus": 0.15,
    #   "time_preference": 0.80,
    #   "crowd_penalty": -0.05
    # }
    # Using JSON (not JSONB) for SQLite compatibility; PostgreSQL will use JSONB
    score_breakdown = Column(JSON, nullable=True)
    
    # Metadata
    calculated_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="forecast_scores")
    forecast = relationship("Forecast", back_populates="user_scores")
    
    # Constraints
    __table_args__ = (
        UniqueConstraint("user_id", "forecast_id", name="uq_user_forecast_score"),
        Index("idx_user_forecast_scores_user", "user_id"),
        Index("idx_user_forecast_scores_forecast", "forecast_id"),
        Index("idx_user_forecast_scores_score", "personalized_score"),  # For top recommendations
    )
    
    def __repr__(self):
        return f"<UserForecastScore user_id={self.user_id} forecast_id={self.forecast_id} score={self.personalized_score:.1f}>"
