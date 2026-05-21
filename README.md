# Venta: AI Image Verification

Multi-algorithm image forgery detection MVP:

- **Backend** (`backend/`): FastAPI + PostgreSQL service that runs ORB,
  AKAZE, SIFT, SURF, CNN and Xception analysis on an uploaded image and
  persists the result. See [backend/README.md](backend/README.md) for full
  setup instructions.
- **iOS app** (`Venta/` + `Venta.xcodeproj` at the workspace root): SwiftUI 17
  client that lets the user upload an image,
  view the per-algorithm result, and browse their history. The app
  communicates with the backend over HTTPS REST — it never connects to
  PostgreSQL directly.

## End-to-end flow

1. iOS picks an image with `PhotosPicker`.
2. App POSTs `multipart/form-data` to `/api/v1/analysis/upload`.
3. Backend stores the original + thumbnail on disk, runs the analysis
   pipeline, and writes a row to `image_analysis_records`.
4. App displays the result and, later, fetches/deletes records via the
   other `/api/v1/analysis/*` endpoints.

## Graceful degradation

- **SURF** is reported as `unavailable` on OpenCV builds that don't ship
  `xfeatures2d` (most pip wheels).
- **CNN / Xception** are reported as `unavailable` when either TensorFlow
  is not installed or the matching `.h5` file is missing from
  `backend/models/`.
- The overall score is computed from whichever algorithms actually
  completed, with weights renormalised accordingly.

Every analysis response carries the disclaimer:

> This result is an AI-assisted estimation and is not a legal or forensic
> proof.
