@echo off
title SuperStore Management System - Setup
echo ========================================
echo   SuperStore Management System Setup
echo ========================================
echo.
echo This will install the application to:
echo   %%ProgramFiles%%\SuperStore
echo.
echo Shortcuts will be created on:
echo   - Desktop
echo   - Start Menu
echo.
pause
echo.
echo Running installer (administrator privileges required)...
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1"
if %errorlevel% neq 0 (
    echo.
    echo Installation failed or was cancelled.
    pause
    exit /b 1
)
pause
