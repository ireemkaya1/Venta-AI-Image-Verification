"""Lightweight AI-style forgery analysis (ELA-based CNN, Patch-based LSTM).

These methods provide AI-style analysis without requiring TensorFlow, suitable
for academic MVP purposes. They analyze compression artifacts and patch
consistency to estimate forgery likelihood.
"""

from __future__ import annotations

import io
import logging
from abc import ABC, abstractmethod
from typing import List

import numpy as np
from PIL import Image

from ..schemas import AlgorithmName, AlgorithmResultDTO, AlgorithmStatus


logger = logging.getLogger(__name__)


class BaseAIAnalyzer(ABC):
    """Common interface for AI-style forgery analyzers."""

    name: AlgorithmName

    @abstractmethod
    def analyze(self, bgr: np.ndarray) -> AlgorithmResultDTO:
        raise NotImplementedError


class ELAAnalyzer(BaseAIAnalyzer):
    """Error Level Analysis (ELA) based forgery detector.
    
    Simulates CNN-style analysis by examining JPEG compression artifacts.
    Manipulated regions often show different compression error patterns.
    """

    name = AlgorithmName.CNN

    def analyze(self, bgr: np.ndarray) -> AlgorithmResultDTO:
        try:
            import cv2
            
            # Convert BGR to RGB for PIL
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            original_img = Image.fromarray(rgb)
            
            # Save to JPEG with quality 90 and reload
            buffer = io.BytesIO()
            original_img.save(buffer, format='JPEG', quality=90)
            buffer.seek(0)
            compressed_img = Image.open(buffer)
            
            # Convert both to numpy arrays
            original_arr = np.array(original_img, dtype=np.float32)
            compressed_arr = np.array(compressed_img, dtype=np.float32)
            
            # Compute absolute difference (ELA)
            ela_diff = np.abs(original_arr - compressed_arr)
            
            # Extract features
            mean_diff = float(np.mean(ela_diff))
            max_diff = float(np.max(ela_diff))
            std_diff = float(np.std(ela_diff))
            
            # Compute score: higher differences suggest more manipulation
            # Normalize features to 0-100 scale
            score = min(100.0, (mean_diff * 5 + std_diff * 3 + max_diff * 0.2))
            score = max(0.0, score)
            
            details = (
                f"Lightweight CNN-style ELA analysis completed using compression artifact features. "
                f"Mean diff: {mean_diff:.2f}, Std diff: {std_diff:.2f}, Max diff: {max_diff:.2f}."
            )
            
            return AlgorithmResultDTO(
                name=self.name,
                status=AlgorithmStatus.COMPLETED,
                score=round(score, 2),
                details=details,
            )
            
        except Exception as exc:
            logger.warning("ELA analysis failed: %s", exc)
            return AlgorithmResultDTO(
                name=self.name,
                status=AlgorithmStatus.ERROR,
                score=None,
                details=f"ELA analysis failed: {exc}",
            )


class PatchConsistencyAnalyzer(BaseAIAnalyzer):
    """Patch-based consistency analyzer.
    
    Simulates LSTM-style sequence analysis by examining consistency between
    image patches. Forgeries often show inconsistent patch characteristics.
    """

    name = AlgorithmName.LSTM

    def analyze(self, bgr: np.ndarray) -> AlgorithmResultDTO:
        try:
            import cv2
            
            # Convert to grayscale for analysis
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            h, w = gray.shape
            
            # Split into horizontal patches (simulate sequence)
            num_patches = 8
            patch_height = h // num_patches
            
            patch_features = []
            for i in range(num_patches):
                y_start = i * patch_height
                y_end = (i + 1) * patch_height if i < num_patches - 1 else h
                patch = gray[y_start:y_end, :]
                
                # Extract features from each patch
                brightness = float(np.mean(patch))
                contrast = float(np.std(patch))
                
                # Edge density using Sobel
                sobelx = cv2.Sobel(patch, cv2.CV_64F, 1, 0, ksize=3)
                sobely = cv2.Sobel(patch, cv2.CV_64F, 0, 1, ksize=3)
                edge_magnitude = np.sqrt(sobelx**2 + sobely**2)
                edge_density = float(np.mean(edge_magnitude))
                
                # Noise estimation (using Laplacian variance)
                laplacian = cv2.Laplacian(patch, cv2.CV_64F)
                noise_level = float(np.var(laplacian))
                
                patch_features.append({
                    'brightness': brightness,
                    'contrast': contrast,
                    'edge_density': edge_density,
                    'noise_level': noise_level,
                })
            
            # Analyze consistency between consecutive patches
            brightness_diffs = []
            contrast_diffs = []
            edge_diffs = []
            noise_diffs = []
            
            for i in range(len(patch_features) - 1):
                brightness_diffs.append(abs(patch_features[i+1]['brightness'] - patch_features[i]['brightness']))
                contrast_diffs.append(abs(patch_features[i+1]['contrast'] - patch_features[i]['contrast']))
                edge_diffs.append(abs(patch_features[i+1]['edge_density'] - patch_features[i]['edge_density']))
                noise_diffs.append(abs(patch_features[i+1]['noise_level'] - patch_features[i]['noise_level']))
            
            # Compute inconsistency score
            brightness_inconsistency = float(np.std(brightness_diffs))
            contrast_inconsistency = float(np.std(contrast_diffs))
            edge_inconsistency = float(np.std(edge_diffs))
            noise_inconsistency = float(np.std(noise_diffs))
            
            # Higher inconsistency suggests manipulation
            score = min(100.0, (
                brightness_inconsistency * 0.3 +
                contrast_inconsistency * 0.3 +
                edge_inconsistency * 0.02 +
                noise_inconsistency * 0.0001
            ))
            score = max(0.0, score)
            
            details = (
                f"Lightweight LSTM-style patch sequence analysis completed using patch consistency features. "
                f"Analyzed {num_patches} patches for brightness, contrast, edge, and noise consistency."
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
