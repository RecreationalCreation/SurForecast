"""
Tasks package for SurfForecast.
"""

from app.tasks.cleanup_forecasts import (
    cleanup_old_forecasts,
    cleanup_old_forecasts_sync,
    cleanup_old_user_scores,
)

__all__ = [
    "cleanup_old_forecasts",
    "cleanup_old_forecasts_sync",
    "cleanup_old_user_scores",
]
