"""Lightweight AI-style forgery analysis.

CNN-style analyzer:
- looks for local compression / color / brightness / blur / noise inconsistencies
- detects pasted rectangular regions with strong local mismatch

LSTM-style analyzer:
- treats image patches as a sequence/grid
- looks for sudden local consistency breaks between neighboring patches

This is an academic MVP implementation and does not require TensorFlow.
"""

from __future__ import annotations

import io
import logging
from abc import ABC, abstractmethod
from collections import deque
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image

from ..schemas import AlgorithmName, AlgorithmResultDTO, AlgorithmStatus


logger = logging.getLogger(__name__)


def _clamp_score(value: float) -> float:
    return float(max(0.0, min(100.0, value)))


def _safe_mad(values: np.ndarray) -> float:
    median = np.median(values)
    mad = np.median(np.abs(values - median))
    return float(max(mad, 1e-6))


def _robust_z(values: np.ndarray) -> np.ndarray:
    median = np.median(values)
    mad = _safe_mad(values)
    return np.abs(values - median) / (1.4826 * mad + 1e-6)


def _resize_for_analysis(bgr: np.ndarray, max_dim: int = 900) -> np.ndarray:
    import cv2

    h, w = bgr.shape[:2]
    longest = max(h, w)
    if longest <= max_dim:
        return bgr

    scale = max_dim / float(longest)
    new_w = max(1, int(w * scale))
    new_h = max(1, int(h * scale))
    return cv2.resize(bgr, (new_w, new_h), interpolation=cv2.INTER_AREA)


def _jpeg_ela_map(rgb: np.ndarray) -> np.ndarray:
    """Average ELA map from multiple JPEG qualities."""
    qualities = [75, 85, 95]
    original_img = Image.fromarray(rgb)
    original_arr = rgb.astype(np.float32)

    maps = []
    for quality in qualities:
        buffer = io.BytesIO()
        original_img.save(buffer, format="JPEG", quality=quality)
        buffer.seek(0)
        compressed_img = Image.open(buffer).convert("RGB")
        compressed_arr = np.array(compressed_img, dtype=np.float32)
        diff = np.mean(np.abs(original_arr - compressed_arr), axis=2)
        maps.append(diff)

    return np.mean(np.stack(maps, axis=0), axis=0).astype(np.float32)


def _largest_cluster(mask: np.ndarray) -> Tuple[int, Tuple[int, int, int, int], List[Tuple[int, int]]]:
    """Return largest connected component size, bbox, and cells."""
    rows, cols = mask.shape
    visited = np.zeros_like(mask, dtype=bool)
    best_cells: List[Tuple[int, int]] = []

    for r in range(rows):
        for c in range(cols):
            if not mask[r, c] or visited[r, c]:
                continue

            cells: List[Tuple[int, int]] = []
            q: deque[Tuple[int, int]] = deque([(r, c)])
            visited[r, c] = True

            while q:
                cr, cc = q.popleft()
                cells.append((cr, cc))

                for nr, nc in ((cr - 1, cc), (cr + 1, cc), (cr, cc - 1), (cr, cc + 1)):
                    if 0 <= nr < rows and 0 <= nc < cols and mask[nr, nc] and not visited[nr, nc]:
                        visited[nr, nc] = True
                        q.append((nr, nc))

            if len(cells) > len(best_cells):
                best_cells = cells

    if not best_cells:
        return 0, (0, 0, 0, 0), []

    rs = [p[0] for p in best_cells]
    cs = [p[1] for p in best_cells]
    bbox = (min(rs), min(cs), max(rs), max(cs))
    return len(best_cells), bbox, best_cells


def _rectangular_boundary_score(gray: np.ndarray) -> float:
    """Detect visible pasted rectangular/inset boundaries."""
    import cv2

    h, w = gray.shape[:2]
    image_area = float(h * w)

    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    edges = cv2.Canny(blurred, 50, 150)

    kernel = np.ones((3, 3), dtype=np.uint8)
    edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel, iterations=2)

    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    best = 0.0
    for contour in contours:
        area = float(cv2.contourArea(contour))
        if area < image_area * 0.015 or area > image_area * 0.55:
            continue

        perimeter = cv2.arcLength(contour, True)
        if perimeter <= 0:
            continue

        approx = cv2.approxPolyDP(contour, 0.035 * perimeter, True)
        x, y, bw, bh = cv2.boundingRect(contour)

        if bw <= 0 or bh <= 0:
            continue

        bbox_area = float(bw * bh)
        rectangularity = area / max(bbox_area, 1.0)
        aspect = bw / float(bh)

        # Pasted image blocks usually create a clear four-sided rectangular area.
        if len(approx) >= 4 and 0.35 <= aspect <= 2.8 and rectangularity >= 0.45:
            area_ratio = bbox_area / image_area
            candidate = 35.0 + area_ratio * 220.0 + rectangularity * 20.0
            best = max(best, candidate)

    return _clamp_score(best)


def _extract_patch_analysis(bgr: np.ndarray, grid: int = 12) -> Dict[str, float]:
    import cv2

    bgr = _resize_for_analysis(bgr)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

    ela = _jpeg_ela_map(rgb)
    h, w = gray.shape[:2]

    rows = cols = grid
    metrics: Dict[str, List[float]] = {
        "brightness": [],
        "contrast": [],
        "saturation": [],
        "ela_mean": [],
        "ela_std": [],
        "edge_density": [],
        "sharpness": [],
        "noise": [],
    }

    for r in range(rows):
        y0 = int(round(r * h / rows))
        y1 = int(round((r + 1) * h / rows))

        for c in range(cols):
            x0 = int(round(c * w / cols))
            x1 = int(round((c + 1) * w / cols))

            patch_gray = gray[y0:y1, x0:x1]
            patch_hsv = hsv[y0:y1, x0:x1]
            patch_ela = ela[y0:y1, x0:x1]

            if patch_gray.size == 0:
                continue

            brightness = float(np.mean(patch_gray))
            contrast = float(np.std(patch_gray))
            saturation = float(np.mean(patch_hsv[:, :, 1]))
            ela_mean = float(np.mean(patch_ela))
            ela_std = float(np.std(patch_ela))

            edges = cv2.Canny(patch_gray, 50, 150)
            edge_density = float(np.mean(edges > 0) * 100.0)

            laplacian = cv2.Laplacian(patch_gray, cv2.CV_64F)
            sharpness = float(np.var(laplacian))

            blur = cv2.GaussianBlur(patch_gray, (3, 3), 0)
            noise = float(np.std(patch_gray.astype(np.float32) - blur.astype(np.float32)))

            metrics["brightness"].append(brightness)
            metrics["contrast"].append(contrast)
            metrics["saturation"].append(saturation)
            metrics["ela_mean"].append(ela_mean)
            metrics["ela_std"].append(ela_std)
            metrics["edge_density"].append(edge_density)
            metrics["sharpness"].append(sharpness)
            metrics["noise"].append(noise)

    z = {name: np.clip(_robust_z(np.array(values, dtype=np.float32)), 0.0, 5.0) for name, values in metrics.items()}

    # Pasted regions usually differ in several signals at once.
    patch_anomaly = (
        0.22 * z["brightness"]
        + 0.14 * z["contrast"]
        + 0.20 * z["saturation"]
        + 0.24 * z["ela_mean"]
        + 0.12 * z["ela_std"]
        + 0.10 * z["edge_density"]
        + 0.10 * z["sharpness"]
        + 0.12 * z["noise"]
    )

    multi_signal_count = (
        (z["brightness"] > 1.5).astype(int)
        + (z["saturation"] > 1.5).astype(int)
        + (z["ela_mean"] > 1.5).astype(int)
        + (z["ela_std"] > 1.5).astype(int)
        + (z["edge_density"] > 1.5).astype(int)
        + (z["sharpness"] > 1.5).astype(int)
        + (z["noise"] > 1.5).astype(int)
    )

    suspicious_flat = ((patch_anomaly > 1.65) & (multi_signal_count >= 2)) | (patch_anomaly > 2.35)
    suspicious_mask = suspicious_flat.reshape(rows, cols)

    cluster_size, bbox, cells = _largest_cluster(suspicious_mask)
    suspicious_count = int(np.sum(suspicious_mask))
    max_patch_anomaly = float(np.max(patch_anomaly)) if patch_anomaly.size else 0.0

    # Boundary strength: suspicious patch vs neighboring normal patches.
    boundary_diffs = []
    patch_grid = patch_anomaly.reshape(rows, cols)

    brightness_grid = z["brightness"].reshape(rows, cols)
    saturation_grid = z["saturation"].reshape(rows, cols)
    ela_grid = z["ela_mean"].reshape(rows, cols)
    edge_grid = z["edge_density"].reshape(rows, cols)

    for r, c in cells:
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < rows and 0 <= nc < cols and not suspicious_mask[nr, nc]:
                diff = (
                    abs(float(brightness_grid[r, c] - brightness_grid[nr, nc])) * 0.25
                    + abs(float(saturation_grid[r, c] - saturation_grid[nr, nc])) * 0.25
                    + abs(float(ela_grid[r, c] - ela_grid[nr, nc])) * 0.30
                    + abs(float(edge_grid[r, c] - edge_grid[nr, nc])) * 0.20
                )
                boundary_diffs.append(min(diff, 5.0))

    boundary_strength = float(np.mean(boundary_diffs)) if boundary_diffs else 0.0

    r0, c0, r1, c1 = bbox
    bbox_area = max(1, (r1 - r0 + 1) * (c1 - c0 + 1))
    compactness = float(cluster_size / bbox_area) if bbox_area else 0.0

    rect_score = _rectangular_boundary_score(gray)

    # Neighbor transition consistency for LSTM-style logic.
    transition_scores = []
    feature_stack = np.stack(
        [
            z["brightness"],
            z["contrast"],
            z["saturation"],
            z["edge_density"],
            z["sharpness"],
            z["noise"],
        ],
        axis=1,
    ).reshape(rows, cols, -1)

    for r in range(rows):
        for c in range(cols):
            if r + 1 < rows:
                transition_scores.append(float(np.mean(np.abs(feature_stack[r, c] - feature_stack[r + 1, c]))))
            if c + 1 < cols:
                transition_scores.append(float(np.mean(np.abs(feature_stack[r, c] - feature_stack[r, c + 1]))))

    max_transition = float(np.max(transition_scores)) if transition_scores else 0.0
    mean_transition = float(np.mean(transition_scores)) if transition_scores else 0.0

    return {
        "suspicious_count": float(suspicious_count),
        "cluster_size": float(cluster_size),
        "max_patch_anomaly": max_patch_anomaly,
        "boundary_strength": boundary_strength,
        "compactness": compactness,
        "rect_score": rect_score,
        "max_transition": max_transition,
        "mean_transition": mean_transition,
        "grid": float(grid),
    }


class BaseAIAnalyzer(ABC):
    name: AlgorithmName

    @abstractmethod
    def analyze(self, bgr: np.ndarray) -> AlgorithmResultDTO:
        raise NotImplementedError


class ELAAnalyzer(BaseAIAnalyzer):
    """CNN-style local inconsistency detector."""

    name = AlgorithmName.CNN

    def analyze(self, bgr: np.ndarray) -> AlgorithmResultDTO:
        try:
            a = _extract_patch_analysis(bgr, grid=12)

            # Conservative CNN-style scoring.
            # Important: rectangular shapes alone must NOT trigger high CNN.
            # A high score requires multiple evidence types together:
            # local anomaly + suspicious cluster + strong boundary + pasted-region signal.
            has_real_local_evidence = (
                a["cluster_size"] >= 3
                and a["boundary_strength"] >= 1.35
                and a["max_patch_anomaly"] >= 2.0
            )

            has_strong_pasted_region = (
                a["rect_score"] >= 55
                and a["cluster_size"] >= 3
                and a["boundary_strength"] >= 1.45
                and a["max_patch_anomaly"] >= 2.15
            )

            score = (
                a["max_patch_anomaly"] * 7.0
                + min(a["suspicious_count"], 12.0) * 1.2
                + min(a["cluster_size"], 10.0) * 2.0
                + a["boundary_strength"] * 5.0
            )

            if has_strong_pasted_region:
                score += min(28.0, a["rect_score"] * 0.38)

            if has_real_local_evidence:
                score = max(score, 42.0)

            if has_strong_pasted_region:
                score = max(score, 58.0)

            # False-positive guard:
            # If the image only has natural rectangles/background objects,
            # keep CNN low/medium instead of jumping to 90.
            if not has_real_local_evidence:
                score = min(score, 34.0)

            if a["rect_score"] >= 45 and not has_strong_pasted_region:
                score = min(score, 38.0)

            # Final conservative gate:
            # Natural photos can have chairs, windows, tables, flowers and repeated textures.
            # Do not allow CNN to become high unless there is a strong pasted-region pattern.
            strong_ai_evidence = (
                a["rect_score"] >= 65
                and a["cluster_size"] >= 4
                and a["boundary_strength"] >= 1.8
                and a["max_patch_anomaly"] >= 2.6
                and a["suspicious_count"] >= 5
            )

            medium_ai_evidence = (
                a["cluster_size"] >= 3
                and a["boundary_strength"] >= 1.5
                and a["max_patch_anomaly"] >= 2.3
                and a["suspicious_count"] >= 4
            )

            if strong_ai_evidence:
                score = max(score, 62.0)
                score = min(score, 76.0)
            elif medium_ai_evidence:
                score = max(score, 42.0)
                score = min(score, 58.0)
            else:
                score = min(score, 35.0)

            score = _clamp_score(score)

            details = (
                "CNN-style local inconsistency analysis completed. "
                f"Suspicious patches: {int(a['suspicious_count'])}, "
                f"largest cluster: {int(a['cluster_size'])}, "
                f"max patch anomaly: {a['max_patch_anomaly']:.2f}, "
                f"boundary strength: {a['boundary_strength']:.2f}, "
                f"rectangular pasted-region score: {a['rect_score']:.2f}."
            )

            return AlgorithmResultDTO(
                name=self.name,
                status=AlgorithmStatus.COMPLETED,
                score=round(score, 2),
                details=details,
            )

        except Exception as exc:
            logger.warning("CNN-style analysis failed: %s", exc)
            return AlgorithmResultDTO(
                name=self.name,
                status=AlgorithmStatus.ERROR,
                score=None,
                details=f"CNN-style analysis failed: {exc}",
            )


class PatchConsistencyAnalyzer(BaseAIAnalyzer):
    """LSTM-style patch consistency detector."""

    name = AlgorithmName.LSTM

    def analyze(self, bgr: np.ndarray) -> AlgorithmResultDTO:
        try:
            a = _extract_patch_analysis(bgr, grid=12)

            # Conservative LSTM-style scoring.
            # LSTM should rise when neighboring patch groups are inconsistent,
            # not just because the image contains natural rectangles or dark areas.
            has_sequence_break = (
                a["cluster_size"] >= 3
                and a["boundary_strength"] >= 1.35
                and a["max_transition"] >= 1.4
            )

            has_strong_pasted_region = (
                a["rect_score"] >= 55
                and a["cluster_size"] >= 3
                and a["boundary_strength"] >= 1.45
            )

            score = (
                a["max_transition"] * 7.0
                + a["mean_transition"] * 5.0
                + min(a["cluster_size"], 10.0) * 1.7
                + a["boundary_strength"] * 4.5
            )

            if has_strong_pasted_region:
                score += min(22.0, a["rect_score"] * 0.30)

            if has_sequence_break:
                score = max(score, 36.0)

            if has_strong_pasted_region:
                score = max(score, 48.0)

            # False-positive guard for normal real photos.
            if not has_sequence_break:
                score = min(score, 26.0)

            if a["rect_score"] >= 45 and not has_strong_pasted_region:
                score = min(score, 32.0)

            # Final conservative gate:
            # LSTM should not be high on normal photos with natural patch changes.
            strong_sequence_evidence = (
                a["rect_score"] >= 65
                and a["cluster_size"] >= 4
                and a["boundary_strength"] >= 1.8
                and a["max_transition"] >= 1.7
            )

            medium_sequence_evidence = (
                a["cluster_size"] >= 3
                and a["boundary_strength"] >= 1.5
                and a["max_transition"] >= 1.45
            )

            if strong_sequence_evidence:
                score = max(score, 55.0)
                score = min(score, 70.0)
            elif medium_sequence_evidence:
                score = max(score, 36.0)
                score = min(score, 52.0)
            else:
                score = min(score, 28.0)

            score = _clamp_score(score)

            details = (
                "LSTM-style patch sequence consistency analysis completed. "
                f"Sudden transition strength: {a['max_transition']:.2f}, "
                f"mean transition: {a['mean_transition']:.2f}, "
                f"suspicious patch cluster: {int(a['cluster_size'])}, "
                f"boundary strength: {a['boundary_strength']:.2f}, "
                f"rectangular pasted-region score: {a['rect_score']:.2f}."
            )

            return AlgorithmResultDTO(
                name=self.name,
                status=AlgorithmStatus.COMPLETED,
                score=round(score, 2),
                details=details,
            )

        except Exception as exc:
            logger.warning("Patch consistency analysis failed: %s", exc)
            return AlgorithmResultDTO(
                name=self.name,
                status=AlgorithmStatus.ERROR,
                score=None,
                details=f"Patch consistency analysis failed: {exc}",
            )


class AIAnalysisService:
    """Runs lightweight AI-style forgery analysis methods."""

    def __init__(self) -> None:
        self._analyzers: List[BaseAIAnalyzer] = [
            ELAAnalyzer(),
            PatchConsistencyAnalyzer(),
        ]

    def run(self, bgr: np.ndarray) -> List[AlgorithmResultDTO]:
        results: List[AlgorithmResultDTO] = []
        for analyzer in self._analyzers:
            try:
                results.append(analyzer.analyze(bgr))
            except Exception as exc:
                logger.exception("AI analyzer %s raised unexpectedly", analyzer.name)
                results.append(
                    AlgorithmResultDTO(
                        name=analyzer.name,
                        status=AlgorithmStatus.ERROR,
                        score=None,
                        details=f"{analyzer.name.value} crashed: {exc}",
                    )
                )
        return results


def get_ai_analysis_service() -> AIAnalysisService:
    return AIAnalysisService()
