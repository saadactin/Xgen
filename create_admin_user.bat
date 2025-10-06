@echo off
echo.
echo ========================================
echo   ActMon Admin User Creation Tool
echo ========================================
echo.
echo This script will help you create an admin user with proper permissions.
echo.

REM Check if Python is available
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python and try again.
    pause
    exit /b 1
)

echo Python found. Starting admin user creation...
echo.

REM Run the Django management command
python manage.py create_admin_user

echo.
echo ========================================
echo   Admin User Creation Complete
echo ========================================
echo.
echo If successful, you can now:
echo   - Log in with your new admin account
echo   - Access the admin panel at /admin/
echo   - Run server addition scripts
echo   - Manage users and system settings
echo.
pause
