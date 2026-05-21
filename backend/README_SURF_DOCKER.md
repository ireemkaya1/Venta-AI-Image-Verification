# Running the Backend with Real SURF (Docker)

This guide explains how to run the Vanta backend inside Docker with real SURF
support. SURF is a patented algorithm that is disabled in all standard
`opencv-contrib-python` pip wheels. The provided `Dockerfile.surf` builds
OpenCV 4.10.0 from source with `OPENCV_ENABLE_NONFREE=ON`, which enables
`cv2.xfeatures2d.SURF_create()` for real.

---

## Prerequisites

- Docker Engine 24+ (with BuildKit enabled by default)
- Docker Compose v2 (`docker compose` — not `docker-compose`)
- ~4 GB free disk space (OpenCV build artifacts)
- ~20–40 min build time on first run (OpenCV compiles from source)

---

## Quick start

```bash
cd backend
docker compose -f docker-compose.surf.yml up --build
```

This will:
1. Build a two-stage Docker image:
   - Stage 1 compiles OpenCV 4.10.0 with SURF enabled
   - Stage 2 copies the compiled `.so` into a slim runtime image
2. Verify SURF works during the image build (`RUN python scripts/check_surf.py`)
   — the build **fails** if SURF is not functional
3. Start a PostgreSQL 16 container
4. Run `alembic upgrade head` to apply database migrations
5. Start the FastAPI backend on port 8000

The backend starts with `SURF_MODE=production`, which means:
- Real `cv2.xfeatures2d.SURF_create()` is used for every analysis
- There is **no silent KAZE fallback** — any SURF failure returns `status=error`
- `validate_surf_at_startup()` is called before the first request is served

---

## Verify SURF is working

After the containers are up, run the check script inside the backend container:

```bash
docker compose -f docker-compose.surf.yml exec backend python scripts/check_surf.py
```

Expected output:

```
============================================================
OpenCV SURF Availability Check
============================================================
✓ OpenCV installed: 4.10.0
✓ xfeatures2d module found
✓ SURF_create method found
✓ SURF detector created successfully
✓ detectAndCompute OK (blank image: 0 keypoints)

============================================================
RESULT: Real SURF is AVAILABLE ✓
============================================================

The backend will report: status=completed, details='Real SURF analysis completed.'
```

---

## Test an upload end-to-end

```bash
curl -s \
  -F "device_id=test-device" \
  -F "file=@/path/to/your/photo.jpg" \
  http://127.0.0.1:8000/api/v1/analysis/upload | python3 -m json.tool
```

Look for the SURF entry in the `algorithms` array:

```json
{
  "name": "SURF",
  "status": "completed",
  "score": 12.5,
  "details": "Real SURF analysis completed."
}
```

---

## iOS app configuration

### Simulator

The iOS simulator and the Docker backend run on the same machine. Use:

```
http://127.0.0.1:8000
```

Set this as `baseURL` in your iOS app settings / `APIClient` configuration.

### Physical device

Your iPhone must be on the same Wi-Fi network as your Mac. Use your Mac's local
IP address (find it in System Settings → Network):

```
http://192.168.x.x:8000
```

> **ATS note**: For plain `http://` URLs you must add an App Transport Security
> exception in `Info.plist`. For production, put the backend behind an
> HTTPS reverse proxy (nginx, Caddy, etc.) and use `https://`.

---

## Stopping the containers

```bash
docker compose -f docker-compose.surf.yml down
```

To also remove the PostgreSQL data volume:

```bash
docker compose -f docker-compose.surf.yml down -v
```

---

## Rebuilding after code changes

The `uploads/` folder is bind-mounted so file changes there are immediate.
For Python code changes:

```bash
docker compose -f docker-compose.surf.yml up --build backend
```

This rebuilds only the backend image (OpenCV is cached in the builder stage
unless the Dockerfile changes).

---

## Environment variables

All variables are set in `docker-compose.surf.yml`. The key ones:

| Variable | Value in Docker | Notes |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg2://vanta:vanta@postgres:5432/vanta` | Points to the `postgres` service |
| `SURF_MODE` | `production` | Enables strict SURF — no silent fallback |
| `UPLOADS_DIR` | `uploads` | Bind-mounted to `./uploads` on the host |
| `CORS_ORIGINS` | `*` | Restrict to specific origins in production |

---

## SURF mode behaviour summary

| Environment | `SURF_MODE` | SURF available | Result |
|---|---|---|---|
| Docker (this guide) | `production` | yes | `status=completed`, `details='Real SURF analysis completed.'` |
| Docker (this guide) | `production` | no | Startup fails loudly with `RuntimeError` |
| Local pip install | _(unset)_ | no | `status=fallback`, KAZE used transparently |
| Local pip install | _(unset)_ | yes | `status=completed`, real SURF used |

---

## Troubleshooting

### Build takes very long
OpenCV compilation can take 20–40 minutes. This is normal on the first build.
Subsequent builds use Docker's layer cache and are much faster.

### Build fails at SURF check step
```
AssertionError: xfeatures2d missing
```
This means the CMake flags were not applied correctly. Check that
`OPENCV_ENABLE_NONFREE=ON` and `OPENCV_EXTRA_MODULES_PATH` are set in the
`cmake` command inside `Dockerfile.surf`.

### `python3 -m json.tool` shows SURF as `status=error`
This should not happen if the image built successfully. Run:
```bash
docker compose -f docker-compose.surf.yml exec backend python scripts/check_surf.py
```
and check the output for clues.

### Port 5432 already in use
You have a local PostgreSQL running. Either stop it, or change the host port
mapping in `docker-compose.surf.yml`:
```yaml
ports:
  - "5433:5432"   # map to 5433 on the host
```

### iOS app cannot connect
- Simulator: use `http://127.0.0.1:8000`
- Physical device: use your Mac's LAN IP, add ATS exception for plain HTTP
- Verify the backend is running: `curl http://127.0.0.1:8000/health`

---

## File reference

| File | Purpose |
|---|---|
| `Dockerfile.surf` | Two-stage Docker build: OpenCV from source → slim runtime |
| `docker-compose.surf.yml` | Orchestrates backend + PostgreSQL |
| `requirements-surf.txt` | Python deps without opencv packages (cv2 is compiled in image) |
| `scripts/check_surf.py` | Checks SURF availability; exits 1 if not working |
| `docs/REAL_SURF_SETUP.md` | Manual build instructions (without Docker) |
