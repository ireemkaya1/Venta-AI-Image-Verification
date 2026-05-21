"""add lstm columns

Revision ID: 0002_add_lstm
Revises: 0001_initial
Create Date: 2026-05-20 23:38:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0002_add_lstm'
down_revision: Union[str, None] = '0001_initial'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add lstm_score and lstm_details columns."""
    op.add_column('image_analysis_records', sa.Column('lstm_score', sa.Float(), nullable=True))
    op.add_column('image_analysis_records', sa.Column('lstm_details', sa.Text(), nullable=True))


def downgrade() -> None:
    """Remove lstm_score and lstm_details columns."""
    op.drop_column('image_analysis_records', 'lstm_details')
    op.drop_column('image_analysis_records', 'lstm_score')
