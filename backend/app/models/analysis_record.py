"""SQLAlchemy ORM model for an image analysis record."""

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base


def _new_uuid() -> str:
    return str(uuid.uuid4())


class ImageAnalysisRecord(Base):
    """Persisted result of a single image forgery analysis."""

    __tablename__ = "image_analysis_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    device_id: Mapped[str] = mapped_column(Text, nullable=False, index=True)

    original_file_name: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    file_type: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    file_size: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    width: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    height: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    image_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    thumbnail_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    overall_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    decision: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    orb_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    orb_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    akaze_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    akaze_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sift_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    sift_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    surf_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    surf_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cnn_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cnn_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    lstm_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    lstm_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    xception_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    xception_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
