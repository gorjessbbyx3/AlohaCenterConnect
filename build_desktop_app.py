"""
Build script for Aloha Light Center Desktop Application

This script packages the application into a Windows executable.
"""
import PyInstaller.__main__
import os
import shutil
from pathlib import Path

def build_app():
    """Build the desktop application"""
    print("Building Aloha Light Center Desktop Application...")
    
    # Clean any previous build
    if os.path.exists("dist"):
        shutil.rmtree("dist")
    if os.path.exists("build"):
        shutil.rmtree("build")
    
    # Copy templates and static folders if they don't exist in the script directory
    if not os.path.exists("templates"):
        shutil.copytree("templates", "desktop_templates")
    if not os.path.exists("static"):
        shutil.copytree("static", "desktop_static")
    
    # Create a data directory
    os.makedirs("desktop_data", exist_ok=True)
    
    # Set PyInstaller arguments
    pyinstaller_args = [
        'desktop_version.py',
        '--name=AlohaLightCenter',
        '--onedir',
        '--windowed',
        '--add-data=templates:templates' if os.path.exists("templates") else '--add-data=desktop_templates:templates',
        '--add-data=static:static' if os.path.exists("static") else '--add-data=desktop_static:static',
        '--add-data=desktop_data:data',
    ]
    
    # Add icon if it exists
    if os.path.exists("static/favicon.ico"):
        pyinstaller_args.append(f'--icon=static/favicon.ico')
    
    # Run PyInstaller
    PyInstaller.__main__.run(pyinstaller_args)
    
    print("\nBuild Complete!")
    print("The application is available in the 'dist/AlohaLightCenter' folder")
    print("You can distribute this folder or create an installer from it.")

if __name__ == "__main__":
    build_app()