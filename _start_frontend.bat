@echo off
title Pneumonia Detector - Frontend
cd /d "C:\Users\mhsin\Desktop\pneumonia-detector\frontend"
echo.
echo Frontend server starting on http://localhost:3000
echo Press Ctrl+C to stop.
echo.
call npm run dev:no-reload
pause
