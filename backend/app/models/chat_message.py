"""
ChatMessage model: conversation history with context.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, Text, ForeignKey, DateTime, Index, JSON
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class ChatMessage(BaseModel):
    """
    Conversation message with context metadata.
    
    Stores chat interactions between users and the system, including:
    - User message and system response
    - Beach and forecast context
    - Response latency metrics
    
    Enables:
    - Conversation history retrieval
    - Context-aware responses
    - Analytics on common questions
    """
    
    __tablename__ = "chat_messages"
    
    # Foreign Key
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # Message content
    message = Column(Text, nullable=False)  # User question
    response = Column(Text, nullable=False)  # System response
    
    # Context references
    beach_id = Column(Integer, ForeignKey("beaches.id", ondelete="SET NULL"), nullable=True)
    
    # Array of forecast IDs used for this response
    # JSON format: [123, 456, 789]
    # Using JSON (not JSONB) for SQLite compatibility; PostgreSQL will use JSONB
    forecast_ids = Column(JSON, nullable=True)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    response_time_ms = Column(Integer, nullable=True)  # Response latency for analytics
    
    # Relationships
    user = relationship("User", back_populates="chat_history")
    beach = relationship("Beach")
    
    # Indexes
    __table_args__ = (
        Index("idx_chat_messages_user_time", "user_id", "created_at"),
    )
    
    def __repr__(self):
        return f"<ChatMessage user_id={self.user_id} at={self.created_at}>"
