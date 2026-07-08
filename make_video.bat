@echo off
setlocal
chcp 65001 >nul
set "PYTHONUTF8=1"

set "PYTHON_EXE=C:\Users\38092\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
set "APP_DIR=%~dp0"

if "%~1"=="" (
  echo Usage:
  echo   make_video.bat "text" "image1.jpg,image2.jpg"
  exit /b 1
)

if "%~2"=="" (
  echo Usage:
  echo   make_video.bat "text" "image1.jpg,image2.jpg"
  exit /b 1
)

cd /d "%APP_DIR%"
"%PYTHON_EXE%" cli.py --input-text "%~1" --input-images "%~2"
exit /b %ERRORLEVEL%
