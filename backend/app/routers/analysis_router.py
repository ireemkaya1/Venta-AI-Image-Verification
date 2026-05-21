"""HTTP endpoints for the forgery-analysis feature."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..config import Settings, get_settings
from ..database import get_db
from ..models import ImageAnalysisRecord
from ..schemas import (
    AlgorithmName,
    AlgorithmResultDTO,
    AlgorithmStatus,
    DeleteResponse,
    ForgeryDecision,
    HistoryRecordDTO,
    ImageAnalysisResponse,
    ImageMetadataDTO,
)
from ..services.ai_analysis_service import AIAnalysisService, get_ai_analysis_service
from ..services.feature_analysis_service import (
    FeatureAnalysisService,
    get_feature_analysis_service,
)
from ..services.image_storage_service import (
    ImageStorageService,
    get_image_storage_service,
)
from ..services.metadata_service import MetadataService, get_metadata_service
from ..services.score_service import ScoreService, get_score_service
from ..utils.db_record_utils import coerce_db_value, safe_persist_analysis_record
from ..utils.image_utils import (
    get_extension,
    is_allowed_extension,
    sanitize_file_name,
)


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/analysis", tags=["analysis"])


def _settings_dep() -> Settings:
    return get_settings()


def _storage_dep(settings: Settings = Depends(_settings_dep)) -> ImageStorageService:
    return get_image_storage_service(settings)


def _metadata_dep() -> MetadataService:
    return get_metadata_service()


def _feature_dep() -> FeatureAnalysisService:
    return get_feature_analysis_service()


def _ai_dep(settings: Settings = Depends(_settings_dep)) -> AIAnalysisService:
    return get_ai_analysis_service()


def _score_dep() -> ScoreService:
    return get_score_service()


def _public_base_url(request: Request, settings: Settings) -> str:
    if settings.public_base_url:
        return settings.public_base_url.rstrip("/")
    return str(request.base_url).rstrip("/")


def _result_lookup(results: List[AlgorithmResultDTO], name: AlgorithmName):
    for item in results:
        if item.name == name.value:
            return item
    return None


def _build_response(
    *,
    record: ImageAnalysisRecord,
    metadata: ImageMetadataDTO,
    algorithms: List[AlgorithmResultDTO],
    settings: Settings,
    base_url: str,
) -> ImageAnalysisResponse:
    return ImageAnalysisResponse(
        id=record.id,
        device_id=record.device_id,
        metadata=metadata,
        overall_score=float(record.overall_score or 0.0),
        decision=ForgeryDecision(record.decision) if record.decision else ForgeryDecision.AUTHENTIC,
        disclaimer=settings.disclaimer,
        algorithms=algorithms,
        thumbnail_url=ImageStorageService.public_url(base_url, record.thumbnail_path),
        image_url=ImageStorageService.public_url(base_url, record.image_path),
        created_at=record.created_at,
    )


def _algorithms_from_record(record: ImageAnalysisRecord, settings: Settings) -> List[AlgorithmResultDTO]:
    def _resolve(score, details, fallback_unavailable: str) -> AlgorithmResultDTO:
        if score is None and not details:
            return AlgorithmResultDTO(
                name=name,
                status=AlgorithmStatus.UNAVAILABLE,
                score=None,
                details=fallback_unavailable,
            )
        if score is None:
            return AlgorithmResultDTO(
                name=name,
                status=AlgorithmStatus.UNAVAILABLE,
                score=None,
                details=details or fallback_unavailable,
            )
        # Check if this is a fallback result (e.g., KAZE used instead of SURF)
        if details and "fallback" in details.lower():
            return AlgorithmResultDTO(
                name=name,
                status=AlgorithmStatus.FALLBACK,
                score=float(score),
                details=details,
            )
        return AlgorithmResultDTO(
            name=name,
            status=AlgorithmStatus.COMPLETED,
            score=float(score),
            details=details,
        )

    output: List[AlgorithmResultDTO] = []
    pairs = [
        (AlgorithmName.ORB, record.orb_score, record.orb_details, "ORB result is unavailable."),
        (AlgorithmName.AKAZE, record.akaze_score, record.akaze_details, "AKAZE result is unavailable."),
        (AlgorithmName.SIFT, record.sift_score, record.sift_details, "SIFT result is unavailable."),
        (AlgorithmName.SURF, record.surf_score, record.surf_details, "SURF is not available in this OpenCV build."),
        (AlgorithmName.CNN, record.cnn_score, record.cnn_details, "CNN model file was not found."),
        (AlgorithmName.LSTM, record.lstm_score, record.lstm_details, "LSTM model file was not found."),
    ]
    for name, score, details, fallback in pairs:
        output.append(_resolve(score, details, fallback))
    return output


def _normalize_algorithm_name(name) -> str:
    """Return the canonical algorithm name string regardless of enum/str input."""
    if isinstance(name, AlgorithmName):
        return name.value
    return str(name)


def _coerce_score(value) -> float | None:
    """Convert numpy / numeric scores to plain Python floats for SQLAlchemy."""
    coerced = coerce_db_value(value)
    if coerced is None:
        return None
    try:
        return float(coerced)
    except (TypeError, ValueError):
        return None


def _save_algorithm_fields(record: ImageAnalysisRecord, results: List[AlgorithmResultDTO]) -> None:
    """Write algorithm score/details into the columns that exist on the ORM model."""
    mapping = {
        AlgorithmName.ORB.value: ("orb_score", "orb_details"),
        AlgorithmName.AKAZE.value: ("akaze_score", "akaze_details"),
        AlgorithmName.SIFT.value: ("sift_score", "sift_details"),
        AlgorithmName.SURF.value: ("surf_score", "surf_details"),
        AlgorithmName.CNN.value: ("cnn_score", "cnn_details"),
        AlgorithmName.LSTM.value: ("lstm_score", "lstm_details"),
    }
    model_columns = {c.key for c in ImageAnalysisRecord.__table__.columns}

    for item in results:
        algo_name = _normalize_algorithm_name(item.name)
        slot = mapping.get(algo_name)
        if not slot:
            logger.debug("Skipping unknown algorithm %r — no DB column mapping.", algo_name)
            continue
        score_field, details_field = slot
        if score_field not in model_columns or details_field not in model_columns:
            logger.warning(
                "Algorithm %s has no DB columns (%s, %s) — skipping.",
                algo_name,
                score_field,
                details_field,
            )
            continue
        setattr(record, score_field, _coerce_score(item.score))
        setattr(record, details_field, item.details)


@router.post("/upload", response_model=ImageAnalysisResponse)
async def upload_image(
    request: Request,
    file: UploadFile = File(...),
    device_id: str = Form(...),
    settings: Settings = Depends(_settings_dep),
    storage: ImageStorageService = Depends(_storage_dep),
    metadata_service: MetadataService = Depends(_metadata_dep),
    feature_service: FeatureAnalysisService = Depends(_feature_dep),
    ai_service: AIAnalysisService = Depends(_ai_dep),
    score_service: ScoreService = Depends(_score_dep),
    db: Session = Depends(get_db),
):
    """Upload an image, run the analysis pipeline and persist the result."""

    device_id = (device_id or "").strip()
    if not device_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="device_id is required.",
        )

    safe_name = sanitize_file_name(file.filename or "image")
    if not is_allowed_extension(safe_name, settings.allowed_extensions):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                "Unsupported file type. Allowed: "
                + ", ".join(sorted(settings.allowed_extensions))
            ),
        )

    raw = await file.read()
    if len(raw) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(raw) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the {settings.max_upload_bytes // (1024 * 1024)} MB limit.",
        )

    try:
        decoded = metadata_service.extract(raw_bytes=raw, file_name=safe_name)
    except Exception as exc:
        logger.warning("Failed to decode uploaded image: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded image could not be decoded.",
        ) from exc

    analysis_id = str(uuid.uuid4())
    extension = get_extension(safe_name) or "bin"
    stored = storage.save(analysis_id, extension, raw)

    feature_results = feature_service.run(decoded.gray)
    ai_results = ai_service.run(decoded.bgr)
    algorithms = feature_results + ai_results
    summary = score_service.combine(algorithms)

    record = ImageAnalysisRecord(
        id=analysis_id,
        device_id=device_id,
        original_file_name=safe_name,
        file_type=decoded.metadata.file_type,
        file_size=coerce_db_value(decoded.metadata.file_size),
        width=coerce_db_value(decoded.metadata.width),
        height=coerce_db_value(decoded.metadata.height),
        image_path=str(stored.original_relative),
        thumbnail_path=str(stored.thumbnail_relative),
        overall_score=_coerce_score(summary.overall_score),
        decision=coerce_db_value(summary.decision.value),
    )
    _save_algorithm_fields(record, algorithms)

    # History persistence is best-effort — analysis result is always returned.
    if not safe_persist_analysis_record(db, record):
        if record.created_at is None:
            record.created_at = datetime.now(timezone.utc)

    base_url = _public_base_url(request, settings)
    return _build_response(
        record=record,
        metadata=decoded.metadata,
        algorithms=algorithms,
        settings=settings,
        base_url=base_url,
    )


@router.get("/history", response_model=List[HistoryRecordDTO])
def list_history(
    request: Request,
    device_id: str,
    limit: int = 100,
    settings: Settings = Depends(_settings_dep),
    db: Session = Depends(get_db),
):
    """Return the most recent analysis summaries for ``device_id``."""

    device_id = (device_id or "").strip()
    if not device_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="device_id is required.",
        )

    limit = max(1, min(int(limit), 500))
    base_url = _public_base_url(request, settings)

    stmt = (
        select(ImageAnalysisRecord)
        .where(ImageAnalysisRecord.device_id == device_id)
        .order_by(ImageAnalysisRecord.created_at.desc())
        .limit(limit)
    )
    rows = db.execute(stmt).scalars().all()

    items: List[HistoryRecordDTO] = []
    for row in rows:
        decision = ForgeryDecision(row.decision) if row.decision else None
        items.append(
            HistoryRecordDTO(
                id=row.id,
                created_at=row.created_at,
                thumbnail_url=ImageStorageService.public_url(base_url, row.thumbnail_path),
                original_file_name=row.original_file_name,
                file_type=row.file_type,
                width=row.width,
                height=row.height,
                overall_score=row.overall_score,
                decision=decision,
            )
        )
    return items


@router.delete("/history", response_model=DeleteResponse)
def clear_history(
    device_id: str,
    settings: Settings = Depends(_settings_dep),
    storage: ImageStorageService = Depends(_storage_dep),
    db: Session = Depends(get_db),
):
    """Delete all analysis records and image files for ``device_id``."""

    device_id = (device_id or "").strip()
    if not device_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="device_id is required.",
        )

    stmt = select(ImageAnalysisRecord).where(ImageAnalysisRecord.device_id == device_id)
    rows = db.execute(stmt).scalars().all()
    if not rows:
        return DeleteResponse(deleted=0, disclaimer=settings.disclaimer)

    for row in rows:
        storage.delete(row.image_path, row.thumbnail_path)

    db.execute(
        delete(ImageAnalysisRecord).where(ImageAnalysisRecord.device_id == device_id)
    )
    db.commit()
    return DeleteResponse(deleted=len(rows), disclaimer=settings.disclaimer)


@router.get("/{analysis_id}", response_model=ImageAnalysisResponse)
def get_analysis(
    analysis_id: str,
    request: Request,
    settings: Settings = Depends(_settings_dep),
    db: Session = Depends(get_db),
):
    """Return the full analysis result for ``analysis_id``."""

    record = db.get(ImageAnalysisRecord, analysis_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found.",
        )

    metadata = ImageMetadataDTO(
        file_name=record.original_file_name or "",
        file_type=record.file_type or "UNKNOWN",
        file_size=int(record.file_size or 0),
        width=int(record.width or 0),
        height=int(record.height or 0),
    )
    algorithms = _algorithms_from_record(record, settings)
    base_url = _public_base_url(request, settings)
    return _build_response(
        record=record,
        metadata=metadata,
        algorithms=algorithms,
        settings=settings,
        base_url=base_url,
    )


@router.delete("/{analysis_id}", response_model=DeleteResponse)
def delete_analysis(
    analysis_id: str,
    settings: Settings = Depends(_settings_dep),
    storage: ImageStorageService = Depends(_storage_dep),
    db: Session = Depends(get_db),
):
    """Delete a single analysis record and its image files."""

    record = db.get(ImageAnalysisRecord, analysis_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found.",
        )

    storage.delete(record.image_path, record.thumbnail_path)
    db.delete(record)
    db.commit()
    return DeleteResponse(deleted=1, disclaimer=settings.disclaimer)
