@echo off
setlocal
chcp 65001 >nul
set "PYTHONUTF8=1"
set "APP_DIR=%~dp0"

if "%~1"=="" (
  echo Usage:
  echo   seedance_video.bat "text" "image1.jpg,image2.jpg"
  exit /b 1
)

if "%~2"=="" (
  echo Usage:
  echo   seedance_video.bat "text" "image1.jpg,image2.jpg"
  exit /b 1
)

cd /d "%APP_DIR%"
python --version >nul 2>nul
if errorlevel 1 (
  echo Python is not installed or not added to PATH.
  echo Please install Python 3.10+ and run: pip install -r requirements.txt
  exit /b 1
)

if "%SEEDANCE_MODEL_ID%"=="" (
  python seedance_i2v.py "%~1" "%~2"
) else (
  python seedance_i2v.py "%~1" "%~2" --model "%SEEDANCE_MODEL_ID%"
)
exit /b %ERRORLEVEL%
