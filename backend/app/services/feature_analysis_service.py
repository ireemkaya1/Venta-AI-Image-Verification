"""Classical feature-detector forgery analysis (ORB, AKAZE, SIFT, SURF).

Each detector returns an :class:`AlgorithmResultDTO`. The SURF detector is
guarded so that an OpenCV build without ``xfeatures2d`` (the common
pip-installed builds) yields a graceful ``fallback`` result instead of
raising.

Scoring combines keypoint signals with a block-based copy-move detector:

  1. Keypoint coverage (activity baseline)               (max 8 pts)
  2. Self-similar matches (gated by distant ratio)       (max 20 pts)
  3. Spatially-distant feature matches                   (max 45 pts)
  4. Geometric consistency of distant displacements      (max 27 pts)
  5. Block-based copy-move (DCT block matching)          (0–100, shared)
"""

from __future__ import annotations

import logging
import math
from abc import ABC, abstractmethod
from collections import Counter
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

import numpy as np

from ..schemas import AlgorithmName, AlgorithmResultDTO, AlgorithmStatus


logger = logging.getLogger(__name__)

# Cap keypoints used in self-matching — knn on 2000+ descriptors is very slow.
_MAX_MATCH_KEYPOINTS = 700
_MAX_BLOCK_COMPARE = 450


@dataclass(frozen=True)
class BlockCopyMoveResult:
    """Output of :func:`detect_block_copy_move`."""

    copy_move_score: float
    duplicated_block_pairs: int
    dominant_cluster_size: int
    displacement_consistency: float


# ---------------------------------------------------------------------------
# Pure helper functions
# ---------------------------------------------------------------------------


def is_low_light_or_noisy(gray: np.ndarray) -> bool:
    if gray is None or gray.size == 0:
        return False
    mean_val = float(np.mean(gray))
    import cv2
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var()) if hasattr(cv2, "Laplacian") else 0.0
    std_val = float(np.std(gray))
    
    if mean_val < 65.0:
        return True
    if lap_var > 300.0 and std_val < 30.0:
        return True
    return False


def compute_avg_nn_dist(pts: List[Tuple[float, float]]) -> float:
    if len(pts) < 2:
        return 0.0
    sum_dist = 0.0
    for i, p1 in enumerate(pts):
        min_d = float('inf')
        for j, p2 in enumerate(pts):
            if i == j:
                continue
            d = math.hypot(p1[0] - p2[0], p1[1] - p2[1])
            if d < min_d:
                min_d = d
        if min_d == float('inf'):
            min_d = 0.0
        sum_dist += min_d
    return sum_dist / len(pts)


def detect_block_copy_move(gray: np.ndarray) -> BlockCopyMoveResult:
    """Detect copy-move forgery via overlapping block descriptor matching.

    Uses 32×32 blocks (stride 16), DCT low-frequency descriptors, cosine
    similarity, distant-pair filtering, and displacement-vector clustering.
    """
    import cv2

    if gray is None or gray.size == 0:
        return BlockCopyMoveResult(0.0, 0, 0, 0.0)

    work = gray
    h, w = int(work.shape[0]), int(work.shape[1])
    max_side = 900
    longest = max(h, w)
    if longest > max_side:
        scale = max_side / float(longest)
        nw = max(1, int(round(w * scale)))
        nh = max(1, int(round(h * scale)))
        work = cv2.resize(work, (nw, nh), interpolation=cv2.INTER_AREA)

    work = work.astype(np.float32)
    bh, bw = work.shape[0], work.shape[1]
    block_size = 32
    stride = 16
    min_spatial = max(40.0, 0.12 * min(bh, bw))
    sim_threshold = 0.91

    blocks: List[np.ndarray] = []
    positions: List[Tuple[float, float]] = []

    for y in range(0, bh - block_size + 1, stride):
        for x in range(0, bw - block_size + 1, stride):
            patch = work[y : y + block_size, x : x + block_size]
            if float(np.std(patch)) < 6.0:
                continue
            dct = cv2.dct(patch)
            desc = dct[:8, :8].flatten().astype(np.float64)
            norm = np.linalg.norm(desc)
            if norm < 1e-6:
                continue
            blocks.append(desc / norm)
            positions.append((x + block_size * 0.5, y + block_size * 0.5))

    n = len(blocks)
    if n < 8:
        return BlockCopyMoveResult(0.0, 0, 0, 0.0)

    if n > _MAX_BLOCK_COMPARE:
        step = n / _MAX_BLOCK_COMPARE
        pick = [min(int(i * step), n - 1) for i in range(_MAX_BLOCK_COMPARE)]
        blocks = [blocks[i] for i in pick]
        positions = [positions[i] for i in pick]
        n = len(blocks)

    arr = np.stack(blocks, axis=0)
    sim_matrix = arr @ arr.T

    pairs: List[Tuple[int, int]] = []
    displacements: List[Tuple[int, int]] = []
    disp_bin = max(8, block_size // 2)

    for i in range(n):
        for j in range(i + 1, n):
            if sim_matrix[i, j] < sim_threshold:
                continue
            dx = positions[j][0] - positions[i][0]
            dy = positions[j][1] - positions[i][1]
            if math.hypot(dx, dy) < min_spatial:
                continue
            pairs.append((i, j))
            displacements.append(
                (int(round(dx / disp_bin)), int(round(dy / disp_bin)))
            )

    duplicated_block_pairs = len(pairs)
    if not displacements:
        return BlockCopyMoveResult(0.0, 0, 0, 0.0)

    hist = Counter(displacements)
    dominant_cluster_size = max(hist.values())
    displacement_consistency = dominant_cluster_size / max(len(displacements), 1)

    if duplicated_block_pairs < 12:
        return BlockCopyMoveResult(0.0, duplicated_block_pairs, dominant_cluster_size, displacement_consistency)

    # Compute nearest-neighbor spatial grouping for blocks in dominant cluster
    dominant_disp = hist.most_common(1)[0][0] if hist else None
    dominant_pairs = []
    if dominant_disp is not None:
        for idx, pair in enumerate(pairs):
            if displacements[idx] == dominant_disp:
                dominant_pairs.append(pair)

    coords_source = [positions[pair[0]] for pair in dominant_pairs]
    coords_target = [positions[pair[1]] for pair in dominant_pairs]
    max_avg_nn = max(compute_avg_nn_dist(coords_source), compute_avg_nn_dist(coords_target))

    # Copy-move shows many blocks sharing one displacement; texture repetition
    # yields many pairs but a small dominant cluster.
    cluster_signal = math.tanh(dominant_cluster_size / 45.0) * 62.0
    pair_support = math.tanh(duplicated_block_pairs / 350.0) * 22.0
    pair_support *= min(1.0, dominant_cluster_size / 28.0)
    consistency_bonus = min(12.0, displacement_consistency * 150.0)

    copy_move_score = cluster_signal + pair_support + consistency_bonus
    if dominant_cluster_size < 22:
        copy_move_score = min(copy_move_score, 18.0)
    elif dominant_cluster_size < 35:
        copy_move_score = min(copy_move_score, 42.0)

    # Scattered block check: cap score at 20 if scattered randomly
    is_scattered = (
        dominant_cluster_size < 10
        or displacement_consistency < 0.06
        or max_avg_nn > 45.0
    )
    if is_scattered:
        copy_move_score = min(copy_move_score, 20.0)

    # Low light/noisy check: cap copy-move score at 25 if no strong dominant cluster (size < 18)
    if is_low_light_or_noisy(gray) and dominant_cluster_size < 18:
        copy_move_score = min(copy_move_score, 25.0)

    copy_move_score = clamp_score(copy_move_score)

    return BlockCopyMoveResult(
        copy_move_score=round(copy_move_score, 2),
        duplicated_block_pairs=duplicated_block_pairs,
        dominant_cluster_size=int(dominant_cluster_size),
        displacement_consistency=round(float(displacement_consistency), 4),
    )


def _subsample_keypoints_descriptors(keypoints: Sequence, descriptors, max_count: int):
    """Uniformly subsample keypoints/descriptors for faster self-matching."""
    kp_count = len(keypoints) if keypoints else 0
    if kp_count <= max_count or descriptors is None:
        return keypoints, descriptors
    step = kp_count / max_count
    indices = [min(int(i * step), kp_count - 1) for i in range(max_count)]
    sub_kp = [keypoints[i] for i in indices]
    sub_desc = descriptors[indices]
    return sub_kp, sub_desc

def clamp_score(value: float) -> float:
    """Clamp a score to the [0, 100] range."""
    return float(max(0.0, min(100.0, value)))


def compute_keypoint_coverage_score(
    keypoints: Sequence,
    image_shape: Tuple[int, int],
) -> float:
    """Score based on how well keypoints are distributed across the image.

    Divides the image into a 4x4 grid and counts occupied cells.
    Max contribution: 20 points.
    """
    if not keypoints:
        return 0.0

    h, w = image_shape[0], image_shape[1]
    grid_rows, grid_cols = 4, 4
    cell_h = max(h / grid_rows, 1)
    cell_w = max(w / grid_cols, 1)

    occupied: set = set()
    for kp in keypoints:
        r = int(kp.pt[1] / cell_h)
        c = int(kp.pt[0] / cell_w)
        occupied.add((min(r, grid_rows - 1), min(c, grid_cols - 1)))

    total_cells = grid_rows * grid_cols
    coverage_ratio = len(occupied) / total_cells
    # Small baseline only — proves the detector ran, not copy-move by itself.
    return float(coverage_ratio * 8.0)


def compute_descriptor_match_score(
    matches: Sequence,
    descriptor_count: int,
) -> float:
    """Score based on density of self-similar descriptor matches.

    ``matches`` should already be filtered to 'good' matches (distance
    threshold or Lowe ratio test applied by the caller).
    Max contribution: 25 points.
    """
    if descriptor_count == 0:
        return 0.0
    ratio = len(matches) / max(descriptor_count, 1)
    return float(math.tanh(ratio * 2.5) * 20.0)


def compute_distant_match_score(
    keypoints: Sequence,
    matches: Sequence,
    distance_threshold_ratio: float = 0.10,
    image_shape: Tuple[int, int] = (100, 100),
) -> Tuple[float, List]:
    """Score based on how many good matches connect spatially distant regions.

    Returns ``(score, distant_matches)`` where ``distant_matches`` is the
    filtered subset used by the geometric-consistency stage.
    Max contribution: 35 points.
    """
    if not keypoints or not matches:
        return 0.0, []

    h, w = image_shape[0], image_shape[1]
    threshold = distance_threshold_ratio * min(h, w)
    threshold = max(threshold, 10.0)

    distant: List = []
    for m in matches:
        if hasattr(m, "queryIdx") and hasattr(m, "trainIdx"):
            qi, ti = m.queryIdx, m.trainIdx
        elif isinstance(m, (list, tuple)) and len(m) == 2:
            qi, ti = int(m[0]), int(m[1])
        else:
            continue

        if qi >= len(keypoints) or ti >= len(keypoints):
            continue

        pt1 = keypoints[qi].pt
        pt2 = keypoints[ti].pt
        dist = math.hypot(pt1[0] - pt2[0], pt1[1] - pt2[1])
        if dist >= threshold:
            distant.append(m)

    score = math.tanh(len(distant) / 12.0) * 45.0
    return float(score), distant


def compute_geometric_consistency_score(
    keypoints: Sequence,
    distant_matches: Sequence,
    bin_size: int = 20,
) -> Tuple[float, int]:
    """Score based on how many distant matches share a common displacement vector.

    Displacement vectors are binned into a 2-D histogram; the largest bin
    indicates a repeated shift (copy-move signature).
    Returns ``(score, cluster_count)`` where cluster_count is the size of the
    largest displacement cluster.
    Max contribution: 20 points.
    """
    if len(distant_matches) < 3:
        return 0.0, 0

    bins: dict = {}
    for m in distant_matches:
        if hasattr(m, "queryIdx") and hasattr(m, "trainIdx"):
            qi, ti = m.queryIdx, m.trainIdx
        elif isinstance(m, (list, tuple)) and len(m) == 2:
            qi, ti = int(m[0]), int(m[1])
        else:
            continue

        if qi >= len(keypoints) or ti >= len(keypoints):
            continue

        pt1 = keypoints[qi].pt
        pt2 = keypoints[ti].pt
        dx = int(round((pt2[0] - pt1[0]) / bin_size))
        dy = int(round((pt2[1] - pt1[1]) / bin_size))
        bins[(dx, dy)] = bins.get((dx, dy), 0) + 1

    if not bins:
        return 0.0, 0

    cluster_size = max(bins.values())
    cluster_fraction = cluster_size / max(len(distant_matches), 1)
    score = float(cluster_fraction * 27.0)
    return score, int(cluster_size)


def compute_final_feature_score(
    coverage_score: float,
    match_score: float,
    distant_score: float,
    geo_score: float,
    *,
    distant_count: int,
    total_matches: int,
    block_copy_move_score: float = 0.0,
    duplicated_block_pairs: int = 0,
    dominant_cluster_size: int = 0,
    gray: np.ndarray = None,
) -> float:
    """Combine keypoint signals with block copy-move evidence."""
    if distant_count == 0:
        keypoint_score = min(coverage_score, 8.0) + min(match_score * 0.2, 4.0)
    else:
        distant_ratio = distant_count / max(total_matches, 1)
        gated_match = match_score * min(1.0, distant_ratio * 2.5)
        activity = min(coverage_score, 10.0)
        keypoint_score = activity + gated_match + distant_score + geo_score

    keypoint_score = clamp_score(keypoint_score)

    pair_factor = min(1.0, duplicated_block_pairs / 30.0)
    effective_block = block_copy_move_score * pair_factor

    # Low light/noisy guard:
    # "If image is low light/noisy and no clear distant feature matches exist, cap block score at 25."
    is_low_light_noisy = is_low_light_or_noisy(gray) if gray is not None else False
    if is_low_light_noisy and distant_count < 4:
        effective_block = min(effective_block, 25.0)

    if distant_count == 0:
        if dominant_cluster_size < 35:
            effective_block = min(effective_block, 20.0)
        elif effective_block > 45.0:
            effective_block = 45.0

    if effective_block >= 55.0:
        blended = 0.35 * keypoint_score + 0.65 * effective_block
    elif effective_block >= 35.0:
        blended = 0.50 * keypoint_score + 0.50 * effective_block
    elif effective_block >= 18.0:
        blended = 0.70 * keypoint_score + 0.30 * effective_block
    else:
        blended = max(keypoint_score, effective_block * 0.12)

    final_score = clamp_score(max(blended, effective_block * 0.45 if effective_block >= 50 else 0))

    # Classical feature score cap:
    # "If no strong distant keypoint evidence and no dominant block cluster, cap each classical feature score at 45."
    strong_keypoint_evidence = (distant_count >= 5 and geo_score >= 8.0)
    has_dominant_block = (dominant_cluster_size >= 25)
    if not strong_keypoint_evidence and not has_dominant_block:
        final_score = min(final_score, 45.0)

    return final_score


# ---------------------------------------------------------------------------
# Shared four-component analysis pipeline
# ---------------------------------------------------------------------------

def _format_feature_details(
    name: AlgorithmName,
    *,
    kp_count: int,
    total_matches: int,
    distant_count: int,
    cluster_count: int,
    block_cm: BlockCopyMoveResult,
) -> str:
    return (
        f"{name.value} detected {kp_count} keypoints, {total_matches} self-similar "
        f"matches, {distant_count} distant matches, {cluster_count} suspicious match "
        f"clusters, {block_cm.duplicated_block_pairs} duplicated block pairs (dominant cluster size: {block_cm.dominant_cluster_size}), "
        f"block copy-move score {block_cm.copy_move_score:.1f}."
    )


def _run_four_component_analysis(
    name: AlgorithmName,
    gray: np.ndarray,
    keypoints: Sequence,
    descriptors,
    use_hamming: bool,
    block_cm: BlockCopyMoveResult,
) -> AlgorithmResultDTO:
    """Shared four-component scoring pipeline used by all detectors.

    ``use_hamming=True``  → ORB/AKAZE path (Hamming norm)
    ``use_hamming=False`` → SIFT/SURF path (L2 norm)

    Both paths apply Lowe's ratio test to find discriminative matches.
    Matches within the same image are self-similar pattern matches.
    """
    import cv2

    kp_count = len(keypoints) if keypoints else 0
    h, w = int(gray.shape[0]), int(gray.shape[1])
    image_shape = (h, w)

    # Component 1: keypoint coverage
    coverage_score = compute_keypoint_coverage_score(keypoints or [], image_shape)

    if descriptors is None or kp_count < 2:
        final = compute_final_feature_score(
            coverage_score, 0.0, 0.0, 0.0,
            distant_count=0, total_matches=0,
            block_copy_move_score=block_cm.copy_move_score,
            duplicated_block_pairs=block_cm.duplicated_block_pairs,
            dominant_cluster_size=block_cm.dominant_cluster_size,
            gray=gray,
        )
        return AlgorithmResultDTO(
            name=name,
            status=AlgorithmStatus.COMPLETED,
            score=round(final, 2),
            details=_format_feature_details(
                name,
                kp_count=kp_count,
                total_matches=0,
                distant_count=0,
                cluster_count=0,
                block_cm=block_cm,
            ),
        )

    match_keypoints, match_descriptors = _subsample_keypoints_descriptors(
        keypoints, descriptors, _MAX_MATCH_KEYPOINTS
    )

    # Compute self-matches within the same image using Lowe's ratio test.
    # Match descriptors against themselves (k=3: first hit is always the
    # descriptor itself at distance 0, so we need two more candidates).
    # Lowe's ratio test ensures only discriminative matches are counted.
    good_matches: List = []
    match_kp_count = len(match_keypoints)
    try:
        norm = cv2.NORM_HAMMING if use_hamming else cv2.NORM_L2
        matcher = cv2.BFMatcher(norm)
        k = min(3, match_kp_count)
        if k >= 2:
            raw = matcher.knnMatch(match_descriptors, match_descriptors, k=k)
            for match_list in raw:
                # Skip the self-match (distance=0, same index)
                candidates = [m for m in match_list if m.trainIdx != m.queryIdx]
                if len(candidates) >= 2:
                    m1, m2 = candidates[0], candidates[1]
                    # Lowe's ratio test: best match must be clearly better than second
                    if m1.distance < 0.75 * m2.distance:
                        good_matches.append(m1)
                elif len(candidates) == 1:
                    # Only one non-self candidate; accept only if very strong
                    thresh = 40 if use_hamming else 80
                    if candidates[0].distance < thresh:
                        good_matches.append(candidates[0])
    except Exception as exc:
        logger.debug("%s matching failed: %s", name.value, exc)

    total_matches = len(good_matches)

    # Component 2: descriptor match density
    desc_count = int(descriptors.shape[0]) if descriptors is not None else 0
    match_score = compute_descriptor_match_score(good_matches, desc_count)

    # Component 3: distant match signal
    # Use 20% of the minimum image dimension as the spatial threshold.
    # This filters out natural nearby repetitions and focuses on cross-region matches.
    distant_score, distant_matches = compute_distant_match_score(
        match_keypoints, good_matches,
        distance_threshold_ratio=0.15,
        image_shape=image_shape,
    )
    distant_count = len(distant_matches)

    # Component 4: geometric consistency
    geo_score, cluster_count = compute_geometric_consistency_score(
        match_keypoints, distant_matches
    )

    final = compute_final_feature_score(
        coverage_score,
        match_score,
        distant_score,
        geo_score,
        distant_count=distant_count,
        total_matches=total_matches,
        block_copy_move_score=block_cm.copy_move_score,
        duplicated_block_pairs=block_cm.duplicated_block_pairs,
        dominant_cluster_size=block_cm.dominant_cluster_size,
        gray=gray,
    )

    return AlgorithmResultDTO(
        name=name,
        status=AlgorithmStatus.COMPLETED,
        score=round(final, 2),
        details=_format_feature_details(
            name,
            kp_count=kp_count,
            total_matches=total_matches,
            distant_count=distant_count,
            cluster_count=cluster_count,
            block_cm=block_cm,
        ),
    )


# ---------------------------------------------------------------------------
# Base detector class
# ---------------------------------------------------------------------------

class BaseFeatureDetector(ABC):
    """Common interface for ORB/AKAZE/SIFT/SURF detectors."""

    name: AlgorithmName

    @abstractmethod
    def analyze(
        self, gray: np.ndarray, block_cm: BlockCopyMoveResult
    ) -> AlgorithmResultDTO:  # pragma: no cover
        raise NotImplementedError


class _OpenCVDetector(BaseFeatureDetector):
    """Shared implementation that wraps an OpenCV detector instance."""

    # True for ORB/AKAZE (Hamming norm); False for SIFT/SURF (L2 norm)
    _use_hamming: bool = False

    def _create_detector(self):  # pragma: no cover - overridden
        raise NotImplementedError

    def analyze(
        self, gray: np.ndarray, block_cm: BlockCopyMoveResult
    ) -> AlgorithmResultDTO:
        try:
            detector = self._create_detector()
        except Exception as exc:
            logger.info("%s unavailable: %s", self.name.value, exc)
            return AlgorithmResultDTO(
                name=self.name,
                status=AlgorithmStatus.UNAVAILABLE,
                score=None,
                details=f"{self.name.value} is not available in this OpenCV build.",
            )

        try:
            keypoints, descriptors = detector.detectAndCompute(gray, None)
        except Exception as exc:
            logger.warning("%s failed: %s", self.name.value, exc)
            return AlgorithmResultDTO(
                name=self.name,
                status=AlgorithmStatus.ERROR,
                score=None,
                details=f"{self.name.value} analysis failed: {exc}",
            )

        return _run_four_component_analysis(
            self.name, gray, keypoints, descriptors, self._use_hamming, block_cm
        )


# ---------------------------------------------------------------------------
# Concrete detectors
# ---------------------------------------------------------------------------

class ORBDetector(_OpenCVDetector):
    name = AlgorithmName.ORB
    _use_hamming = True

    def _create_detector(self):
        import cv2
        return cv2.ORB_create(nfeatures=2000)


class AKAZEDetector(_OpenCVDetector):
    name = AlgorithmName.AKAZE
    _use_hamming = True

    def _create_detector(self):
        import cv2
        return cv2.AKAZE_create()


class SIFTDetector(_OpenCVDetector):
    name = AlgorithmName.SIFT
    _use_hamming = False

    def _create_detector(self):
        import cv2
        if not hasattr(cv2, "SIFT_create"):
            raise AttributeError("SIFT_create is unavailable in this OpenCV build.")
        return cv2.SIFT_create()


class SURFDetector(BaseFeatureDetector):
    """SURF is patented and only available in opencv-contrib's xfeatures2d.

    Most pip wheels do *not* ship SURF. When SURF is unavailable this
    detector falls back to KAZE and returns status "fallback".
    Both branches run the same four-component scoring pipeline.
    """

    name = AlgorithmName.SURF

    def analyze(
        self, gray: np.ndarray, block_cm: BlockCopyMoveResult
    ) -> AlgorithmResultDTO:
        import cv2

        # Try real SURF first (available in production Docker image)
        try:
            xfeatures2d = getattr(cv2, "xfeatures2d", None)
            if xfeatures2d is not None and hasattr(xfeatures2d, "SURF_create"):
                detector = xfeatures2d.SURF_create(400)
                keypoints, descriptors = detector.detectAndCompute(gray, None)
                return _run_four_component_analysis(
                    self.name, gray, keypoints, descriptors, use_hamming=False, block_cm=block_cm
                )
        except Exception as exc:
            logger.info("SURF unavailable, will use KAZE fallback: %s", exc)

        # KAZE fallback
        try:
            kaze_detector = cv2.KAZE_create()
            keypoints, descriptors = kaze_detector.detectAndCompute(gray, None)
            result = _run_four_component_analysis(
                self.name, gray, keypoints, descriptors, use_hamming=False, block_cm=block_cm
            )
            return AlgorithmResultDTO(
                name=self.name,
                status=AlgorithmStatus.FALLBACK,
                score=result.score,
                details=(
                    "SURF is not available in this OpenCV build; "
                    "KAZE fallback was used. " + (result.details or "")
                ),
            )
        except Exception as exc:
            logger.warning("KAZE fallback also failed: %s", exc)
            return AlgorithmResultDTO(
                name=self.name,
                status=AlgorithmStatus.ERROR,
                score=None,
                details=f"SURF and KAZE fallback both failed: {exc}",
            )


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------

class FeatureAnalysisService:
    """Orchestrates classical feature-detector based analysis."""

    def __init__(self) -> None:
        self._detectors: List[BaseFeatureDetector] = [
            ORBDetector(),
            AKAZEDetector(),
            SIFTDetector(),
            SURFDetector(),
        ]

    def run(self, gray: np.ndarray) -> List[AlgorithmResultDTO]:
        block_cm = detect_block_copy_move(gray)
        results: List[AlgorithmResultDTO] = []
        for detector in self._detectors:
            try:
                results.append(detector.analyze(gray, block_cm))
            except Exception as exc:  # safety net
                logger.exception("Detector %s raised unexpectedly", detector.name)
                results.append(
                    AlgorithmResultDTO(
                        name=detector.name,
                        status=AlgorithmStatus.ERROR,
                        score=None,
                        details=f"{detector.name.value} crashed: {exc}",
                    )
                )
        return results


def get_feature_analysis_service() -> FeatureAnalysisService:
    return FeatureAnalysisService()


def validate_surf_at_startup() -> None:
    """Retained for backward compatibility with main.py startup call.

    The new four-component pipeline handles SURF unavailability gracefully at
    analysis time (KAZE fallback), so no hard startup validation is required.
    A debug log is emitted so operators can see whether real SURF is present.
    """
    import cv2
    xfeatures2d = getattr(cv2, "xfeatures2d", None)
    if xfeatures2d is not None and hasattr(xfeatures2d, "SURF_create"):
        logger.info("SURF availability check: real SURF is available.")
    else:
        logger.info("SURF availability check: SURF not found; KAZE fallback will be used.")
