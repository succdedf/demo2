@echo off
setlocal
chcp 65001 >nul
set "PYTHONUTF8=1"
set "APP_DIR=%~dp0"

cd /d "%APP_DIR%"
python --version >nul 2>nul
if errorlevel 1 (
  echo Python is not installed or not added to PATH.
  echo Please install Python 3.10+ and run: pip install -r requirements.txt
  exit /b 1
)

python -m uvicorn api_server:app --host 0.0.0.0 --port 8000
exit /b %ERRORLEVEL%
