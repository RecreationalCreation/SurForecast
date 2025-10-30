"""
UserProfile model: user preferences and surf profile.
"""

from sqlalchemy import Column, String, Integer, Float, ForeignKey, Index, Enum as SQLEnum
from sqlalchemy.orm import relationship
import enum
from app.models.base import BaseModel


# Enums for DB-level validation
class SkillLevel(enum.Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class WindTolerance(enum.Enum):
    LOW = "low"  # Prefers less wind (para esportes que necessitam pouco vento)
    MODERATE = "moderate"  # Tolerância média
    HIGH = "high"  # Prefers more wind (para esportes com muito vento)


class UserProfile(BaseModel):
    """
    User preference and surf profile (simplified).
    
    Stores minimal personalization data for forecast recommendations:
    - Skill level (beginner, intermediate, advanced, expert)
    - Wave size tolerance (min/max range in meters)
    - Wind tolerance (low, moderate, high) - distinguishes users who prefer less/more wind
    - Special instructions (optional text field, max ~500 words)
    
    These fields are used by the AI model to filter and score forecasts
    according to user preferences and conditions.
    """
    
    __tablename__ = "user_profiles"
    
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    
    # Main preferences
    skill_level = Column(SQLEnum(SkillLevel), default=SkillLevel.INTERMEDIATE, nullable=False)
    
    # Wave size tolerance (user-defined range in meters)
    wave_size_min = Column(Float, default=0.5, nullable=False)  # meters
    wave_size_max = Column(Float, default=3.0, nullable=False)  # meters
    
    # Wind tolerance (distinguishes users by wind preference for their sport)
    wind_tolerance = Column(SQLEnum(WindTolerance), default=WindTolerance.MODERATE, nullable=False)
    
    # Special instructions (optional, for additional filtering criteria)
    # Max ~500 words as per spec
    special_instructions = Column(String(2000), nullable=True)
    
    # Relationship
    user = relationship("User", back_populates="profile", foreign_keys=[user_id])
    
    # Index
    __table_args__ = (
        Index("idx_user_profiles_user_id", "user_id"),
    )
    
    def __repr__(self):
        return f"<UserProfile user_id={self.user_id} level={self.skill_level.value}>"
