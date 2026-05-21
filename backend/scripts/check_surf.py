#!/usr/bin/env python3
"""
Verify that real SURF is available in the current OpenCV installation.

Exit codes:
  0 — SURF is available and working
  1 — SURF is NOT available (build will fail in Docker; local dev falls back to KAZE)

Usage:
    python scripts/check_surf.py
"""

import sys


def check_surf() -> bool:
    """Return True if real SURF is functional, False otherwise."""
    print("=" * 60)
    print("OpenCV SURF Availability Check")
    print("=" * 60)

    try:
        import cv2
        print(f"✓ OpenCV installed: {cv2.__version__}")
    except ImportError:
        print("✗ OpenCV is not installed")
        return False

    xfeatures2d = getattr(cv2, "xfeatures2d", None)
    if xfeatures2d is None:
        print("✗ xfeatures2d module not found")
        print("  opencv-python (basic) does not include xfeatures2d.")
        print("  Use opencv-contrib-python or build from source.")
        return False
    print("✓ xfeatures2d module found")

    if not hasattr(xfeatures2d, "SURF_create"):
        print("✗ SURF_create not found in xfeatures2d")
        return False
    print("✓ SURF_create method found")

    try:
        surf = cv2.xfeatures2d.SURF_create(400)
        print("✓ SURF detector created successfully")
    except Exception as exc:
        print(f"✗ SURF_create raised: {exc}")
        print()
        print("=" * 60)
        print("RESULT: Real SURF is NOT AVAILABLE")
        print("=" * 60)
        print()
        print("This OpenCV build has xfeatures2d but SURF is disabled.")
        print("It was compiled without OPENCV_ENABLE_NONFREE=ON.")
        print()
        print("Fix: use the provided Docker image which builds OpenCV from source.")
        print("  docker compose -f docker-compose.surf.yml up --build")
        print()
        print("Local dev: KAZE fallback is used automatically (SURF_MODE unset).")
        print("See docs/REAL_SURF_SETUP.md for manual build instructions.")
        return False

    # Quick functional test on a small blank image
    try:
        import numpy as np
        blank = np.zeros((100, 100), dtype=np.uint8)
        kp, desc = surf.detectAndCompute(blank, None)
        print(f"✓ detectAndCompute OK (blank image: {len(kp)} keypoints)")
    except Exception as exc:
        print(f"✗ detectAndCompute failed: {exc}")
        return False

    print()
    print("=" * 60)
    print("RESULT: Real SURF is AVAILABLE ✓")
    print("=" * 60)
    print()
    print("The backend will report: status=completed, details='Real SURF analysis completed.'")
    return True


if __name__ == "__main__":
    ok = check_surf()
    sys.exit(0 if ok else 1)
