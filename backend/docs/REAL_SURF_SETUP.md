# Real SURF Setup Guide

## Overview

SURF (Speeded-Up Robust Features) is a patented algorithm that is **not included** in standard OpenCV pip wheels due to licensing restrictions. The pip-installable `opencv-contrib-python` package includes the `xfeatures2d` module but **does not enable SURF** by default.

If SURF is unavailable, the backend automatically falls back to **KAZE**, which is a similar feature detector that is always available.

This guide explains how to enable **real SURF** support if you need it.

---

## Quick Check

Run the SURF availability checker:

```bash
cd backend
python scripts/check_surf.py
```

If you see `RESULT: Real SURF is AVAILABLE`, you're good to go.

If you see `RESULT: Real SURF is NOT AVAILABLE`, follow the setup instructions below.

---

## Why SURF is Not Available

### Standard pip installation:
```bash
pip install opencv-contrib-python
```

This installs OpenCV **without** the SURF algorithm because:
1. SURF is patented (requires a license for commercial use)
2. OpenCV maintainers distribute pre-built wheels with `OPENCV_ENABLE_NONFREE=OFF`

### What happens at runtime:
- `cv2.xfeatures2d` module exists
- `cv2.xfeatures2d.SURF_create()` **raises an error**
- Backend catches this and falls back to KAZE

---

## Enabling Real SURF

To use real SURF, you must **build OpenCV from source** with the nonfree flag enabled.

### Prerequisites

- CMake 3.15+
- C++ compiler (gcc/clang)
- Python 3.11+
- Git

### Step 1: Clone OpenCV repositories

```bash
git clone https://github.com/opencv/opencv.git
git clone https://github.com/opencv/opencv_contrib.git
cd opencv
git checkout 4.9.0  # or latest stable version
cd ../opencv_contrib
git checkout 4.9.0  # match opencv version
```

### Step 2: Build OpenCV with SURF enabled

```bash
cd opencv
mkdir build && cd build

cmake \
  -D CMAKE_BUILD_TYPE=Release \
  -D CMAKE_INSTALL_PREFIX=/usr/local \
  -D OPENCV_EXTRA_MODULES_PATH=../../opencv_contrib/modules \
  -D OPENCV_ENABLE_NONFREE=ON \
  -D BUILD_opencv_python3=ON \
  -D PYTHON3_EXECUTABLE=$(which python3) \
  -D BUILD_EXAMPLES=OFF \
  ..

make -j$(nproc)
sudo make install
```

**Key flag:** `-D OPENCV_ENABLE_NONFREE=ON` enables patented algorithms like SURF and SIFT.

### Step 3: Verify installation

```bash
python3 -c "import cv2; print(cv2.__version__)"
python3 scripts/check_surf.py
```

You should see:
```
✓ OpenCV installed: 4.9.0
✓ xfeatures2d module found
✓ SURF_create method found
✓ SURF detector created successfully

RESULT: Real SURF is AVAILABLE
```

---

## macOS-specific notes

### Using Homebrew (easier):

```bash
brew install opencv
```

Homebrew's OpenCV formula is compiled with `OPENCV_ENABLE_NONFREE=ON` by default, so SURF should work.

Make sure your Python environment uses the Homebrew-installed OpenCV:

```bash
export PYTHONPATH="/opt/homebrew/lib/python3.11/site-packages:$PYTHONPATH"
```

Or create a virtual environment and link it:

```bash
python3 -m venv venv
source venv/bin/activate
ln -s /opt/homebrew/lib/python3.11/site-packages/cv2 venv/lib/python3.11/site-packages/
```

---

## Docker setup

If you're running the backend in Docker, use a custom Dockerfile:

```dockerfile
FROM python:3.11-slim

# Install build dependencies
RUN apt-get update && apt-get install -y \
    cmake g++ git wget unzip \
    libgtk-3-dev libavcodec-dev libavformat-dev libswscale-dev

# Build OpenCV with nonfree
WORKDIR /tmp
RUN git clone --depth 1 --branch 4.9.0 https://github.com/opencv/opencv.git && \
    git clone --depth 1 --branch 4.9.0 https://github.com/opencv/opencv_contrib.git && \
    cd opencv && mkdir build && cd build && \
    cmake -D CMAKE_BUILD_TYPE=Release \
          -D OPENCV_EXTRA_MODULES_PATH=/tmp/opencv_contrib/modules \
          -D OPENCV_ENABLE_NONFREE=ON \
          -D BUILD_opencv_python3=ON \
          .. && \
    make -j$(nproc) && make install && \
    rm -rf /tmp/opencv /tmp/opencv_contrib

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## Licensing considerations

**SURF is patented.** Using it in a commercial product may require a license from the patent holder.

- **Academic / research use:** Generally allowed
- **Personal projects:** Generally allowed
- **Commercial use:** Check with a lawyer or obtain a license

If you're unsure, stick with the **KAZE fallback**, which is patent-free and works well for most use cases.

---

## Backend behavior

The backend **automatically detects** SURF availability at runtime:

1. **SURF available:**
   - Uses `cv2.xfeatures2d.SURF_create(400)`
   - Returns status `"completed"`
   - Details: `"Real SURF analysis completed."`

2. **SURF unavailable:**
   - Falls back to `cv2.KAZE_create()`
   - Returns status `"fallback"`
   - Details: `"Real SURF is not enabled in this OpenCV build, so KAZE fallback was used."`

No code changes or environment variables are needed. The fallback is **transparent**.

---

## Testing

After building OpenCV with SURF support:

1. Run the checker:
   ```bash
   python scripts/check_surf.py
   ```

2. Start the backend:
   ```bash
   uvicorn app.main:app --reload
   ```

3. Upload an image via the iOS app or API:
   ```bash
   curl -F "device_id=test" -F "file=@photo.jpg" http://127.0.0.1:8000/api/v1/analysis/upload | jq .algorithms
   ```

4. Check the SURF result:
   - If `status: "completed"` and details say "Real SURF", it's working
   - If `status: "fallback"` and details say "KAZE fallback", SURF is not available

---

## Troubleshooting

### "SURF is not available in this OpenCV build"
- You're using a pip-installed wheel. Build from source or use Homebrew on macOS.

### "xfeatures2d module not found"
- You installed `opencv-python` instead of `opencv-contrib-python`
- Uninstall and reinstall:
  ```bash
  pip uninstall opencv-python opencv-contrib-python
  pip install opencv-contrib-python
  ```

### Python can't find the custom OpenCV build
- Make sure the build installed to the correct Python environment
- Check `sys.path`:
  ```bash
  python3 -c "import sys; print('\n'.join(sys.path))"
  ```
- Add the install path to `PYTHONPATH` if needed

### SURF works in Python but not in the backend
- Virtual environment mismatch
- Run the backend with the same Python that passes `check_surf.py`

---

## Summary

- **Default (pip install):** SURF unavailable → KAZE fallback
- **Custom build:** SURF available → Real SURF
- **Fallback is automatic:** No backend changes needed
- **Check availability:** `python scripts/check_surf.py`
- **Read this guide:** Before building from source
