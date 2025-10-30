"""
Forecast model: persisted forecast data with scoring.
"""

from datetime import datetime
from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey, Index, CheckConstraint, Boolean
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Forecast(BaseModel):
    """
    Persisted forecast data from Stormglass API.
    
    Stores only raw forecast data from external sources (no scoring logic).
    Scoring and personalization are handled by the AI model layer.
    
    Retention Policy:
    - Forecasts for dates in the past are automatically deleted daily (unless is_persistent=True)
    - Saved forecasts (by users) are marked as persistent and never auto-deleted
    
    Fields:
    - Physical measurements: wave_height, wave_period, swell_* data, wind_speed, wind_direction, temperatures
    - Metadata: source, valid_at (when forecast is valid), forecast_time (when generated), is_persistent
    """
    
    __tablename__ = "forecasts"
    
    beach_id = Column(Integer, ForeignKey("beaches.id", ondelete="CASCADE"), nullable=False)
    
    # Temporal fields
    valid_at = Column(DateTime(timezone=True), nullable=False)  # When is this forecast valid
    forecast_time = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)  # When generated
    
    # Source for traceability
    source = Column(String(100), default="stormglass", nullable=False)
    
    # Raw normalized data from Stormglass (all numeric, no categorization)
    swell_height = Column(Float, nullable=True)  # meters
    swell_period = Column(Float, nullable=True)   # seconds
    swell_direction = Column(Float, nullable=True)  # degrees (0-360)
    
    wave_height = Column(Float, nullable=False)  # meters
    wave_period = Column(Float, nullable=False)  # seconds
    wave_direction = Column(Float, nullable=False)  # degrees (0-360)
    
    wind_speed = Column(Float, nullable=False)  # m/s
    wind_direction = Column(Float, nullable=False)  # degrees (0-360)
    
    water_temperature = Column(Float, nullable=True)  # Celsius
    air_temperature = Column(Float, nullable=True)  # Celsius
    
    # ===== RETENTION POLICY =====
    is_persistent = Column(Boolean, default=False, nullable=False)
    # True = saved by user, never auto-delete
    # False = temporary, auto-delete when valid_at < now()
    
    # Relationships
    beach = relationship("Beach", back_populates="forecasts", foreign_keys=[beach_id])
    saved_by_users = relationship(
        "SavedForecast",
        back_populates="forecast",
        cascade="all, delete-orphan"
    )
    forecast_scores = relationship(
        "UserForecastScore",
        back_populates="forecast",
        cascade="all, delete-orphan"
    )
    
    # Indexes
    __table_args__ = (
        CheckConstraint('swell_height IS NULL OR swell_height >= 0', name='ck_swell_height_positive'),
        CheckConstraint('wave_height >= 0', name='ck_wave_height_positive'),
        Index("idx_forecasts_beach_time", "beach_id", "valid_at"),  # Main query index
        Index("idx_forecasts_valid_at", "valid_at"),  # For cleanup job
        Index("idx_forecasts_source", "source"),
        Index("idx_forecasts_persistent", "is_persistent"),  # Cleanup optimization
    )
    
    def __repr__(self):
        return f"<Forecast beach_id={self.beach_id} valid_at={self.valid_at}>"
