"""
FavoriteBeach model: user-favorite beach mapping with notifications.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, ForeignKey, DateTime, Boolean, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class FavoriteBeach(BaseModel):
    """
    Many-to-many relationship between users and beaches.
    
    Allows users to maintain a list of favorite beaches and
    optionally receive notifications when surf conditions exceed a threshold.
    
    Stores:
    - User and beach references
    - Notification preferences
    """
    
    __tablename__ = "favorite_beaches"
    
    # Foreign Keys
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    beach_id = Column(Integer, ForeignKey("beaches.id", ondelete="CASCADE"), nullable=False)
    
    # Metadata
    added_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    
    # Notification preferences
    notification_enabled = Column(Boolean, default=False, nullable=False)
    # True = send alert when personalized_score exceeds threshold
    
    notification_threshold = Column(Integer, default=80, nullable=False)
    # Minimum personalized score to trigger notification (0-100)
    
    # Relationships
    user = relationship("User", back_populates="favorite_beaches")
    beach = relationship("Beach", back_populates="favorited_by")
    
    # Constraints
    __table_args__ = (
        UniqueConstraint("user_id", "beach_id", name="uq_user_beach_favorite"),
        Index("idx_favorite_beaches_user", "user_id"),
        Index("idx_favorite_beaches_notifications", "notification_enabled", "notification_threshold"),
    )
    
    def __repr__(self):
        return f"<FavoriteBeach user_id={self.user_id} beach_id={self.beach_id}>"
