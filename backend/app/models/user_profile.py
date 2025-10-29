"""
UserProfile model: user preferences and surf profile.
"""

from sqlalchemy import Column, String, Integer, Float, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class UserProfile(BaseModel):
    """
    User preference and surf profile.
    
    Stores personalization data for forecast recommendations:
    - Preferred wave characteristics (size, period, type)
    - Skill level
    - Wind tolerance
    - Preferred locations (beaches)
    """
    
    __tablename__ = "user_profiles"
    
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    
    # Surf style preferences
    surf_style = Column(String(50), default="shortboard", nullable=False)  # shortboard, longboard, bodyboard, etc.
    skill_level = Column(String(50), default="intermediate", nullable=False)  # beginner, intermediate, advanced, expert
    
    # Wave preferences (numeric ranges for personalization)
    min_wave_height = Column(Float, default=0.5, nullable=False)  # meters
    max_wave_height = Column(Float, default=3.0, nullable=False)  # meters
    preferred_period = Column(String(50), default="medium", nullable=False)  # short, medium, long
    
    # Wind tolerance (degrees from shore normal)
    wind_tolerance = Column(String(50), default="moderate", nullable=False)  # weak, moderate, strong
    max_wind_speed = Column(Float, default=15.0, nullable=False)  # m/s
    
    # Additional preferences
    preferred_wave_type = Column(String(100), default="beach break", nullable=False)  # beach break, reef break, point break
    
    # Relationship
    user = relationship("User", back_populates="profile", foreign_keys=[user_id])
    
    # Index
    __table_args__ = (
        Index("idx_user_profiles_user_id", "user_id"),
    )
    
    def __repr__(self):
        return f"<UserProfile user_id={self.user_id} level={self.skill_level}>"
