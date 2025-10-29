"""
Beach repository for beach management.
"""

from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models import Beach
from app.repositories.base import BaseRepository


class BeachRepository(BaseRepository[Beach]):
    """Repository for Beach model operations."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, Beach)
    
    async def get_by_coordinates(self, latitude: float, longitude: float) -> Optional[Beach]:
        """Get beach by exact coordinates."""
        result = await self.session.execute(
            select(Beach).where(
                (Beach.latitude == latitude) & (Beach.longitude == longitude)
            )
        )
        return result.scalar_one_or_none()
    
    async def get_by_country(self, country: str, limit: int = 100) -> List[Beach]:
        """Get all beaches in a country."""
        result = await self.session.execute(
            select(Beach).where(Beach.country == country).limit(limit)
        )
        return result.scalars().all()
    
    async def get_by_region(self, region: str, limit: int = 100) -> List[Beach]:
        """Get all beaches in a region."""
        result = await self.session.execute(
            select(Beach).where(Beach.region == region).limit(limit)
        )
        return result.scalars().all()
    
    async def get_by_external_id(self, external_id: str) -> Optional[Beach]:
        """Get beach by external ID (Nominatim or custom)."""
        result = await self.session.execute(
            select(Beach).where(Beach.external_id == external_id)
        )
        return result.scalar_one_or_none()
    
    async def search_by_name(self, name: str, limit: int = 50) -> List[Beach]:
        """Search beaches by name (partial match)."""
        search_term = f"%{name}%"
        result = await self.session.execute(
            select(Beach).where(Beach.name.ilike(search_term)).limit(limit)
        )
        return result.scalars().all()
