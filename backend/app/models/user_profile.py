"""
UserProfile model: user preferences and surf profile.
"""

from sqlalchemy import Column, String, Integer, Float, ForeignKey, Index, Enum as SQLEnum
from sqlalchemy.orm import relationship
import enum
from app.models.base import BaseModel


# Enums for DB-level validation
class SurfStyle(enum.Enum):
    SURF = "surf"
    WINDSURF = "windsurf"
    BODYBOARD = "bodyboard"
    LONGBOARD = "longboard"
    STANDUP_PADDLE = "standup_paddle"


class SkillLevel(enum.Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class PreferredWave(enum.Enum):
    SMALL = "small"      # < 1m
    MEDIUM = "medium"    # 1-2m
    LARGE = "large"      # > 2m


class WindTolerance(enum.Enum):
    OFFSHORE_ONLY = "offshore_only"
    MODERATE = "moderate"
    ANY = "any"


class TimeOfDay(enum.Enum):
    MORNING = "morning"
    AFTERNOON = "afternoon"
    EVENING = "evening"
    ANY = "any"


class CrowdTolerance(enum.Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


class UserProfile(BaseModel):
    """
    User preference and surf profile.
    
    Stores personalization data for forecast recommendations:
    - Preferred wave characteristics (size, period, type)
    - Skill level
    - Wind tolerance
    - Time of day preference
    - Crowd tolerance
    - Water temperature preference
    """
    
    __tablename__ = "user_profiles"
    
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    
    # Main preferences (using Enums)
    surf_style = Column(SQLEnum(SurfStyle), default=SurfStyle.SURF, nullable=False)
    skill_level = Column(SQLEnum(SkillLevel), default=SkillLevel.INTERMEDIATE, nullable=False)
    preferred_wave = Column(SQLEnum(PreferredWave), default=PreferredWave.MEDIUM, nullable=False)
    wind_tolerance = Column(SQLEnum(WindTolerance), default=WindTolerance.MODERATE, nullable=False)
    
    # Numeric wave height limits (for flexibility)
    min_wave_height = Column(Float, default=0.5, nullable=False)  # meters
    max_wave_height = Column(Float, default=3.0, nullable=False)  # meters
    max_wind_speed = Column(Float, default=15.0, nullable=False)  # m/s
    
    # New preferences
    preferred_time_of_day = Column(SQLEnum(TimeOfDay), default=TimeOfDay.ANY, nullable=False)
    crowd_tolerance = Column(SQLEnum(CrowdTolerance), default=CrowdTolerance.MODERATE, nullable=False)
    preferred_wave_type = Column(String(100), default="beach break", nullable=False)  # beach/reef/point
    
    # Water temperature (optional - below this needs wetsuit)
    min_water_temperature = Column(Float, nullable=True)  # Celsius
    
    # Relationship
    user = relationship("User", back_populates="profile", foreign_keys=[user_id])
    
    # Index
    __table_args__ = (
        Index("idx_user_profiles_user_id", "user_id"),
    )
    
    def __repr__(self):
        return f"<UserProfile user_id={self.user_id} level={self.skill_level.value}>"
