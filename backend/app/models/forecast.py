"""
Forecast model: persisted forecast data with scoring.
"""

from datetime import datetime
from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey, Index, Text
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Forecast(BaseModel):
    """
    Persisted forecast data with personalization score.
    
    Stores:
    - Raw forecast data from Stormglass (normalized)
    - Calculated base score (physics-driven)
    - Personalization score (user profile-driven)
    - Final recommendation score
    - Forecast timestamp (when the forecast is for)
    """
    
    __tablename__ = "forecasts"
    
    beach_id = Column(Integer, ForeignKey("beaches.id", ondelete="CASCADE"), nullable=False)
    forecast_time = Column(DateTime(timezone=True), nullable=False)  # When is this forecast for?
    
    # Raw normalized data from Stormglass
    wave_height = Column(Float, nullable=False)  # meters
    wave_period = Column(Float, nullable=False)  # seconds
    wave_direction = Column(Float, nullable=False)  # degrees (0-360)
    
    wind_speed = Column(Float, nullable=False)  # m/s
    wind_direction = Column(Float, nullable=False)  # degrees (0-360)
    
    water_temperature = Column(Float, nullable=True)  # Celsius
    swell_height = Column(Float, nullable=True)  # meters (if available)
    
    # Categorization (from config thresholds)
    wave_height_category = Column(String(50), nullable=False)  # very small, small, medium, large, very large
    wave_period_category = Column(String(50), nullable=False)  # short, medium, long
    wind_speed_category = Column(String(50), nullable=False)  # weak, moderate, strong
    
    wave_alignment = Column(String(50), nullable=False)  # frontal, diagonal, lateral, offshore
    wind_alignment = Column(String(50), nullable=False)  # onshore, side-onshore, side-offshore, offshore
    
    # Scoring
    base_score = Column(Float, nullable=False)  # Physics-driven (0-100)
    personalization_factor = Column(Float, default=1.0, nullable=False)  # User profile multiplier
    final_score = Column(Float, nullable=False)  # base_score * personalization_factor
    
    # Explanation (short textual reason for scoring)
    scoring_explanation = Column(Text, nullable=True)
    
    # Raw metadata (for debugging/future use)
    raw_data = Column(Text, nullable=True)  # JSON string of full Stormglass response
    
    # Relationship
    beach = relationship("Beach", back_populates="forecasts", foreign_keys=[beach_id])
    
    # Indexes
    __table_args__ = (
        Index("idx_forecasts_beach_time", "beach_id", "forecast_time"),
        Index("idx_forecasts_forecast_time", "forecast_time"),
        Index("idx_forecasts_final_score", "final_score"),
    )
    
    def __repr__(self):
        return f"<Forecast beach_id={self.beach_id} time={self.forecast_time} score={self.final_score:.1f}>"
