# Aloha Light Center - Desktop Application Instructions

## Overview
This is a desktop version of the Aloha Light Center Management System that can be installed and run directly on Windows computers without needing a web server or database server. All data is stored locally on your computer.

## Installation Instructions

### For End Users
1. Download the latest AlohaLightCenter.zip file from the release page
2. Extract all files to a location on your computer (e.g., C:\Program Files\AlohaLightCenter)
3. Run the AlohaLightCenter.exe file to start the application
4. On first run, you'll need to create an admin account

### For Developers (Building from Source)
1. Make sure you have Python 3.9+ installed
2. Install the required packages: `pip install flask flask-sqlalchemy flask-login pywebview pyinstaller`
3. Run `python build_desktop_app.py` to create the Windows executable
4. The packaged application will be in the `dist/AlohaLightCenter` folder

## Using the Application

### First-time Setup
The first time you run the application, you'll see a setup screen where you need to:
1. Create an admin username and password
2. Enter your email address
3. The system will automatically create sample rooms and services to get you started

### Key Features Available in Desktop Version
- Appointment scheduling and management
- Room and service management
- Client records
- Basic reporting

### Data Storage
All your data is stored locally in a SQLite database in the `data` folder within the application directory. You should back up this folder regularly.

## Important Notes
- This desktop version is designed for single-user or small office use
- For multi-user access, consider using the web-based version
- The Calendly integration is not available in the desktop version
- Make regular backups of the data folder to prevent data loss

## Troubleshooting
If the application doesn't start:
1. Make sure all files were extracted from the zip file
2. Check that you have administrator rights on your computer
3. Try running the application as administrator (right-click, "Run as administrator")
4. If you see an error about missing DLLs, you may need to install the Microsoft Visual C++ Redistributable