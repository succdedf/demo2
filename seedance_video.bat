@echo off
setlocal
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHON_EXE=C:\Users\38092\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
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
if "%SEEDANCE_MODEL_ID%"=="" (
  "%PYTHON_EXE%" seedance_i2v.py "%~1" "%~2"
) else (
  "%PYTHON_EXE%" seedance_i2v.py "%~1" "%~2" --model "%SEEDANCE_MODEL_ID%"
)
exit /b %ERRORLEVEL%
