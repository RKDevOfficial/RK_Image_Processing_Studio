# RK Image Processing Studio

A local image editing and batch conversion web application. Project 15 of the RK professional software projects series.

## Features

- Drag-and-drop queue, side-by-side comparison and output size metrics
- Resize with optional aspect ratio preservation, percentage crop, rotation and flips
- Brightness, contrast, saturation and sharpness adjustment
- Grayscale, sepia, invert, blur, OpenCV edge detection and median denoising
- Border-connected uniform background removal with adjustable color tolerance
- PNG, JPEG, WebP and BMP export, adjustable JPEG/WebP quality, and batch ZIP export
- Responsive dark/light interface; no remote services or cloud uploads

## Windows setup

Python 3.14 or another Python version supported by the dependencies is required. Open PowerShell in the project folder and run:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5015. To override the port, set `$env:RK_PORT = '5016'` before launching. The setup script uses the RK external-drive pip cache; adjust that path if your workspace is elsewhere.

## Testing

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
```

32 engine tests passed during development. Five Flask API tests are included; they were skipped in the development environment because Flask was unavailable. The browser UI and Windows dependency installation require local verification.

## Usage

1. Select one or more images (up to ten). Select an image in the queue.
2. Adjust geometry, enhancements, filters or export settings.
3. Click **Apply changes** to compare the original and result.
4. Download the selected result, or use **Export all as ZIP** to apply the same settings to every selected file.

Geometry operations run before enhancement and filters. Crop coordinates are percentages of the original EXIF-oriented image. Background removal is a color-based heuristic, not AI segmentation; it works best with uniform backgrounds. PNG or WebP preserves transparency, whereas JPEG and BMP use a white background. Animated and multipage inputs use their first frame only. Image metadata is not preserved. Some input formats cannot be previewed by browsers but can still be processed. Quality settings do not guarantee a smaller file.

Each input is limited to 20 MiB and 20 megapixels, with at most ten files and a 65 MiB request limit. Batch output is limited to 100 MiB. The application binds to loopback only and has no accounts or public deployment hardening. Use it locally; do not expose it directly to the internet.

## Architecture

- `app.py`: Flask routes and local Waitress entry point
- `core/engine.py`: Pillow, NumPy and OpenCV processing pipeline
- `templates/index.html`: application UI
- `static/`: custom CSS and browser JavaScript
- `tests/`: engine and API tests

Developed for RK Developer Studio.
