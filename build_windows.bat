
@echo off
title FocusAI - Windows Build
cd /d "%~dp0"

echo ==================================
echo       FocusAI Windows Builder
echo ==================================

REM 1. Create virtual environment
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
)

REM 2. Activate environment
call .venv\Scripts\activate.bat

if errorlevel 1 goto error

REM 3. Upgrade pip
python -m pip install --upgrade pip
if errorlevel 1 goto error

REM 4. Install YOLO dependencies
echo Installing YOLO and dependencies...
python -m pip install -r requirements-yolo.txt
if errorlevel 1 goto error

REM 5. Verify YOLO
python -c "from ultralytics import YOLO; print('YOLO installed successfully')"
if errorlevel 1 goto error

REM 6. Install PyInstaller
python -m pip install pyinstaller
if errorlevel 1 goto error

REM 7. Build application
echo Building FocusAI with YOLO...

python -m PyInstaller --noconfirm --clean --windowed --onedir ^
--name FocusAI ^
--add-data "assets;assets" ^
--collect-all mediapipe ^
--collect-all PySide6 ^
--collect-all ultralytics ^
--collect-all torch ^
--collect-all torchvision ^
main.py

if errorlevel 1 goto error

echo.
echo ==================================
echo BUILD COMPLETED SUCCESSFULLY
echo Check dist\FocusAI\FocusAI.exe
echo ==================================
pause
exit /b 0

:error
echo.
echo BUILD FAILED. Check the error above.
pause
exit /b 1
