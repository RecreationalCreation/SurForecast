"""
Forecast model: persisted forecast data with scoring.
"""

from datetime import datetime
from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey, Index, Text, CheckConstraint, Boolean
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Forecast(BaseModel):
    """
    Persisted forecast data with personalization score.
    
    Stores:
    - Raw forecast data from Stormglass (normalized)
    - Calculated base score (physics-driven)
    - Temporal information and retention policy
    - Relationships to user scores and saved forecasts
    
    Retention Policy:
    - Forecasts for dates in the past are automatically deleted daily (unless is_persistent=True)
    - Saved forecasts (by users) are marked as persistent and never auto-deleted
    """
    
    __tablename__ = "forecasts"
    
    beach_id = Column(Integer, ForeignKey("beaches.id", ondelete="CASCADE"), nullable=False)
    
    # Temporal fields
    valid_at = Column(DateTime(timezone=True), nullable=False)  # When is this forecast valid
    forecast_time = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)  # When generated
    
    # Source
    source = Column(String(100), default="stormglass", nullable=False)
    
    # Raw normalized data from Stormglass
    swell_height = Column(Float, nullable=False)  # meters
    swell_period = Column(Float, nullable=True)   # seconds
    swell_direction = Column(Float, nullable=True)  # degrees (0-360)
    
    wave_height = Column(Float, nullable=False)  # meters
    wave_period = Column(Float, nullable=False)  # seconds
    wave_direction = Column(Float, nullable=False)  # degrees (0-360)
    
    wind_speed = Column(Float, nullable=False)  # m/s
    wind_direction = Column(Float, nullable=False)  # degrees (0-360)
    
    water_temperature = Column(Float, nullable=True)  # Celsius
    air_temperature = Column(Float, nullable=True)  # Celsius
    
    # Categorization (from config thresholds)
    wave_height_category = Column(String(50), nullable=False)  # very small, small, medium, large, very large
    wave_period_category = Column(String(50), nullable=False)  # short, medium, long
    wind_speed_category = Column(String(50), nullable=False)  # weak, moderate, strong
    
    wave_alignment = Column(String(50), nullable=False)  # frontal, diagonal, lateral, offshore
    wind_alignment = Column(String(50), nullable=False)  # onshore, side-onshore, side-offshore, offshore
    
    # Scoring (physics-driven, not personalized)
    base_score = Column(Float, nullable=False)  # Physics-driven (0-100)
    
    # Metadata and explanation
    scoring_explanation = Column(Text, nullable=True)
    raw_data = Column(Text, nullable=True)  # JSON string of full Stormglass response
    
    # Quality indicators
    wind_quality = Column(String(20), nullable=True)  # offshore, onshore, cross, calm
    crowd_level = Column(Integer, nullable=True)  # 1-5 if available
    
    # ===== RETENTION POLICY =====
    is_persistent = Column(Boolean, default=False, nullable=False)
    # True = saved by user, never auto-delete
    # False = temporary, auto-delete when valid_at < now()
    
    # Relationships
    beach = relationship("Beach", back_populates="forecasts", foreign_keys=[beach_id])
    user_scores = relationship(
        "UserForecastScore",
        back_populates="forecast",
        cascade="all, delete-orphan"
    )
    saved_by_users = relationship(
        "SavedForecast",
        back_populates="forecast",
        cascade="all, delete-orphan"
    )
    
    # Indexes
    __table_args__ = (
        CheckConstraint('swell_height >= 0', name='ck_swell_height_positive'),
        CheckConstraint('wave_height >= 0', name='ck_wave_height_positive'),
        CheckConstraint('base_score >= 0 AND base_score <= 100', name='ck_base_score_range'),
        Index("idx_forecasts_beach_time", "beach_id", "valid_at"),  # Main query index
        Index("idx_forecasts_valid_at", "valid_at"),  # For cleanup job
        Index("idx_forecasts_source", "source"),
        Index("idx_forecasts_persistent", "is_persistent"),  # Cleanup optimization
    )
    
    def __repr__(self):
        return f"<Forecast beach_id={self.beach_id} valid_at={self.valid_at} score={self.base_score:.1f}>"
