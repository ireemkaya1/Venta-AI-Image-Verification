# Vanta – AI Image Verification

Vanta is an iOS and FastAPI based image verification application developed for image forgery detection.

The application allows users to upload an image and analyzes it with multiple computer vision and AI-style algorithms. The system produces an overall manipulation score and also shows separate results for each algorithm.

> This project is an academic demonstration. The result is an AI-assisted estimation, not a legal or forensic proof.

---

## Features

- SwiftUI iOS application
- FastAPI backend
- Docker-based backend setup
- PostgreSQL database support
- Image upload and analysis
- Analysis history
- JPEG, PNG, GIF, WEBP and HEIC support
- Multiple algorithm results
- Overall manipulation score

---

## Algorithms

| Algorithm | Purpose |
|---|---|
| ORB | Detects local keypoints and repeated visual patterns. |
| AKAZE | Detects nonlinear local features and duplicated regions. |
| SIFT | Finds scale-invariant features for copy-move analysis. |
| SURF | Detects robust local features for image forgery detection. |
| CNN-style Analysis | Detects local compression, color, brightness and pasted-region inconsistencies. |
| LSTM-style Analysis | Checks patch-level consistency between neighboring image regions. |

---

## Screenshots

### Original Image Result

The original flower image is evaluated as authentic because no strong manipulation signal is detected.

<p align="center">
  <img src="docs/screenshots/01_original_flower_result.png" width="700" />
</p>

### Original Image Algorithm Details

The application shows separate scores for ORB, AKAZE, SIFT, SURF, CNN and LSTM.

<p align="center">
  <img src="docs/screenshots/02_algorithm_results_original.png" width="700" />
</p>

### Manipulated Image Result

In this example, a bright pasted region was added to the image. The system detects stronger suspicious signals and gives a higher manipulation score.

<p align="center">
  <img src="docs/screenshots/04_manipulated_flower_result.png" width="700" />
</p>

### Manipulated Image Algorithm Details

CNN and LSTM-style analysis produce higher scores because the pasted region has different lighting, color and local consistency compared to the rest of the image.

<p align="center">
  <img src="docs/screenshots/05_algorithm_results_manipulated.png" width="700" />
</p>

---

## Score Meaning

The score does not mean that the image is exactly that percentage fake.

It represents how strongly the system detected suspicious technical signals.

| Score Range | Result |
|---|---|
| 0–39 | Looks Authentic |
| 40–74 | Suspicious |
| 75–100 | Likely Manipulated |

---

## Backend Setup

Go to the backend folder:

```bash
cd backend
