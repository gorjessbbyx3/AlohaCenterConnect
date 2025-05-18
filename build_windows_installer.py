"""
Build script for creating the Windows installer for Aloha Light Center

This script uses PyInstaller to create a complete Windows application package
that bundles the Python interpreter, all libraries, and application files.
"""
import os
import sys
import subprocess
import shutil
from pathlib import Path

def create_spec_file():
    """Create the PyInstaller spec file for the application"""
    # Get the icon path or use a default if not available
    icon_path = "static/favicon.ico" if os.path.exists("static/favicon.ico") else None
    icon_param = f", icon='{icon_path}'" if icon_path else ""
    
    spec_content = f'''# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['windows_app.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('templates', 'templates'),
        ('static', 'static'),
    ],
    hiddenimports=[
        'flask',
        'flask_sqlalchemy',
        'sqlalchemy',
        'sqlalchemy.ext.declarative',
        'sqlalchemy.orm',
        'werkzeug',
        'jinja2',
        'flask_login',
        'pywebview',
        'webview.platforms.cef',
        'webview.platforms.winforms',
        'routes',
        'routes_pos',
        'routes_pos_enhanced',
        'routes_export',
        'routes_stripe_checkout',
        'routes_onboarding',
        'routes_group_booking',
        'routes_private_booking',
        'models',
    ],
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='AlohaLightCenter',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False{icon_param},
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='AlohaLightCenter',
)
'''
    
    with open('aloha_windows.spec', 'w') as f:
        f.write(spec_content)
    
    print("Created PyInstaller spec file: aloha_windows.spec")
    return True

def run_build():
    """Run the PyInstaller build process"""
    print("Starting build process for Windows application...")
    
    try:
        # Run PyInstaller with the spec file
        subprocess.run(['pyinstaller', 'aloha_windows.spec'], check=True)
        print("\nBuild completed successfully!")
        
        # Create a data directory in the dist folder
        data_dir = Path('dist/AlohaLightCenter/data')
        data_dir.mkdir(exist_ok=True)
        
        print(f"Created data directory: {data_dir}")
        print("\nThe Windows application is available in: dist/AlohaLightCenter/")
        
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error during build: {e}")
        return False
    except Exception as e:
        print(f"Unexpected error: {e}")
        return False

def create_windows_bundle():
    """Create a Windows executable bundle"""
    # Create the spec file
    if not create_spec_file():
        return False
    
    # Build the application
    if not run_build():
        return False
    
    # Copy README and license files
    try:
        shutil.copy('README_WINDOWS.md', 'dist/AlohaLightCenter/README.txt')
        print("Added README to application package")
    except Exception as e:
        print(f"Warning: Could not copy README: {e}")
    
    print("\n==============================================================")
    print("  Windows Application Bundle Created Successfully!")
    print("==============================================================")
    print("Location: dist/AlohaLightCenter/")
    print("To run: dist/AlohaLightCenter/AlohaLightCenter.exe")
    print("\nTo distribute this application:")
    print("1. Create a ZIP file of the 'dist/AlohaLightCenter' folder")
    print("2. Users can extract the ZIP and run the application executable")
    print("3. For a proper installer, use a tool like NSIS or Inno Setup")
    print("==============================================================")
    
    return True

if __name__ == "__main__":
    create_windows_bundle()