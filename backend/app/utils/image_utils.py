"""Small image-related helpers used by the routers and services."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

_SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_file_name(file_name: str, fallback: str = "image") -> str:
    """Return a filesystem-safe version of ``file_name``.

    Strips path separators, collapses unsafe characters, trims surrounding
    whitespace/dots and guarantees a non-empty result.
    """
    if not file_name:
        return fallback

    base = Path(file_name).name
    base = _SAFE_NAME.sub("_", base).strip(" ._")
    if not base:
        return fallback
    return base[:255]


def get_extension(file_name: str | None) -> str:
    """Return the lower-case extension without leading dot."""
    if not file_name:
        return ""
    return Path(file_name).suffix.lower().lstrip(".")


def is_allowed_extension(file_name: str | None, allowed: Iterable[str]) -> bool:
    ext = get_extension(file_name)
    return ext in {e.lower() for e in allowed}


def resize_for_analysis(bgr, max_side: int = 1280):
    """Downscale large frames so feature matching stays fast on mobile uploads.

    Returns ``(resized_bgr, scale)`` where ``scale`` is the uniform scale factor
    applied (1.0 means no resize). Preserves aspect ratio.
    """
    import cv2
    import numpy as np

    h, w = int(bgr.shape[0]), int(bgr.shape[1])
    longest = max(h, w)
    if longest <= max_side:
        return bgr, 1.0

    scale = max_side / float(longest)
    new_w = max(1, int(round(w * scale)))
    new_h = max(1, int(round(h * scale)))
    resized = cv2.resize(bgr, (new_w, new_h), interpolation=cv2.INTER_AREA)
    return resized, scale


def normalize_format_label(pillow_format: str | None, extension: str | None) -> str:
    """Return a human-friendly file type label (e.g. ``JPEG``)."""
    if pillow_format:
        return pillow_format.upper()
    if extension:
        return extension.upper()
    return "UNKNOWN"
