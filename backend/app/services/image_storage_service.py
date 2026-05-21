"""Storage of uploaded originals and generated thumbnails on disk."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

from PIL import Image, ImageOps

from ..config import Settings


logger = logging.getLogger(__name__)

THUMBNAIL_MAX_SIDE = 256


@dataclass(frozen=True)
class StoredImage:
    """Filesystem locations of an uploaded original and its thumbnail.

    Paths are stored relative to the uploads directory so that they remain
    portable across machines / deployments.
    """

    original_relative: str
    thumbnail_relative: str
    original_absolute: Path
    thumbnail_absolute: Path


class ImageStorageService:
    """Saves originals and thumbnails to disk and deletes them on demand."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def save(self, analysis_id: str, extension: str, raw_bytes: bytes) -> StoredImage:
        """Persist ``raw_bytes`` as the original and generate a thumbnail."""
        ext = extension.lower().lstrip(".") or "bin"
        originals_dir = self._settings.originals_path
        thumbs_dir = self._settings.thumbnails_path
        originals_dir.mkdir(parents=True, exist_ok=True)
        thumbs_dir.mkdir(parents=True, exist_ok=True)

        original_name = f"{analysis_id}.{ext}"
        thumb_name = f"{analysis_id}.jpg"
        original_absolute = originals_dir / original_name
        thumb_absolute = thumbs_dir / thumb_name

        original_absolute.write_bytes(raw_bytes)
        self._write_thumbnail(original_absolute, thumb_absolute)

        return StoredImage(
            original_relative=f"originals/{original_name}",
            thumbnail_relative=f"thumbnails/{thumb_name}",
            original_absolute=original_absolute,
            thumbnail_absolute=thumb_absolute,
        )

    def delete(self, *relative_paths: str | None) -> int:
        """Best-effort delete of files at the given relative paths.

        Returns the number of files actually removed. Missing files are not
        treated as errors.
        """
        removed = 0
        for relative in relative_paths:
            if not relative:
                continue
            absolute = self._absolute_for(relative)
            try:
                if absolute.is_file():
                    absolute.unlink()
                    removed += 1
            except OSError as exc:
                logger.warning("Failed to delete %s: %s", absolute, exc)
        return removed

    def _absolute_for(self, relative: str) -> Path:
        return (self._settings.uploads_path / relative).resolve()

    def _write_thumbnail(self, source: Path, destination: Path) -> None:
        try:
            with Image.open(source) as img:
                img = ImageOps.exif_transpose(img)
                if getattr(img, "is_animated", False):
                    img.seek(0)
                img = img.convert("RGB")
                img.thumbnail((THUMBNAIL_MAX_SIDE, THUMBNAIL_MAX_SIDE))
                img.save(destination, format="JPEG", quality=85, optimize=True)
        except Exception as exc:  # pragma: no cover - defensive fallback
            logger.warning("Thumbnail generation failed for %s: %s", source, exc)
            placeholder = Image.new("RGB", (THUMBNAIL_MAX_SIDE, THUMBNAIL_MAX_SIDE), (200, 200, 200))
            placeholder.save(destination, format="JPEG", quality=70)

    @staticmethod
    def public_url(base_url: str, relative_path: str | None) -> str | None:
        if not relative_path:
            return None
        prefix = base_url.rstrip("/")
        suffix = relative_path.lstrip("/")
        return f"{prefix}/uploads/{suffix}"

    @staticmethod
    def safe_join_relative(*parts: str) -> str:
        return "/".join(p.strip("/") for p in parts if p)


def get_image_storage_service(settings: Settings) -> ImageStorageService:
    return ImageStorageService(settings)
