@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo   Starting KisanMitra (Backend + Frontend)
echo ============================================

if not exist "backend\.venv\Scripts\uvicorn.exe" (
    echo [ERROR] Python virtual environment not found at backend\.venv
    echo Run: python -m venv backend\.venv ^&^& backend\.venv\Scripts\pip.exe install -r backend\requirements-ml.txt
    pause
    exit /b 1
)

if not exist "frontend\node_modules" (
    echo [INFO] Installing frontend dependencies...
    pushd frontend
    call npm install
    popd
)

echo [1/2] Launching FastAPI backend on http://127.0.0.1:8000 ...
start "KisanMitra Backend" /D "%~dp0" cmd /k "backend\.venv\Scripts\uvicorn.exe backend.main:app --reload --host 127.0.0.1 --port 8000"

echo [2/2] Launching React Vite frontend on http://localhost:5173 ...
start "KisanMitra Frontend" /D "%~dp0frontend" cmd /k "npm run dev"

timeout /t 3 /nobreak >nul
start "" "http://localhost:5173"

echo.
echo KisanMitra is starting in two terminal windows:
echo   - Frontend: http://localhost:5173
echo   - Backend API Docs: http://127.0.0.1:8000/docs
echo.
endlocal
