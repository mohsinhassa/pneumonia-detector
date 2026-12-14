@echo off
title Pneumonia Detector - Backend
cd /d "C:\Users\mhsin\Desktop\pneumonia-detector\backend"
call venv\Scripts\activate.bat
echo.
echo Backend server starting on http://localhost:8000
echo Press Ctrl+C to stop.
echo.
uvicorn app:app --reload --port 8000
pause
