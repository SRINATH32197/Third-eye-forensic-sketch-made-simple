@echo off
echo ========================================
echo   Starting Backend API (No VenV)
echo ========================================
echo.
echo Deactivating venv...
call venv\Scripts\deactivate.bat 2>nul
echo.
echo Starting API server...
echo.
python api_demo.py
