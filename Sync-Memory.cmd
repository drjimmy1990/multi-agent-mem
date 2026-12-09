@echo off
title Multi-Agent Memory Sync
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Sync-Memory.ps1" %*
echo.
pause
