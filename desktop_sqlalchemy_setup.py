"""
SQLAlchemy configuration for desktop application
This module provides a simplified database configuration for SQLite
"""
import logging
import os
import importlib
import sys
from desktop_config import get_database_url

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def patch_app_module():
    """
    Patch the app.py module before it's imported to remove PostgreSQL-specific settings
    """
    # Get the app.py content
    app_path = os.path.join(os.path.dirname(__file__), 'app.py')
    with open(app_path, 'r') as f:
        content = f.read()
    
    # Replace PostgreSQL-specific connection settings with SQLite-compatible ones
    if 'connect_args' in content:
        logger.info("Patching app.py to remove PostgreSQL-specific settings")
        modified_content = content.replace(
            'app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {', 
            'app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {'
        )
        modified_content = modified_content.replace(
            '    "connect_args": {',
            '    # SQLite compatible settings'
        )
        modified_content = modified_content.replace(
            '        "connect_timeout": 10,',
            '    # removed connect_timeout'
        )
        modified_content = modified_content.replace(
            '        "application_name": "aloha_light_center"',
            '    # removed application_name'
        )
        
        # Write to a temporary file
        temp_path = os.path.join(os.path.dirname(__file__), 'app_desktop.py')
        with open(temp_path, 'w') as f:
            f.write(modified_content)
        
        # Add the directory to sys.path so we can import the patched module
        sys.path.insert(0, os.path.dirname(__file__))
        
        return True
    
    return False

def configure_desktop_database(app):
    """
    Configure the SQLAlchemy database for desktop use with SQLite
    
    Args:
        app: Flask application instance
    """
    # Set the database URI from our config
    db_url = get_database_url()
    app.config["SQLALCHEMY_DATABASE_URI"] = db_url
    logger.info(f"Configuring desktop database: {db_url}")
    
    # Override SQLAlchemy settings for SQLite
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_recycle": 300,
        "pool_pre_ping": True
    }
    
    # Disable modification tracking for better performance
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    
    return app