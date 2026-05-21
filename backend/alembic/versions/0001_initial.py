"""initial schema

Revision ID: 0001_initial
Revises: 
Create Date: 2026-05-20

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "image_analysis_records",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column("device_id", sa.Text(), nullable=False),
        sa.Column("original_file_name", sa.Text(), nullable=True),
        sa.Column("file_type", sa.Text(), nullable=True),
        sa.Column("file_size", sa.BigInteger(), nullable=True),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("image_path", sa.Text(), nullable=True),
        sa.Column("thumbnail_path", sa.Text(), nullable=True),
        sa.Column("overall_score", sa.Float(), nullable=True),
        sa.Column("decision", sa.Text(), nullable=True),
        sa.Column("orb_score", sa.Float(), nullable=True),
        sa.Column("orb_details", sa.Text(), nullable=True),
        sa.Column("akaze_score", sa.Float(), nullable=True),
        sa.Column("akaze_details", sa.Text(), nullable=True),
        sa.Column("sift_score", sa.Float(), nullable=True),
        sa.Column("sift_details", sa.Text(), nullable=True),
        sa.Column("surf_score", sa.Float(), nullable=True),
        sa.Column("surf_details", sa.Text(), nullable=True),
        sa.Column("cnn_score", sa.Float(), nullable=True),
        sa.Column("cnn_details", sa.Text(), nullable=True),
        sa.Column("xception_score", sa.Float(), nullable=True),
        sa.Column("xception_details", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_image_analysis_records_device_id",
        "image_analysis_records",
        ["device_id"],
        unique=False,
    )
    op.create_index(
        "ix_image_analysis_records_created_at",
        "image_analysis_records",
        ["created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_image_analysis_records_created_at", table_name="image_analysis_records")
    op.drop_index("ix_image_analysis_records_device_id", table_name="image_analysis_records")
    op.drop_table("image_analysis_records")
