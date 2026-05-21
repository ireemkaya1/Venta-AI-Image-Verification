"""Extract metadata + a decoded BGR frame for OpenCV from uploaded images."""

from __future__ import annotations

import io
import logging
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageOps  # type: ignore

from ..schemas import ImageMetadataDTO
from ..utils.image_utils import get_extension, normalize_format_label


logger = logging.getLogger(__name__)


try:  # pillow-heif is optional; if missing, HEIC won't decode but we don't crash.
    import pillow_heif  # type: ignore

    pillow_heif.register_heif_opener()
    HEIF_AVAILABLE = True
except Exception:  # pragma: no cover - depends on environment
    HEIF_AVAILABLE = False


@dataclass(frozen=True)
class DecodedImage:
    """Decoded image + its derived metadata."""

    metadata: ImageMetadataDTO
    bgr: np.ndarray
    gray: np.ndarray


class MetadataService:
    """Reads metadata and decodes the first frame for analysis."""

    def extract(self, *, raw_bytes: bytes, file_name: str) -> DecodedImage:
        """Open ``raw_bytes`` with Pillow and return a DecodedImage."""
        import cv2  # local import: heavy module

        size_bytes = len(raw_bytes)
        buffer = io.BytesIO(raw_bytes)
        with Image.open(buffer) as pil_image:
            pil_image.load()
            pillow_format = pil_image.format

            if getattr(pil_image, "is_animated", False):
                pil_image.seek(0)

            frame = ImageOps.exif_transpose(pil_image).convert("RGB")
            # Downscale before numpy/cv2 — large camera photos were timing out on
            # descriptor self-matching (ORB/SIFT knn on 2000+ features).
            max_side = 1280
            if max(frame.size) > max_side:
                frame.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
            width, height = frame.size

            rgb = np.array(frame, dtype=np.uint8)

        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)

        file_type = normalize_format_label(pillow_format, get_extension(file_name))

        metadata = ImageMetadataDTO(
            file_name=file_name,
            file_type=file_type,
            file_size=size_bytes,
            width=int(width),
            height=int(height),
        )
        return DecodedImage(metadata=metadata, bgr=bgr, gray=gray)


def get_metadata_service() -> MetadataService:
    return MetadataService()
