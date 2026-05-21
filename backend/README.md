# Vanta Image Forgery Backend

FastAPI + PostgreSQL service that powers the **Venta: AI Image Verification** iOS app.
It accepts an image upload, runs a multi-algorithm forgery pipeline
(ORB, AKAZE, SIFT, SURF, CNN, LSTM), and persists the result.
The iOS client only talks to this HTTP API — it never connects to Postgres directly.

## Highlights

- Graceful degradation: every algorithm reports `unavailable` or `fallback` instead of crashing
  if its dependency is missing (SURF without `xfeatures2d` falls back to KAZE).
- Lightweight AI-style analysis: CNN-style ELA and LSTM-style patch consistency analysis
  do not require TensorFlow or heavy model files.
- Originals + 256 px JPEG thumbnails saved on disk under `uploads/`.
- PostgreSQL only stores file paths and metadata, not the binary image data.
- 10 MB upload limit, sanitized file names, allow-listed file extensions.
- Disclaimer string included in every analysis response.

## 1. Prerequisites

- Python 3.11 (3.12 also works)
- PostgreSQL 13+
- macOS or Linux (the OpenCV wheel ships with the necessary native bits)

## 2. Install dependencies

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### Optional: enable AI models (not required for MVP)

The current MVP includes lightweight, TensorFlow-free implementations for CNN and LSTM analysis:
- **CNN**: Error Level Analysis (ELA) using JPEG compression artifacts
- **LSTM**: Patch consistency analysis using patch-level features

If you want to add heavy AI models in the future:

```bash
pip install -r requirements-ai.txt
```

Then drop the `.h5` weight files into `backend/models/`:

- `cnn_forgery_model.h5`
- `lstm_forgery_model.h5`

When TensorFlow is not installed _or_ the file is missing, the lightweight
implementations are used by default.

## 3. Configure environment

```bash
cp .env.example .env
# then edit .env to match your local Postgres user/password/host
```

Key variables:

| Variable | Default | Notes |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg2://vanta:vanta@localhost:5432/vanta` | SQLAlchemy URL |
| `UPLOADS_DIR` | `uploads` | Where originals & thumbs are written |
| `MODELS_DIR` | `models` | Where `.h5` files live |
| `MAX_UPLOAD_BYTES` | `10485760` | 10 MB |
| `ALLOWED_EXTENSIONS` | `jpg,jpeg,png,gif,heic,heif,webp` | Comma-separated |
| `CORS_ORIGINS` | `*` | Comma-separated origins; use real origins in prod |
| `DISCLAIMER` | (long text) | Returned with every response |
| `PUBLIC_BASE_URL` | _empty_ | Set when fronted by a reverse proxy |

## 4. Prepare PostgreSQL

```bash
# As an admin user
createuser --pwprompt vanta          # password: vanta (matches .env.example)
createdb --owner=vanta vanta
```

…or with `psql`:

```sql
CREATE USER vanta WITH PASSWORD 'vanta';
CREATE DATABASE vanta OWNER vanta;
```

## 5. Run database migrations

```bash
alembic upgrade head
```

This creates the `image_analysis_records` table and indexes.

## 6. Run the backend

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Sanity check:

```bash
curl http://127.0.0.1:8000/health
```

The interactive OpenAPI docs are at `http://127.0.0.1:8000/docs`.

## 7. API summary

| Method | Path | Notes |
|---|---|---|
| `POST` | `/api/v1/analysis/upload` | Multipart `file` + `device_id` |
| `GET`  | `/api/v1/analysis/history?device_id=...` | Latest summaries |
| `GET`  | `/api/v1/analysis/{analysis_id}` | Full detail |
| `DELETE` | `/api/v1/analysis/{analysis_id}` | Delete one |
| `DELETE` | `/api/v1/analysis/history?device_id=...` | Delete all for device |
| `GET`  | `/uploads/originals/<file>` | Static original |
| `GET`  | `/uploads/thumbnails/<file>` | Static thumbnail |

A quick smoke test:

```bash
curl -F "device_id=demo-device" \
     -F "file=@/path/to/photo.jpg" \
     http://127.0.0.1:8000/api/v1/analysis/upload | jq
```

## 8. Run the iOS app

The Xcode project is at the workspace root (`Venta: AI Image Verification.xcodeproj`).
Open it in Xcode 15+, select an iOS 17 simulator and **Run**.

In the running app:

1. Go to **Settings** → set **API base URL**.
   - On the iOS Simulator use `http://127.0.0.1:8000` (loopback is exempt from ATS).
   - On a physical device use your Mac's LAN IP, e.g. `http://192.168.1.42:8000`
     (the Debug build keeps `NSAllowsArbitraryLoads = YES` so this works; in
     Release only `NSAllowsLocalNetworking = YES` is kept — adjust as needed).
2. Open **Analyze**, pick an image, tap **Analyze image**.
3. The **Result** screen shows the overall score, decision badge, image
   metadata, per-algorithm cards and the disclaimer.
4. **History** lists past analyses. Swipe a row to delete it, or use
   **Settings → Clear all history** to wipe the device's data.

## 9. Project structure

```
backend/
├─ app/
│  ├─ main.py                       # FastAPI factory, CORS, /uploads mount
│  ├─ config.py                     # pydantic-settings, paths
│  ├─ database.py                   # SQLAlchemy engine + session
│  ├─ models/analysis_record.py     # ORM model
│  ├─ schemas/analysis_schema.py    # Pydantic DTOs
│  ├─ routers/analysis_router.py    # 5 HTTP endpoints
│  ├─ services/
│  │  ├─ image_storage_service.py   # save / delete originals + thumbs
│  │  ├─ metadata_service.py        # Pillow → BGR numpy + metadata
│  │  ├─ feature_analysis_service.py# ORB / AKAZE / SIFT / SURF
│  │  ├─ ai_analysis_service.py     # CNN (ELA) / LSTM (Patch)
│  │  └─ score_service.py           # weighted overall + decision
│  └─ utils/image_utils.py
├─ alembic/                         # alembic.ini, env.py, versions/
├─ uploads/{originals,thumbnails}/  # runtime data
├─ models/                          # drop .h5 files here
├─ requirements.txt
├─ requirements-ai.txt              # optional TensorFlow
└─ .env.example
```

## 10. Algorithm details

### Classical feature detectors (ORB, AKAZE, SIFT, SURF)

These are real OpenCV feature detection algorithms used in computer vision:

- **ORB** (Oriented FAST and Rotated BRIEF): Fast binary descriptor, always available in OpenCV
- **AKAZE** (Accelerated KAZE): Fast and robust local feature detector, always available
- **SIFT** (Scale-Invariant Feature Transform): Classic feature detector, available in most OpenCV builds
- **SURF** (Speeded Up Robust Features): Patented algorithm in `xfeatures2d` module

**SURF/KAZE fallback**: SURF is only available in OpenCV builds with the nonfree `xfeatures2d` module.
Most pip-installed OpenCV wheels do not include it. When SURF is unavailable, the backend automatically
falls back to **KAZE** (a similar feature detector) and returns status `"fallback"` with a clear message.
The iOS app displays fallback results with an orange badge.

**Enabling real SURF**: To use real SURF instead of the KAZE fallback:
1. Run `python scripts/check_surf.py` to check if SURF is available
2. If SURF is not available, see `docs/REAL_SURF_SETUP.md` for instructions on building OpenCV with SURF support
3. Real SURF requires building OpenCV from source with `OPENCV_ENABLE_NONFREE=ON`

The backend will automatically use real SURF if available, or KAZE fallback if not.
Details messages clearly indicate which was used:
- Real SURF: `"Real SURF analysis completed."`
- Fallback: `"Real SURF is not enabled in this OpenCV build, so KAZE fallback was used."`

The forgery score is computed from keypoint density: images with unusual density patterns
(too sparse or too dense) get higher forgery scores.

### Lightweight AI-style analysis (CNN, LSTM)

These are lightweight, academic MVP implementations that do not require TensorFlow:

- **CNN (Error Level Analysis)**: Analyzes JPEG compression artifacts by comparing the original image
  with a re-compressed version. Manipulated regions often show different compression error patterns.
  This simulates a CNN-style feature extraction without requiring a trained model.

- **LSTM (Patch Consistency Analysis)**: Splits the image into horizontal patches and analyzes consistency
  of brightness, contrast, edge density, and noise levels across the sequence. Forgeries often show
  inconsistent patch characteristics. This simulates LSTM-style sequence analysis without requiring a
  trained model.

Both methods return real numerical scores based on actual image analysis, not random placeholders.
They are suitable for academic MVP purposes and demonstrate AI-style approaches to forgery detection.

**Important**: These are estimation methods for academic demonstration. Results are not forensic or legal proof.
The disclaimer included in every API response reinforces this: *"This result is an AI-assisted estimation
and is not a legal or forensic proof."*

## 11. Notes & limitations

- Heuristic scoring is intentionally simple for classical feature detectors.
  The CNN/LSTM implementations are lightweight academic MVP methods that demonstrate
  AI-style analysis without requiring TensorFlow or trained model weights.
- The disclaimer is part of the API contract: every analysis response carries
  `"This result is an AI-assisted estimation and is not a legal or forensic
  proof."`.
- This MVP intentionally omits authentication. If you deploy publicly, put
  Vanta behind a reverse proxy with auth and tighten `CORS_ORIGINS`.
