"""
Cleanup tasks for database maintenance.
"""

from datetime import datetime, timezone
from sqlalchemy import and_
from app.models.forecast import Forecast
from app.database import SessionLocal
import logging

logger = logging.getLogger(__name__)


async def cleanup_old_forecasts():
    """
    Delete old forecasts where valid_at is in the past,
    except those marked as persistent (is_persistent=True).
    
    This task should be run daily via cron or Celery Beat.
    
    Returns:
        int: Number of forecasts deleted
    
    Example:
        # Via Celery Beat (scheduled)
        celery_app.conf.beat_schedule = {
            'cleanup-forecasts-daily': {
                'task': 'app.celery_app.cleanup_forecasts_task',
                'schedule': crontab(hour=3, minute=0),  # 3am daily
            },
        }
    """
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        
        # Query forecasts to delete
        query = db.query(Forecast).filter(
            and_(
                Forecast.valid_at < now,
                Forecast.is_persistent == False
            )
        )
        
        deleted_count = query.delete(synchronize_session=False)
        db.commit()
        
        logger.info(f"[CLEANUP] Deleted {deleted_count} old forecasts (valid_at < {now})")
        return deleted_count
        
    except Exception as e:
        db.rollback()
        logger.error(f"[CLEANUP ERROR] Failed to cleanup forecasts: {e}")
        raise
    finally:
        db.close()


def cleanup_old_forecasts_sync():
    """
    Synchronous wrapper for cleanup_old_forecasts.
    
    Use this if you're not using async/Celery.
    
    Returns:
        int: Number of forecasts deleted
    """
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        
        query = db.query(Forecast).filter(
            and_(
                Forecast.valid_at < now,
                Forecast.is_persistent == False
            )
        )
        
        deleted_count = query.delete(synchronize_session=False)
        db.commit()
        
        logger.info(f"[CLEANUP] Deleted {deleted_count} old forecasts (valid_at < {now})")
        return deleted_count
        
    except Exception as e:
        db.rollback()
        logger.error(f"[CLEANUP ERROR] Failed to cleanup forecasts: {e}")
        raise
    finally:
        db.close()


async def cleanup_old_user_scores():
    """
    Delete personalized scores older than 30 days.
    
    Scores are invalidated when UserProfile changes anyway,
    so keeping only recent scores reduces storage.
    
    Returns:
        int: Number of scores deleted
    """
    from app.models.user_forecast_score import UserForecastScore
    
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        thirty_days_ago = datetime.utcfromtimestamp(
            now.timestamp() - (30 * 24 * 3600)
        ).replace(tzinfo=timezone.utc)
        
        deleted_count = db.query(UserForecastScore).filter(
            UserForecastScore.calculated_at < thirty_days_ago
        ).delete(synchronize_session=False)
        
        db.commit()
        
        logger.info(f"[CLEANUP] Deleted {deleted_count} old user forecast scores (> 30 days)")
        return deleted_count
        
    except Exception as e:
        db.rollback()
        logger.error(f"[CLEANUP ERROR] Failed to cleanup user scores: {e}")
        raise
    finally:
        db.close()
