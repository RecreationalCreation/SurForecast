"""
Beach model: beach location and orientation data.
"""

from sqlalchemy import Column, String, Float, Text, Index, UniqueConstraint
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Beach(BaseModel):
    """
    Beach entity with geographic and orientation data.
    
    Stores:
    - Geographic coordinates (lat, lon)
    - Beach name and metadata
    - Calculated beach facing azimuth (0-360°)
    - Country/region information (for filtering)
    
    Relationships:
    - forecasts: Historical forecasts for this beach
    - favorited_by: Users who have marked this beach as favorite
    """
    
    __tablename__ = "beaches"
    
    name = Column(String(255), nullable=False, index=True)
    country = Column(String(100), nullable=False, index=True)
    region = Column(String(100), nullable=True, index=True)
    
    # Geographic coordinates
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    
    # Orientation: beach-facing azimuth (0-360°, where 0=North, 90=East, etc.)
    # Calculated from coastline geometry via BeachOrientationService
    beach_facing_azimuth = Column(Float, nullable=True)  # degrees from North
    
    # Metadata
    description = Column(Text, nullable=True)
    external_id = Column(String(100), nullable=True, index=True)  # Nominatim or custom ID
    
    # Relationships
    forecasts = relationship(
        "Forecast",
        back_populates="beach",
        cascade="all, delete-orphan",
    )
    
    favorited_by = relationship(
        "FavoriteBeach",
        back_populates="beach",
        cascade="all, delete-orphan",
    )
    
    # Constraints
    __table_args__ = (
        UniqueConstraint("latitude", "longitude", name="uq_beaches_coords"),
        Index("idx_beaches_name", "name"),
        Index("idx_beaches_country", "country"),
        Index("idx_beaches_region", "region"),
        Index("idx_beaches_coords", "latitude", "longitude"),
    )
    
    def __repr__(self):
        return f"<Beach {self.name} ({self.latitude:.4f}, {self.longitude:.4f})>"
