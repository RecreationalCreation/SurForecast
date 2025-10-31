"""
Cleanup tasks for database maintenance.

Implementação com Supabase - Use SupabaseClient para operações.
"""

from datetime import datetime, timezone
import logging
from typing import Optional

logger = logging.getLogger(__name__)


async def cleanup_old_forecasts(supabase_client: Optional[object] = None) -> int:
    """
    Delete old forecasts where valid_at is in the past,
    except those marked as persistent (is_persistent=True).
    
    This task should be run daily via cron or task scheduler.
    
    Args:
        supabase_client: SupabaseClient instance. If None, uses mock mode for testing.
    
    Returns:
        int: Number of forecasts deleted
    
    Example:
        # Via APScheduler or Celery Beat
        from app.services.supabase_client import SupabaseClient
        await cleanup_old_forecasts(supabase_client=SupabaseClient(...))
    """
    try:
        if supabase_client is None:
            from app.services.supabase_client import SupabaseClient
            supabase_client = SupabaseClient(..., use_mock_mode=True)
        
        now = datetime.now(timezone.utc)
        
        # TODO: Implementar delete com Supabase SDK
        # Exemplo:
        # response = await supabase_client.delete_old_forecasts(valid_before=now)
        # deleted_count = response.count() if response else 0
        
        deleted_count = 0
        logger.info(f"[CLEANUP] Deleted {deleted_count} old forecasts (valid_at < {now})")
        return deleted_count
        
    except Exception as e:
        logger.error(f"[CLEANUP ERROR] Failed to cleanup forecasts: {e}")
        raise


async def cleanup_old_user_scores(supabase_client: Optional[object] = None) -> int:
    """
    Delete personalized scores older than 30 days.
    
    Scores are invalidated when UserProfile changes anyway,
    so keeping only recent scores reduces storage.
    
    Args:
        supabase_client: SupabaseClient instance
    
    Returns:
        int: Number of scores deleted
    
    Note:
        Implementação original usava app.models.user_forecast_score.UserForecastScore
        Agora deve usar SupabaseClient para acessar tabela 'user_forecast_scores'
    """
    try:
        if supabase_client is None:
            from app.services.supabase_client import SupabaseClient
            supabase_client = SupabaseClient(..., use_mock_mode=True)
        
        now = datetime.now(timezone.utc)
        thirty_days_ago = datetime.utcfromtimestamp(
            now.timestamp() - (30 * 24 * 3600)
        ).replace(tzinfo=timezone.utc)
        
        # TODO: Implementar delete com Supabase SDK
        # Exemplo:
        # response = await supabase_client.delete_old_user_scores(
        #     calculated_before=thirty_days_ago
        # )
        
        deleted_count = 0
        logger.info(f"[CLEANUP] Deleted {deleted_count} old user forecast scores (> 30 days)")
        return deleted_count
        
    except Exception as e:
        logger.error(f"[CLEANUP ERROR] Failed to cleanup user scores: {e}")
        raise
