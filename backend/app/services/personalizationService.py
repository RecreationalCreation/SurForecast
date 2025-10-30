"""
PersonalizationService: Store AI match summaries for user-forecast pairs.

Simplified design:
- The AI model layer handles all scoring and personalization logic
- This service only stores lightweight match summaries from the AI
- No complex scoring calculations in the database layer
- Just a simple cache/log of what the AI decided about each forecast

This is NOT a scoring engine - it's a decision cache.
"""

from typing import Optional
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import and_, select

from app.models import Forecast, UserProfile, UserForecastScore, User
from app.models.user_profile import SkillLevel, WindTolerance


class PersonalizationService:
    """
    Simple cache for AI match summaries.
    
    Stores lightweight evaluations from the AI model, not complex scoring calculations.
    
    Example summary:
    "Good match: 1.8m waves at 16s period, moderate wind - suitable for intermediate surfers"
    """
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def store_match_summary(
        self,
        user_id: int,
        forecast_id: int,
        summary: str
    ) -> Optional[UserForecastScore]:
        """
        Store a match summary from the AI model for this user-forecast pair.
        
        Args:
            user_id: User ID
            forecast_id: Forecast ID
            summary: Brief AI evaluation (e.g., "Good match: suitable conditions")
            
        Returns:
            UserForecastScore with stored summary, or None if user/forecast not found
        """
        
        # Verify user and forecast exist
        user = await self.session.get(User, user_id)
        forecast = await self.session.get(Forecast, forecast_id)
        
        if not user or not forecast:
            return None
        
        # Upsert summary into database
        user_score = await self._upsert_summary(
            user_id=user_id,
            forecast_id=forecast_id,
            match_summary=summary
        )
        
        return user_score
    
    async def get_match_summary(
        self,
        user_id: int,
        forecast_id: int
    ) -> Optional[UserForecastScore]:
        """
        Retrieve stored match summary for a user-forecast pair.
        
        Args:
            user_id: User ID
            forecast_id: Forecast ID
            
        Returns:
            UserForecastScore with cached summary, or None if not found
        """
        return await self._get_cached_summary(user_id, forecast_id)
    
    
    async def _get_cached_summary(self, user_id: int, forecast_id: int) -> Optional[UserForecastScore]:
        """Retrieve cached summary if exists."""
        query = select(UserForecastScore).where(
            and_(
                UserForecastScore.user_id == user_id,
                UserForecastScore.forecast_id == forecast_id
            )
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()
    
    async def _upsert_summary(
        self,
        user_id: int,
        forecast_id: int,
        match_summary: str
    ) -> UserForecastScore:
        """Create or update summary in database."""
        
        # Try to get existing
        query = select(UserForecastScore).where(
            and_(
                UserForecastScore.user_id == user_id,
                UserForecastScore.forecast_id == forecast_id
            )
        )
        result = await self.session.execute(query)
        score = result.scalar_one_or_none()
        
        if score:
            # Update existing
            score.match_summary = match_summary
            score.evaluated_at = datetime.now(timezone.utc)
        else:
            # Create new
            score = UserForecastScore(
                user_id=user_id,
                forecast_id=forecast_id,
                match_summary=match_summary,
            )
            self.session.add(score)
        
        await self.session.flush()
        return score
    
    async def invalidate_user_scores(self, user_id: int) -> None:
        """
        Invalidate all cached scores for a user (called when profile changes).
        
        Args:
            user_id: User ID
        """
        query = select(UserForecastScore).where(UserForecastScore.user_id == user_id)
        result = await self.session.execute(query)
        scores = result.scalars().all()
        
        for score in scores:
            await self.session.delete(score)
        
        await self.session.flush()
