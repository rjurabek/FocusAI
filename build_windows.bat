@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: .venv not found. Create it and install requirements first.
    pause
    exit /b 1
)

call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pyinstaller

if not exist "assets\models\face_landmarker.task" (
    echo ERROR: Missing assets\models\face_landmarker.task
    echo Download the MediaPipe model using the README instructions.
    pause
    exit /b 1
)

python -m PyInstaller --noconfirm --clean --windowed --onedir ^
  --name FocusAI ^
  --add-data "assets;assets" ^
  --collect-all mediapipe ^
  --collect-all PySide6 ^
  main.py

if errorlevel 1 (
    echo.
    echo BUILD FAILED. Review the error messages above.
    pause
    exit /b 1
)

echo.
echo BUILD COMPLETE.
echo Your application is: dist\FocusAI\FocusAI.exe
echo Copy the whole dist\FocusAI folder when moving the app to another PC.
pause
