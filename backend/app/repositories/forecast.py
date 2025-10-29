"""
Forecast repository for forecast data management.
"""

from typing import Optional, List
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_, desc

from app.models import Forecast
from app.repositories.base import BaseRepository


class ForecastRepository(BaseRepository[Forecast]):
    """Repository for Forecast model operations."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, Forecast)
    
    async def get_latest_by_beach(self, beach_id: int, limit: int = 24) -> List[Forecast]:
        """Get latest forecasts for a beach."""
        result = await self.session.execute(
            select(Forecast)
            .where(Forecast.beach_id == beach_id)
            .order_by(desc(Forecast.forecast_time))
            .limit(limit)
        )
        return result.scalars().all()
    
    async def get_by_time_range(
        self,
        beach_id: int,
        start_time: datetime,
        end_time: datetime,
    ) -> List[Forecast]:
        """Get forecasts for a beach within time range."""
        result = await self.session.execute(
            select(Forecast).where(
                and_(
                    Forecast.beach_id == beach_id,
                    Forecast.forecast_time >= start_time,
                    Forecast.forecast_time <= end_time,
                )
            )
        )
        return result.scalars().all()
    
    async def get_best_conditions(
        self,
        beach_id: int,
        days: int = 7,
        limit: int = 10,
    ) -> List[Forecast]:
        """Get top forecasts sorted by final score."""
        result = await self.session.execute(
            select(Forecast)
            .where(Forecast.beach_id == beach_id)
            .order_by(desc(Forecast.final_score))
            .limit(limit)
        )
        return result.scalars().all()
    
    async def get_by_score_range(
        self,
        beach_id: int,
        min_score: float = 0.0,
        max_score: float = 100.0,
        limit: int = 50,
    ) -> List[Forecast]:
        """Get forecasts within score range."""
        result = await self.session.execute(
            select(Forecast)
            .where(
                and_(
                    Forecast.beach_id == beach_id,
                    Forecast.final_score >= min_score,
                    Forecast.final_score <= max_score,
                )
            )
            .order_by(desc(Forecast.final_score))
            .limit(limit)
        )
        return result.scalars().all()
