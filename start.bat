@echo off
echo Starting Voice of the People...

:: Navigate to the folder containing this bat file (C:\html)
cd /d "%~dp0"

:: Start the FastAPI backend in a new window
:: Tries venv first, falls back to global python if venv not found
echo Starting FastAPI backend on port 8003...
if exist backend\.venv\Scripts\python.exe (
    start cmd /k "cd backend && ..\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 0.0.0.0 --port 8003"
) else (
    start cmd /k "cd backend && python -m uvicorn main:app --reload --host 0.0.0.0 --port 8003"
)

:: Wait for the server to come up (5 seconds is enough for a warm start)
echo Waiting for server to start...
timeout /t 5 /nobreak > nul

:: Open via the SERVER URL so CORS works correctly.
:: Opening index.html as a file:// URL causes "Failed to fetch" on all API calls.
echo Opening http://localhost:8003/ in browser...
start "" "http://localhost:8003/"

echo.
echo Server is running. Close the backend window to stop it.
echo.
