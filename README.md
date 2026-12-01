# FocusAI — Activity Monitor (Windows)

A local-first desktop prototype that estimates visual-attention states and can optionally detect a visible smartphone.

## What it tracks
- **Screen-facing estimate**: face is visible and the initial iris-position heuristic says center.
- **Looking away estimate**: face is visible and the heuristic says left or right.
- **Away from desk**: no face is detected for a short grace period.
- **Phone visible**: optional YOLO detector sees a phone in the webcam frame.
- **Unknown**: tracking is unavailable or evidence is insufficient.

Important: this is not a reliable measure of concentration or productivity. Looking at a screen does not prove studying; looking down may mean reading or writing; a phone may be outside the camera view.

## Setup
Use Python 3.11 on Windows.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Download the MediaPipe Face Landmarker model:

```powershell
New-Item -ItemType Directory -Force assets\models | Out-Null
Invoke-WebRequest `
  -Uri "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task" `
  -OutFile "assets\models\face_landmarker.task"
```

Run the app:

```powershell
python main.py
```

## Optional smartphone detection (YOLO)
Install the optional package:

```powershell
pip install -r requirements-yolo.txt
```

The first run downloads the small `yolo11n.pt` model automatically. Internet access is needed for that first download.

## Using FocusAI
1. Open the **Dashboard** tab.
2. Click **Start FocusAI** to open the webcam and start tracking.
3. Click **Stop FocusAI & save session** to stop tracking, save the session, and release the webcam.
4. Open the **History** tab to see saved daily totals.

The History page groups saved sessions by date and displays:
- Date in `DD.MM.YYYY` format
- Total estimated screen-facing time for that date
- Number of saved sessions

Example: `01.12.2026 | 01:00:00 | 1`

History is saved in SQLite and remains available after closing and reopening the app. Existing session records in the previous database are preserved. The database is stored at `%LOCALAPPDATA%\FocusAI\focusai.db`.

Only the screen-facing estimate is counted as estimated work time. This is a rough camera-based proxy, not a measure of actual work or concentration. Webcam frames are processed locally and are not recorded or uploaded.

## Build a one-click Windows application
1. Make sure `.venv` is created and all requirements are installed.
2. Make sure `assets\models\face_landmarker.task` exists.
3. Double-click `build_windows.bat`.
4. When the build finishes, open `dist\FocusAI\` and run `FocusAI.exe`.

Copy/share the entire `dist\FocusAI` folder, not only the EXE. The executable must be built on Windows for Windows.
