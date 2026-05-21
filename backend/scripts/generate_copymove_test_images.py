#!/usr/bin/env python3
"""Generate test images with duplicated objects (copy-move style) for Vanta.

Usage:
    python scripts/generate_copymove_test_images.py

Output:
    backend/test_images/copymove/*.jpg
"""

from __future__ import annotations

import os
import sys

import numpy as np

try:
    import cv2
except ImportError:
    print("opencv-python is required: pip install opencv-python")
    sys.exit(1)


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(SCRIPT_DIR, "..", "test_images", "copymove")


def _save(name: str, bgr: np.ndarray) -> str:
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, name)
    cv2.imwrite(path, bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
    return path


def make_background(w: int, h: int, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    base = np.zeros((h, w, 3), dtype=np.uint8)
    for y in range(h):
        t = y / max(h - 1, 1)
        base[y, :] = np.array([40 + int(30 * t), 48 + int(35 * t), 62 + int(40 * t)], dtype=np.uint8)
    noise = rng.integers(0, 18, (h, w, 3), dtype=np.uint8)
    return cv2.add(base, noise)


def draw_apple(canvas: np.ndarray, cx: int, cy: int, radius: int) -> None:
    cv2.circle(canvas, (cx, cy), radius, (45, 55, 200), -1, lineType=cv2.LINE_AA)
    cv2.circle(canvas, (cx - radius // 3, cy - radius // 3), radius // 3, (80, 100, 255), -1, lineType=cv2.LINE_AA)
    cv2.ellipse(canvas, (cx, cy - radius), (radius // 4, radius // 3), 0, 0, 360, (30, 90, 40), -1, lineType=cv2.LINE_AA)


def image_three_apples() -> np.ndarray:
    """Three identical apples at different positions — classic copy-move."""
    w, h = 640, 480
    img = make_background(w, h, seed=1)
    for cx, cy in [(120, 280), (320, 200), (500, 320)]:
        draw_apple(img, cx, cy, 55)
    return img


def image_five_circles_grid() -> np.ndarray:
    """Same textured disk pasted five times in a grid."""
    w, h = 600, 400
    img = make_background(w, h, seed=2)
    rng = np.random.default_rng(42)
    patch = rng.integers(60, 180, (70, 70, 3), dtype=np.uint8)
    cv2.circle(patch, (35, 35), 32, (200, 120, 60), 2, lineType=cv2.LINE_AA)
    positions = [(80, 80), (220, 80), (360, 80), (150, 240), (290, 240)]
    for x, y in positions:
        img[y : y + 70, x : x + 70] = patch
    return img


def image_duplicated_stripe() -> np.ndarray:
    """Vertical stripe object copied to two distant corners."""
    w, h = 520, 520
    img = make_background(w, h, seed=3)
    stripe = np.zeros((90, 40, 3), dtype=np.uint8)
    for i in range(90):
        c = 80 + (i % 12) * 10
        stripe[i, :] = (c, c // 2 + 40, 200 - c // 3)
    img[40:130, 50:90] = stripe
    img[350:440, 380:420] = stripe
    return img


def image_twin_squares() -> np.ndarray:
    """Checker square block duplicated diagonally."""
    w, h = 500, 500
    img = make_background(w, h, seed=4)
    block = np.zeros((100, 100, 3), dtype=np.uint8)
    for r in range(10):
        for c in range(10):
            if (r + c) % 2 == 0:
                block[r * 10 : (r + 1) * 10, c * 10 : (c + 1) * 10] = (220, 180, 80)
            else:
                block[r * 10 : (r + 1) * 10, c * 10 : (c + 1) * 10] = (60, 90, 160)
    img[60:160, 60:160] = block
    img[300:400, 300:400] = block
    return img


def image_normal_single_object() -> np.ndarray:
    """Control image: one object only — should score low (authentic)."""
    w, h = 480, 360
    img = make_background(w, h, seed=5)
    draw_apple(img, 240, 200, 60)
    return img


def draw_wheel(canvas: np.ndarray, cx: int, cy: int, radius: int) -> None:
    """Draw a simple car wheel (tire + rim + spokes) for copy-move tests."""
    cv2.circle(canvas, (cx, cy), radius, (25, 25, 30), -1, lineType=cv2.LINE_AA)
    cv2.circle(canvas, (cx, cy), int(radius * 0.72), (70, 75, 85), -1, lineType=cv2.LINE_AA)
    cv2.circle(canvas, (cx, cy), int(radius * 0.25), (40, 45, 55), -1, lineType=cv2.LINE_AA)
    for angle in range(0, 360, 45):
        rad = np.deg2rad(angle)
        x2 = int(cx + np.cos(rad) * radius * 0.55)
        y2 = int(cy + np.sin(rad) * radius * 0.55)
        cv2.line(canvas, (cx, cy), (x2, y2), (90, 95, 110), 3, lineType=cv2.LINE_AA)


def image_duplicated_wheel() -> np.ndarray:
    """Same wheel pasted twice — obvious copy-move (target 65-90 score)."""
    w, h = 640, 480
    img = make_background(w, h, seed=6)
    # Road-like band
    cv2.rectangle(img, (0, int(h * 0.55)), (w, h), (55, 58, 65), -1)
    draw_wheel(img, 160, 320, 70)
    draw_wheel(img, 480, 180, 70)  # exact copy-move of same wheel pattern
    return img


def main() -> None:
    generators = [
        ("01_three_apples_copymove.jpg", image_three_apples),
        ("02_five_disks_grid.jpg", image_five_circles_grid),
        ("03_stripe_duplicated_corners.jpg", image_duplicated_stripe),
        ("04_checker_blocks_diagonal.jpg", image_twin_squares),
        ("05_single_apple_normal.jpg", image_normal_single_object),
        ("06_duplicated_wheel.jpg", image_duplicated_wheel),
    ]
    print(f"Writing to {os.path.abspath(OUT_DIR)}\n")
    for filename, fn in generators:
        path = _save(filename, fn())
        print(f"  {filename} -> {path}")
    print("\nDone. Upload copy-move images (01-04) in the app; 05 is a normal control.")


if __name__ == "__main__":
    main()
