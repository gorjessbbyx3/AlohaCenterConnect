import threading
import webview
import sys
import os
import importlib
import logging
from desktop_config import get_database_url, get_app_dir
from desktop_sqlalchemy_setup import configure_desktop_database

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Set environment variables for the application
os.environ['DATABASE_URL'] = get_database_url()
os.environ['SESSION_SECRET'] = 'desktop_app_secret_key'

# Import app after setting environment variables
from app import app

# Configure the database for desktop use
configure_desktop_database(app)

def start_server():
    """Start the Flask server in a separate thread"""
    # Disable debug mode for production desktop app
    app.config['DEBUG'] = False
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ['DATABASE_URL']
    
    try:
        app.run(host='127.0.0.1', port=5000, threaded=True)
    except Exception as e:
        logger.error(f"Error starting Flask server: {e}")

def main():
    # Print application info
    logger.info(f"Starting Aloha Light Center Desktop Application")
    logger.info(f"Data directory: {get_app_dir()}")
    
    # Start Flask server in a background thread
    t = threading.Thread(target=start_server)
    t.daemon = True
    t.start()
    
    # Create a desktop window that loads the Flask app
    window = webview.create_window('Aloha Light Center', 'http://127.0.0.1:5000',
                         width=1200, height=800, resizable=True, 
                         min_size=(800, 600), text_select=True)
    
    webview.start(gui='cef' if sys.platform == 'win32' else None)

if __name__ == '__main__':
    main()