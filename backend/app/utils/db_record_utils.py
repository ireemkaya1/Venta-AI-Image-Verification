"""Safe persistence helpers for :class:`ImageAnalysisRecord`."""

from __future__ import annotations

import logging
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from ..database import engine
from ..models import ImageAnalysisRecord


logger = logging.getLogger(__name__)

# Columns that may be missing on older DB volumes; added idempotently at startup.
_SELF_HEAL_COLUMNS: tuple[tuple[str, str], ...] = (
    ("lstm_score", "DOUBLE PRECISION"),
    ("lstm_details", "TEXT"),
    ("xception_score", "DOUBLE PRECISION"),
    ("xception_details", "TEXT"),
)


def ensure_analysis_record_columns() -> None:
    """Ensure optional/back-compat columns exist (idempotent DDL)."""
    try:
        with engine.begin() as conn:
            for column_name, column_type in _SELF_HEAL_COLUMNS:
                conn.execute(
                    text(
                        f"ALTER TABLE image_analysis_records "
                        f"ADD COLUMN IF NOT EXISTS {column_name} {column_type}"
                    )
                )
        logger.info("Analysis record schema self-heal completed.")
    except Exception:
        logger.exception("Analysis record schema self-heal failed.")


def coerce_db_value(value: Any) -> Any:
    """Coerce ORM field values to DB-safe Python primitives."""
    if value is None:
        return None
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, datetime):
        return value
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and not isinstance(value, bool):
        return int(value)
    if isinstance(value, float):
        return float(value)
    if isinstance(value, str):
        return value
    # numpy scalar / numpy integer / numpy floating
    if hasattr(value, "item") and callable(value.item):
        try:
            return coerce_db_value(value.item())
        except (TypeError, ValueError):
            pass
    try:
        if isinstance(value, (int, float)):
            return value
    except TypeError:
        pass
    return str(value)


def record_to_safe_column_dict(record: ImageAnalysisRecord) -> dict[str, Any]:
    """Build an insert dict containing only known ORM columns with coerced values."""
    allowed = {c.key for c in ImageAnalysisRecord.__table__.columns}
    data: dict[str, Any] = {}
    for column in allowed:
        if column == "created_at":
            # Let the DB server default populate created_at on insert.
            continue
        raw = getattr(record, column, None)
        data[column] = coerce_db_value(raw)
    return data


def safe_persist_analysis_record(db: Session, record: ImageAnalysisRecord) -> bool:
    """Persist *record* without raising. Returns True on success."""
    ensure_analysis_record_columns()
    payload = record_to_safe_column_dict(record)
    try:
        db.add(ImageAnalysisRecord(**payload))
        db.commit()
        db.refresh(record)
        return True
    except Exception as exc:
        db.rollback()
        logger.exception(
            "Failed to save analysis record",
            extra={
                "analysis_id": payload.get("id"),
                "device_id": payload.get("device_id"),
                "file": payload.get("original_file_name"),
                "error": str(exc),
            },
        )
        return False
