# Vanta – AI Image Verification

Vanta is an iOS + FastAPI based image forgery detection application.  
The project allows users to upload images in common formats such as **JPEG, PNG, WEBP, HEIC and GIF**, then analyzes the image using multiple classical computer vision and AI-style methods.

The goal of the project is to provide an academic MVP for detecting possible image manipulation signals such as copy-move patterns, local pasted-region inconsistencies, compression artifacts and patch-level visual inconsistencies.

> This project provides an AI-assisted estimation. The result is not a legal or forensic proof.

---

## Features

- iOS application developed with **SwiftUI**
- Backend service developed with **FastAPI**
- PostgreSQL database support for analysis history
- Docker-based backend setup
- Image upload and analysis flow
- Analysis history screen
- Multiple algorithm outputs:
  - ORB
  - AKAZE
  - SIFT
  - SURF
  - CNN-style ELA analysis
  - LSTM-style patch consistency analysis
- Supports multiple image formats:
  - JPEG
  - PNG
  - GIF
  - WEBP
  - HEIC

---

## Screenshots

### Original Image Result

The original flower image is evaluated as authentic because no strong manipulation signal is detected.

<p align="center">
  <img src="docs/screenshots/01_original_flower_result.png" width="260" />
  <img src="docs/screenshots/02_algorithm_results_original.png" width="260" />
</p>

### History Screen

Analyzed images are listed in the history screen.

<p align="center">
  <img src="docs/screenshots/03_history_screen.png" width="260" />
</p>

### Manipulated Image Result

In this example, a bright pasted region was added to the image.  
The AI-style algorithms detect stronger local inconsistency signals.

<p align="center">
  <img src="docs/screenshots/04_manipulated_flower_result.png" width="260" />
  <img src="docs/screenshots/05_algorithm_results_manipulated.png" width="260" />
</p>

---

## Algorithm Overview

| Algorithm | Purpose |
|---|---|
| ORB | Detects keypoints and repeated local visual patterns in the image. |
| AKAZE | Finds nonlinear local features and helps detect duplicated regions. |
| SIFT | Extracts scale-invariant features and compares similar regions. |
| SURF | Detects robust local features for copy-move style manipulation analysis. |
| CNN-style ELA | Examines compression, color, brightness, blur and local region inconsistencies. |
| LSTM-style Patch Analysis | Checks whether neighboring image patches are visually consistent with each other. |

---

## How the Score Works

Each algorithm returns a score between **0 and 100**.

The score does **not** mean “the image is exactly X% fake.”  
Instead, it represents how strongly that algorithm detected suspicious technical signals.

General interpretation:

| Score Range | Meaning |
|---|---|
| 0–39 | Looks Authentic |
| 40–74 | Suspicious |
| 75–100 | Likely Manipulated |

The final score is calculated by combining classical computer vision results and AI-style analysis results.

---

## Project Structure

```text
Venta-AI-Image-Verification/
├── backend/
│   ├── app/
│   │   ├── routers/
│   │   ├── services/
│   │   ├── models/
│   │   └── schemas.py
│   ├── scripts/
│   ├── Dockerfile.surf
│   ├── docker-compose.surf.yml
│   └── requirements-surf.txt
│
├── Venta/
│   ├── App/
│   ├── Components/
│   ├── Models/
│   ├── Services/
│   ├── Utilities/
│   ├── ViewModels/
│   └── Views/
│
└── README.md
```

---

## Backend Setup with Docker

Go to the backend folder:

```bash
cd backend
```

Start the backend and database:

```bash
docker compose -f docker-compose.surf.yml up -d --build
```

Check backend health:

```bash
curl http://127.0.0.1:8000/health
```

Expected response:

```json
{
  "status": "ok",
  "disclaimer": "This result is an AI-assisted estimation and is not a legal or forensic proof."
}
```

---

## SURF Support

SURF requires an OpenCV build with non-free modules enabled.

The Docker-based setup is designed to build OpenCV with:

```text
OPENCV_ENABLE_NONFREE=ON
```

To verify SURF availability:

```bash
docker compose -f docker-compose.surf.yml exec backend python scripts/check_surf.py
```

Expected result:

```text
RESULT: Real SURF is AVAILABLE
```

---

## iOS Setup

Open the iOS project in Xcode and run it on an iOS Simulator.

For the iOS Simulator, the backend URL should be:

```text
http://127.0.0.1:8000
```

For a real iPhone device, use the Mac’s local IP address instead:

```bash
ipconfig getifaddr en0
```

Example:

```text
http://192.168.1.35:8000
```

---

## Demo Flow

Recommended video demo order:

1. Show that the app supports image upload.
2. Upload an original JPEG image.
3. Show the low score and “Looks Authentic” result.
4. Open algorithm details and show ORB, AKAZE, SIFT, SURF, CNN and LSTM results.
5. Upload a manipulated image with a pasted region.
6. Show the higher suspicious score.
7. Upload a GIF file to demonstrate format support.
8. Open the history screen and show saved analysis results.

---

## Notes About GIF Files

GIF files may produce higher technical scores than normal camera photos because they often contain:

- limited color palettes,
- repeated animation frames,
- sharp artificial edges,
- synthetic shapes,
- compression artifacts.

For this reason, GIF analysis is mainly used in this project to demonstrate **format support**, not as the main forensic proof.

---

## Technologies Used

- SwiftUI
- FastAPI
- PostgreSQL
- Docker
- OpenCV
- NumPy
- Pillow
- SQLAlchemy
- Alembic

---

## Disclaimer

This project is developed for academic demonstration purposes.  
The analysis result is an AI-assisted estimation and should not be considered legal, forensic or professional evidence.
