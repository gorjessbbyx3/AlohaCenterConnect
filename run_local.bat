@echo off
echo ========================================
echo    Aloha Light Center - Local Server
echo ========================================
echo.
echo Starting the application on localhost:5000
echo Your data will be stored locally on your computer
echo.

REM Set environment variables for local SQLite database
set DATABASE_URL=sqlite:///aloha_light_local.db
set SESSION_SECRET=local_app_secret_key
set CALENDLY_ENABLED=false

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or newer from https://python.org
    pause
    exit /b 1
)

REM Check if required packages are installed
echo Checking dependencies...
python -c "import flask, flask_sqlalchemy" >nul 2>&1
if errorlevel 1 (
    echo Installing required packages...
    pip install flask flask-sqlalchemy flask-login werkzeug
    if errorlevel 1 (
        echo ERROR: Failed to install packages
        pause
        exit /b 1
    )
)

REM Start the application
echo.
echo Starting Aloha Light Center...
echo.
echo The application will be available at: http://localhost:5000
echo Your database file will be saved as: aloha_light_local.db
echo.
echo Press Ctrl+C to stop the server
echo.

python -c "
import os
from pathlib import Path

# Set up local environment
os.environ['DATABASE_URL'] = 'sqlite:///aloha_light_local.db'
os.environ['SESSION_SECRET'] = 'local_app_secret_key'
os.environ['CALENDLY_ENABLED'] = 'false'

# Import and run the main application
from app import app, db
import models

# Create tables if they don't exist
with app.app_context():
    db.create_all()
    print('Database initialized successfully!')

# Import all routes
import routes
import api_routes
try:
    import routes_pos
    import routes_pos_enhanced
    import routes_export
except ImportError as e:
    print(f'Optional module not found: {e}')

print('Starting server on http://localhost:5000')
print('Press Ctrl+C to stop the server')
app.run(host='0.0.0.0', port=5000, debug=True)
"

pause