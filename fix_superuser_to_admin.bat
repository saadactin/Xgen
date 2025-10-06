@echo off
echo.
echo ========================================
echo   ActMon Superuser Role Fix Tool
echo ========================================
echo.
echo This script will fix existing superusers by changing their role to 'admin'.
echo This fixes the view-only access issue.
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python and try again.
    pause
    exit /b 1
)

echo Python found. Starting superuser role fix...
echo.

REM Run the fix script
python fix_superuser_to_admin.py

echo.
echo ========================================
echo   Superuser Role Fix Complete
echo ========================================
echo.
echo If successful, your superusers now have full admin rights.
echo.
pause
