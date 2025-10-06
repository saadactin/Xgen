#!/usr/bin/env python3
"""
ActMon Deployment Verification Script

This script verifies that ActMon is properly configured and ready for deployment.
"""

import os
import sys
import django
from pathlib import Path

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'actmon.settings')
django.setup()

def print_status(message, status="INFO"):
    colors = {
        "INFO": "\033[94m",  # Blue
        "SUCCESS": "\033[92m",  # Green
        "WARNING": "\033[93m",  # Yellow
        "ERROR": "\033[91m",  # Red
        "END": "\033[0m"  # End color
    }
    
    symbols = {
        "INFO": "ℹ️",
        "SUCCESS": "✅",
        "WARNING": "⚠️",
        "ERROR": "❌"
    }
    
    print(f"{colors.get(status, '')}{symbols.get(status, '')} {message}{colors['END']}")

def check_python_version():
    """Check Python version compatibility"""
    version = sys.version_info
    if version.major == 3 and version.minor >= 8:
        print_status(f"Python {version.major}.{version.minor}.{version.micro} - Compatible", "SUCCESS")
        return True
    else:
        print_status(f"Python {version.major}.{version.minor}.{version.micro} - Requires Python 3.8+", "ERROR")
        return False

def check_django_setup():
    """Check Django configuration"""
    try:
        from django.conf import settings
        from django.core.management import execute_from_command_line
        
        print_status("Django configuration loaded successfully", "SUCCESS")
        
        # Check database connection
        from django.db import connection
        connection.ensure_connection()
        print_status("Database connection successful", "SUCCESS")
        
        return True
    except Exception as e:
        print_status(f"Django setup error: {str(e)}", "ERROR")
        return False

def check_required_packages():
    """Check if all required packages are installed"""
    required_packages = [
        'django',
        'pandas',
        'numpy',
        'scikit-learn',
        'pyodbc',
        'python-decouple',
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print_status(f"Package '{package}' installed", "SUCCESS")
        except ImportError:
            print_status(f"Package '{package}' missing", "ERROR")
            missing_packages.append(package)
    
    return len(missing_packages) == 0

def check_directory_structure():
    """Check if required directories exist"""
    required_dirs = [
        'static',
        'media',
        'ml_models',
        'templates',
        'database_monitoring',
        'monitoring',
    ]
    
    all_exist = True
    base_path = Path('.')
    
    for dir_name in required_dirs:
        dir_path = base_path / dir_name
        if dir_path.exists():
            print_status(f"Directory '{dir_name}' exists", "SUCCESS")
        else:
            print_status(f"Directory '{dir_name}' missing", "ERROR")
            all_exist = False
    
    return all_exist

def check_ml_system():
    """Check ML system functionality"""
    try:
        from database_monitoring.ml.ml_service import MLService
        from database_monitoring.models import DatabaseServer
        
        ml_service = MLService()
        print_status("ML service initialized successfully", "SUCCESS")
        
        # Check if there are any servers to test
        servers = DatabaseServer.objects.all()
        if servers.exists():
            print_status(f"Found {servers.count()} database server(s) configured", "SUCCESS")
        else:
            print_status("No database servers configured yet", "WARNING")
        
        return True
    except Exception as e:
        print_status(f"ML system error: {str(e)}", "ERROR")
        return False

def check_management_commands():
    """Check if custom management commands are available"""
    commands_to_check = [
        'clear_ml_cache',
        'clean_duplicate_queries',
        'fix_ml_compatibility',
        'auto_retrain_ml',
        'collect_metrics',
    ]
    
    all_available = True
    
    for command in commands_to_check:
        try:
            from django.core.management import get_commands
            commands = get_commands()
            
            if command in commands:
                print_status(f"Management command '{command}' available", "SUCCESS")
            else:
                print_status(f"Management command '{command}' not found", "ERROR")
                all_available = False
        except Exception as e:
            print_status(f"Error checking command '{command}': {str(e)}", "ERROR")
            all_available = False
    
    return all_available

def check_environment_configuration():
    """Check environment configuration"""
    env_file = Path('.env')
    
    if env_file.exists():
        print_status(".env file exists", "SUCCESS")
        
        # Check for critical settings
        with open(env_file, 'r') as f:
            content = f.read()
            
        critical_settings = ['SECRET_KEY', 'DEBUG', 'ALLOWED_HOSTS']
        for setting in critical_settings:
            if setting in content:
                print_status(f"Environment setting '{setting}' configured", "SUCCESS")
            else:
                print_status(f"Environment setting '{setting}' missing", "WARNING")
    else:
        print_status(".env file not found - using default settings", "WARNING")
    
    return True

def check_static_files():
    """Check static files setup"""
    static_dir = Path('static')
    
    if static_dir.exists():
        css_files = list(static_dir.glob('**/*.css'))
        js_files = list(static_dir.glob('**/*.js'))
        
        print_status(f"Static directory exists with {len(css_files)} CSS and {len(js_files)} JS files", "SUCCESS")
        return True
    else:
        print_status("Static directory not found - run 'collectstatic'", "WARNING")
        return False

def run_verification():
    """Run all verification checks"""
    print("🔍 ActMon Deployment Verification")
    print("=" * 50)
    
    checks = [
        ("Python Version", check_python_version),
        ("Django Setup", check_django_setup),
        ("Required Packages", check_required_packages),
        ("Directory Structure", check_directory_structure),
        ("ML System", check_ml_system),
        ("Management Commands", check_management_commands),
        ("Environment Configuration", check_environment_configuration),
        ("Static Files", check_static_files),
    ]
    
    results = []
    
    for check_name, check_function in checks:
        print(f"\n📋 Checking {check_name}:")
        try:
            result = check_function()
            results.append((check_name, result))
        except Exception as e:
            print_status(f"Unexpected error in {check_name}: {str(e)}", "ERROR")
            results.append((check_name, False))
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 Verification Summary:")
    print("=" * 50)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for check_name, result in results:
        status = "SUCCESS" if result else "ERROR"
        print_status(f"{check_name}: {'PASSED' if result else 'FAILED'}", status)
    
    print(f"\n🎯 Overall: {passed}/{total} checks passed")
    
    if passed == total:
        print_status("🎉 All checks passed! ActMon is ready for deployment.", "SUCCESS")
        return True
    else:
        print_status(f"❌ {total - passed} check(s) failed. Please address the issues above.", "ERROR")
        return False

if __name__ == "__main__":
    success = run_verification()
    sys.exit(0 if success else 1) 