"""Pydantic DTOs returned by the API."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class AlgorithmName(str, Enum):
    ORB = "ORB"
    AKAZE = "AKAZE"
    SIFT = "SIFT"
    SURF = "SURF"
    CNN = "CNN"
    LSTM = "LSTM"


class AlgorithmStatus(str, Enum):
    COMPLETED = "completed"
    UNAVAILABLE = "unavailable"
    FALLBACK = "fallback"
    ERROR = "error"


class ForgeryDecision(str, Enum):
    AUTHENTIC = "Looks Authentic"
    SUSPICIOUS = "Suspicious"
    MANIPULATED = "Likely Manipulated"


class AlgorithmResultDTO(BaseModel):
    """Result of a single forgery-detection algorithm."""

    model_config = ConfigDict(use_enum_values=True)

    name: AlgorithmName
    status: AlgorithmStatus
    score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    details: Optional[str] = None


class ImageMetadataDTO(BaseModel):
    """File-level metadata recorded for an uploaded image."""

    file_name: str
    file_type: str
    file_size: int
    width: int
    height: int


class ImageAnalysisResponse(BaseModel):
    """Full analysis payload returned from upload / detail endpoints."""

    model_config = ConfigDict(use_enum_values=True)

    id: str
    device_id: str
    metadata: ImageMetadataDTO
    overall_score: float = Field(ge=0.0, le=100.0)
    decision: ForgeryDecision
    disclaimer: str
    algorithms: List[AlgorithmResultDTO]
    thumbnail_url: Optional[str] = None
    image_url: Optional[str] = None
    created_at: datetime


class HistoryRecordDTO(BaseModel):
    """Compact representation used in the history list."""

    model_config = ConfigDict(use_enum_values=True)

    id: str
    created_at: datetime
    thumbnail_url: Optional[str] = None
    original_file_name: Optional[str] = None
    file_type: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    overall_score: Optional[float] = None
    decision: Optional[ForgeryDecision] = None


class DeleteResponse(BaseModel):
    """Confirmation payload for delete endpoints."""

    deleted: int
    disclaimer: str
