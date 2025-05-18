import os
import json
import sys
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_app_dir():
    """Get the application directory for storing data"""
    if getattr(sys, 'frozen', False):
        # We are running in a bundle
        app_dir = Path(os.path.dirname(sys.executable))
    else:
        # We are running in a normal Python environment
        app_dir = Path.home() / "AlohaLightCenter"
    
    # Create directory if it doesn't exist
    app_dir.mkdir(exist_ok=True)
    return app_dir

def get_config():
    """Get or create application configuration"""
    config_path = get_app_dir() / "config.json"
    
    if config_path.exists():
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading config: {e}")
    
    # Default configuration
    default_config = {
        "database_path": str(get_app_dir() / "aloha_light.db"),
        "first_run": True
    }
    
    # Save default configuration
    try:
        with open(config_path, 'w') as f:
            json.dump(default_config, f, indent=2)
    except Exception as e:
        logger.error(f"Error saving config: {e}")
    
    return default_config

def get_database_url():
    """Get the SQLite database URL for the desktop application"""
    config = get_config()
    return f"sqlite:///{config['database_path']}"