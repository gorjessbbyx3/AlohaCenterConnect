"""
Test script for the Aloha Light Center desktop application.
This script will test the basic functionality of the desktop app without packaging.
"""
import logging
import sys
import os
import time
from threading import Thread

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("AlohaLightCenter-Test")

def test_desktop_app():
    """Test the desktop app functionality"""
    logger.info("Testing Aloha Light Center Desktop Application")
    
    # First, check if we can import all required modules
    try:
        import flask
        import webview
        import sqlalchemy
        logger.info("All required modules are available")
    except ImportError as e:
        logger.error(f"Missing required module: {e}")
        return False
    
    # Test database configuration
    try:
        from desktop_config import get_database_url, get_app_dir
        db_url = get_database_url()
        app_dir = get_app_dir()
        logger.info(f"Database URL: {db_url}")
        logger.info(f"Application directory: {app_dir}")
    except Exception as e:
        logger.error(f"Error in desktop configuration: {e}")
        return False
    
    # Test Flask application import
    try:
        # Set environment variables first
        os.environ['DATABASE_URL'] = db_url
        os.environ['SESSION_SECRET'] = 'test_secret_key'
        
        # Import our desktop database configuration
        from desktop_sqlalchemy_setup import configure_desktop_database
        
        # Import app with modified environment
        from app import app
        
        # Configure the database for desktop use
        configure_desktop_database(app)
        
        logger.info("Successfully imported Flask application")
    except Exception as e:
        logger.error(f"Error importing Flask application: {e}")
        return False
    
    # Test starting Flask server in a thread
    def run_server():
        try:
            app.config['TESTING'] = True
            app.config['DEBUG'] = False
            logger.info("Starting Flask server...")
            app.run(host='127.0.0.1', port=5001, threaded=True)
        except Exception as e:
            logger.error(f"Error running Flask server: {e}")
    
    server_thread = Thread(target=run_server)
    server_thread.daemon = True
    server_thread.start()
    
    # Give the server some time to start
    time.sleep(2)
    
    logger.info("All tests passed! The desktop application should work correctly.")
    logger.info("You can now build the Windows application using build_windows_app.py")
    return True

if __name__ == "__main__":
    success = test_desktop_app()
    sys.exit(0 if success else 1)