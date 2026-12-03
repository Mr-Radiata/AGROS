@echo off
setlocal
cd /d "%~dp0"
set PORT=8878
set APP_ENV=development
set AGROS_DEMO_ENABLED=1
set HTTPS_ONLY=0
if not exist .venv\Scripts\python.exe (
  python -m venv .venv || goto fail
)
.venv\Scripts\python.exe -c "import flask, sqlalchemy, waitress, celery, pystac_client, rasterio, alembic, psycopg" >nul 2>&1
if errorlevel 1 (
  .venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
)
echo AGROS PROFILE v3 - http://127.0.0.1:8878/
echo Demo: demo@agros.example
if not defined AGROS_DEMO_PASSWORD echo Demo password: AgrosDemo2026!
.venv\Scripts\python.exe preview.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Server ishga tushmadi. Yuqoridagi xatoni tekshiring.
pause
exit /b 1
