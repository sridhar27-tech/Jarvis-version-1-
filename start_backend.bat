@echo off
echo ====================================
echo   JARVIS Backend Server Startup
echo ====================================
echo.

cd backend

echo Activating virtual environment...
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
) else (
    echo Warning: Virtual environment not found
    echo Using system Python...
)

echo.
echo Starting JARVIS backend server...
python main.py

pause
