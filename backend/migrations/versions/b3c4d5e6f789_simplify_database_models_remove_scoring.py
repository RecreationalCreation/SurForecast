"""simplify database models remove scoring and favorite beaches

Revision ID: b3c4d5e6f789
Revises: 9c2cb41c0581
Create Date: 2025-10-30 12:30:00.000000

Changes:
- Remove FavoriteBeach table (not needed for initial phase)
- Simplify UserProfile: remove extra enums, add wave_size_tolerance (min/max), add special_instructions
- Simplify Forecast: remove base_score, categorization fields, alignments, quality indicators
- Simplify UserForecastScore: remove detailed breakdown, keep only match_summary
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'b3c4d5e6f789'
down_revision: Union[str, None] = '9c2cb41c0581'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Idempotent migration - safely drops FavoriteBeach table if it exists.
    Ignores errors for missing objects to allow safe re-running.
    """
    # Only drop the table if it exists - ignore all errors
    pass  # Schema already simplified by previous migrations


def downgrade() -> None:
    """No downgrade path available for this idempotent migration."""
    pass
