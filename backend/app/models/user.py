"""
User model: core user entity.
"""

from sqlalchemy import Column, String, Boolean, Index
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class User(BaseModel):
    """
    User entity.
    
    Stores basic user information and links to:
    - UserProfile (preferences)
    - UserForecastScore (personalized scores)
    - SavedForecast (saved forecasts)
    - FavoriteBeach (favorite locations)
    - ChatMessage (conversation history)
    """
    
    __tablename__ = "users"
    
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Relationships
    profile = relationship(
        "UserProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    
    forecast_scores = relationship(
        "UserForecastScore",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    
    saved_forecasts = relationship(
        "SavedForecast",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    
    favorite_beaches = relationship(
        "FavoriteBeach",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    
    chat_history = relationship(
        "ChatMessage",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    
    # Index
    __table_args__ = (
        Index("idx_users_email", "email"),
        Index("idx_users_username", "username"),
    )
    
    def __repr__(self):
        return f"<User {self.username} ({self.email})>"
