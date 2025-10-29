"""
FavoriteBeach repository: CRUD operations for user's favorite beaches.
"""

from typing import List, Optional
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models import FavoriteBeach, Beach
from app.repositories.base import BaseRepository


class FavoriteBeachRepository(BaseRepository[FavoriteBeach]):
    """Repository for FavoriteBeach CRUD operations."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(session, FavoriteBeach)
    
    async def add_favorite(
        self,
        user_id: int,
        beach_id: int,
        notification_enabled: bool = False,
        notification_threshold: int = 80
    ) -> FavoriteBeach:
        """
        Add a beach to user's favorites.
        
        Args:
            user_id: User ID
            beach_id: Beach ID
            notification_enabled: Enable notifications for this beach
            notification_threshold: Min score to trigger notification (0-100)
            
        Returns:
            Created FavoriteBeach
            
        Raises:
            IntegrityError if already favorited
        """
        
        favorite = FavoriteBeach(
            user_id=user_id,
            beach_id=beach_id,
            notification_enabled=notification_enabled,
            notification_threshold=max(0, min(100, notification_threshold))
        )
        
        self.session.add(favorite)
        await self.session.flush()
        
        return favorite
    
    async def remove_favorite(self, user_id: int, beach_id: int) -> bool:
        """
        Remove beach from user's favorites.
        
        Args:
            user_id: User ID
            beach_id: Beach ID
            
        Returns:
            True if removed, False if not found
        """
        
        query = select(FavoriteBeach).where(
            and_(
                FavoriteBeach.user_id == user_id,
                FavoriteBeach.beach_id == beach_id
            )
        )
        
        result = await self.session.execute(query)
        favorite = result.scalar_one_or_none()
        
        if favorite:
            await self.session.delete(favorite)
            await self.session.flush()
            return True
        
        return False
    
    async def get_user_favorites(
        self,
        user_id: int,
        limit: int = 50,
        offset: int = 0
    ) -> List[FavoriteBeach]:
        """
        Get all favorite beaches for a user.
        
        Args:
            user_id: User ID
            limit: Max results
            offset: Pagination offset
            
        Returns:
            List of FavoriteBeach with related Beach data
        """
        
        query = select(FavoriteBeach).where(
            FavoriteBeach.user_id == user_id
        ).options(
            joinedload(FavoriteBeach.beach),
            joinedload(FavoriteBeach.user)
        ).order_by(
            FavoriteBeach.added_at.desc()
        ).limit(limit).offset(offset)
        
        result = await self.session.execute(query)
        return result.scalars().unique().all()
    
    async def is_favorite(self, user_id: int, beach_id: int) -> bool:
        """Check if a beach is favorited by user."""
        
        query = select(FavoriteBeach).where(
            and_(
                FavoriteBeach.user_id == user_id,
                FavoriteBeach.beach_id == beach_id
            )
        )
        
        result = await self.session.execute(query)
        return result.scalar_one_or_none() is not None
    
    async def get_favorite_detail(
        self,
        user_id: int,
        beach_id: int
    ) -> Optional[FavoriteBeach]:
        """Get favorite beach details (notifications, etc)."""
        
        query = select(FavoriteBeach).where(
            and_(
                FavoriteBeach.user_id == user_id,
                FavoriteBeach.beach_id == beach_id
            )
        ).options(
            joinedload(FavoriteBeach.beach),
            joinedload(FavoriteBeach.user)
        )
        
        result = await self.session.execute(query)
        return result.scalar_one_or_none()
    
    async def update_notifications(
        self,
        user_id: int,
        beach_id: int,
        notification_enabled: bool,
        notification_threshold: Optional[int] = None
    ) -> Optional[FavoriteBeach]:
        """Update notification settings for a favorite beach."""
        
        favorite = await self.get_favorite_detail(user_id, beach_id)
        
        if favorite:
            favorite.notification_enabled = notification_enabled
            if notification_threshold is not None:
                favorite.notification_threshold = max(0, min(100, notification_threshold))
            await self.session.flush()
        
        return favorite
    
    async def get_notification_enabled_favorites(
        self,
        user_id: int
    ) -> List[FavoriteBeach]:
        """Get all favorites with notifications enabled for user."""
        
        query = select(FavoriteBeach).where(
            and_(
                FavoriteBeach.user_id == user_id,
                FavoriteBeach.notification_enabled == True
            )
        ).options(
            joinedload(FavoriteBeach.beach)
        ).order_by(
            FavoriteBeach.notification_threshold.desc()
        )
        
        result = await self.session.execute(query)
        return result.scalars().unique().all()
    
    async def count_user_favorites(self, user_id: int) -> int:
        """Count total favorite beaches for a user."""
        
        query = select(FavoriteBeach).where(
            FavoriteBeach.user_id == user_id
        )
        result = await self.session.execute(query)
        return len(result.scalars().all())
    
    async def get_beaches_favorited_by_many(
        self,
        min_favorites: int = 10,
        limit: int = 20
    ) -> List[Beach]:
        """
        Get beaches favorited by many users (for recommendations).
        
        Args:
            min_favorites: Minimum number of users who favorited
            limit: Max results
            
        Returns:
            List of popular Beach objects
        """
        
        from sqlalchemy import func
        
        # Subquery: count favorites per beach
        query = select(
            Beach
        ).select_from(Beach).join(FavoriteBeach).group_by(
            Beach.id
        ).having(
            func.count(FavoriteBeach.id) >= min_favorites
        ).order_by(
            func.count(FavoriteBeach.id).desc()
        ).limit(limit)
        
        result = await self.session.execute(query)
        return result.scalars().all()
