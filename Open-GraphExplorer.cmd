@echo off
title Memory Graph Explorer (On-Demand)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Open-GraphExplorer.ps1" %*
if errorlevel 1 (
  echo.
  echo Graph Explorer exited with an error. Press any key to close...
  pause >nul
)
