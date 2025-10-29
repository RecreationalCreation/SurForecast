"""
SavedForecast repository: CRUD operations for user-saved forecasts.
"""

from typing import List, Optional
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models import SavedForecast, Forecast
from app.repositories.base import BaseRepository


class SavedForecastRepository(BaseRepository[SavedForecast]):
    """Repository for SavedForecast CRUD operations."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, SavedForecast)
    
    async def create_saved_forecast(
        self,
        user_id: int,
        forecast_id: int,
        notes: Optional[str] = None
    ) -> SavedForecast:
        """
        Save a forecast for a user.
        
        Side effects:
        - Sets parent Forecast.is_persistent = True
        
        Args:
            user_id: User ID
            forecast_id: Forecast ID
            notes: Optional user notes
            
        Returns:
            Created SavedForecast
            
        Raises:
            IntegrityError if (user_id, forecast_id) already exists
        """
        
        # Create SavedForecast
        saved = SavedForecast(
            user_id=user_id,
            forecast_id=forecast_id,
            notes=notes
        )
        
        # Mark parent forecast as persistent
        forecast = await self.session.get(Forecast, forecast_id)
        if forecast:
            forecast.is_persistent = True
        
        self.session.add(saved)
        await self.session.flush()
        
        return saved
    
    async def get_user_saved_forecasts(
        self,
        user_id: int,
        limit: int = 50,
        offset: int = 0
    ) -> List[SavedForecast]:
        """
        Get all forecasts saved by a user.
        
        Args:
            user_id: User ID
            limit: Max results
            offset: Pagination offset
            
        Returns:
            List of SavedForecast with related Forecast data
        """
        
        query = select(SavedForecast).where(
            SavedForecast.user_id == user_id
        ).options(
            joinedload(SavedForecast.forecast),
            joinedload(SavedForecast.user)
        ).order_by(
            SavedForecast.saved_at.desc()
        ).limit(limit).offset(offset)
        
        result = await self.session.execute(query)
        return result.scalars().unique().all()
    
    async def get_saved_forecast(self, saved_forecast_id: int) -> Optional[SavedForecast]:
        """Get a specific saved forecast with related data."""
        
        query = select(SavedForecast).where(
            SavedForecast.id == saved_forecast_id
        ).options(
            joinedload(SavedForecast.forecast),
            joinedload(SavedForecast.user)
        )
        
        result = await self.session.execute(query)
        return result.scalar_one_or_none()
    
    async def update_notes(
        self,
        saved_forecast_id: int,
        notes: str
    ) -> Optional[SavedForecast]:
        """Update user notes on a saved forecast."""
        
        saved = await self.session.get(SavedForecast, saved_forecast_id)
        if saved:
            saved.notes = notes
            await self.session.flush()
        
        return saved
    
    async def delete_saved_forecast(self, saved_forecast_id: int) -> bool:
        """
        Delete a saved forecast.
        
        Note: Does NOT delete parent Forecast - sets is_persistent=False
        only if no other SavedForecast references it.
        
        Args:
            saved_forecast_id: SavedForecast ID
            
        Returns:
            True if deleted, False if not found
        """
        
        saved = await self.session.get(SavedForecast, saved_forecast_id)
        if not saved:
            return False
        
        forecast_id = saved.forecast_id
        await self.session.delete(saved)
        await self.session.flush()
        
        # Check if forecast still has other SavedForecast refs
        query = select(SavedForecast).where(
            SavedForecast.forecast_id == forecast_id
        )
        result = await self.session.execute(query)
        remaining = result.scalars().first()
        
        # If no more saved refs, mark as non-persistent
        if not remaining:
            forecast = await self.session.get(Forecast, forecast_id)
            if forecast:
                forecast.is_persistent = False
        
        return True
    
    async def count_user_saves(self, user_id: int) -> int:
        """Count total saved forecasts for a user."""
        
        query = select(SavedForecast).where(
            SavedForecast.user_id == user_id
        )
        result = await self.session.execute(query)
        return len(result.scalars().all())
