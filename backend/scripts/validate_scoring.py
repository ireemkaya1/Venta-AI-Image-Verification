"""Validation script: run feature analysis, AI analysis, and score combination.

Usage:
    python scripts/validate_scoring.py
"""

from __future__ import annotations

import sys
import os
import cv2
import numpy as np

# Add backend root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.feature_analysis_service import FeatureAnalysisService
from app.services.ai_analysis_service import AIAnalysisService
from app.services.score_service import ScoreService


def main() -> None:
    feature_service = FeatureAnalysisService()
    ai_service = AIAnalysisService()
    score_service = ScoreService()

    # We will test specific images:
    # 1. Normal selfie / low light (e.g. 05_single_apple_normal.jpg or first upload)
    # 2. Normal outdoor photo
    # 3. Duplicated wheel copy-move
    # 4. Plain/simple image (synthetic blank grey)

    test_cases = []

    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    copymove_dir = os.path.join(backend_dir, "test_images", "copymove")
    upload_dir = os.path.join(backend_dir, "uploads", "originals")

    # Add the specific standard copymove test cases first
    if os.path.exists(copymove_dir):
        # Normal outdoor/real photo
        single_apple = os.path.join(copymove_dir, "05_single_apple_normal.jpg")
        if os.path.exists(single_apple):
            test_cases.append(("05_single_apple_normal.jpg", single_apple))
        
        # Duplicated wheel copy-move
        wheel = os.path.join(copymove_dir, "06_duplicated_wheel.jpg")
        if os.path.exists(wheel):
            test_cases.append(("06_duplicated_wheel.jpg", wheel))

    # Add the images in upload_dir to see how all user uploaded files perform
    if os.path.exists(upload_dir):
        for f in sorted(os.listdir(upload_dir)):
            if f.endswith((".jpeg", ".jpg", ".png")) and not f.startswith("."):
                # We can skip repeating the same file name from copymove
                if f not in ("05_single_apple_normal.jpg", "06_duplicated_wheel.jpg"):
                    test_cases.append((f, os.path.join(upload_dir, f)))

    # Add synthetic plain image
    test_cases.append(("plain_uniform_grey_400x400", "SYNTHETIC_BLANK"))

    # Table Header
    print(f"{'filename':<40} | {'overall':<7} | {'decision':<18} | {'ORB':<6} | {'AKAZE':<6} | {'SIFT':<6} | {'SURF':<6} | {'CNN':<6} | {'LSTM':<6}")
    print("-" * 125)

    for name, path in test_cases:
        if path == "SYNTHETIC_BLANK":
            blank = np.ones((400, 400, 3), dtype=np.uint8) * 200
            bgr = blank
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        else:
            bgr = cv2.imread(path)
            if bgr is None:
                continue
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)

        # Run feature analysis (classical)
        feature_results = feature_service.run(gray)
        # Run AI analysis
        ai_results = ai_service.run(bgr)

        # Combine
        all_results = feature_results + ai_results
        summary = score_service.combine(all_results)

        # Extract scores
        scores = {}
        for r in all_results:
            scores[r.name] = f"{r.score:.2f}" if r.score is not None else "N/A"

        orb_val = scores.get("ORB", "N/A")
        akaze_val = scores.get("AKAZE", "N/A")
        sift_val = scores.get("SIFT", "N/A")
        surf_val = scores.get("SURF", "N/A")
        cnn_val = scores.get("CNN", "N/A")
        lstm_val = scores.get("LSTM", "N/A")

        # Trim long filenames for printing
        short_name = name if len(name) <= 40 else name[:37] + "..."
        print(f"{short_name:<40} | {summary.overall_score:<7.2f} | {summary.decision.value:<18} | {orb_val:<6} | {akaze_val:<6} | {sift_val:<6} | {surf_val:<6} | {cnn_val:<6} | {lstm_val:<6}")


if __name__ == "__main__":
    main()
