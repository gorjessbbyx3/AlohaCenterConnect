"""
Standalone Windows Desktop Application for Aloha Light Center

This application packages the Flask web application into a desktop application
that can be installed and run on Windows without a web server.
"""
import os
import sys
import threading
import webview
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, 
                   format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('AlohaLightCenter')

# Get application directory for data storage
def get_app_dir():
    """Get the application directory for storing data"""
    if getattr(sys, 'frozen', False):
        # We are running in a bundle
        app_dir = Path(os.path.dirname(sys.executable)) / "data"
    else:
        # We are running in a normal Python environment
        app_dir = Path.home() / "AlohaLightCenter"
    
    # Create directory if it doesn't exist
    app_dir.mkdir(exist_ok=True)
    return app_dir

# Set up environment variables for the application
def setup_environment():
    """Configure environment variables for the application"""
    # Configure SQLite database path
    db_path = get_app_dir() / "aloha_light.db"
    os.environ['DATABASE_URL'] = f"sqlite:///{db_path}"
    os.environ['SESSION_SECRET'] = 'desktop_app_secret_key'
    
    # Disable Calendly integration for desktop version
    os.environ['CALENDLY_ENABLED'] = 'false'
    
    logger.info(f"Application data directory: {get_app_dir()}")
    logger.info(f"Database path: {db_path}")

# Flask application setup with SQLite configuration
def create_app():
    """Create and configure the Flask application for desktop use"""
    from flask import Flask
    from flask_sqlalchemy import SQLAlchemy
    from sqlalchemy.orm import DeclarativeBase
    from flask_login import LoginManager
    
    # Set up SQLAlchemy base class
    class Base(DeclarativeBase):
        pass
    
    # Initialize database
    db = SQLAlchemy(model_class=Base)
    
    # Create flask app
    app = Flask(__name__)
    app.secret_key = os.environ.get("SESSION_SECRET", "desktop_app_secret_key")
    
    # Configure SQLite database
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_recycle": 300,
        "pool_pre_ping": True
    }
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    
    # Initialize database with app
    db.init_app(app)
    
    # Setup login manager
    login_manager = LoginManager()
    login_manager.login_view = 'login'
    login_manager.init_app(app)
    
    @login_manager.user_loader
    def load_user(user_id):
        from models import User
        return User.query.get(int(user_id))
    
    # Create database tables
    with app.app_context():
        import models  # Import models to register them with SQLAlchemy
        db.create_all()
        logger.info("Database tables created/verified")
    
    # Import routes
    with app.app_context():
        import routes
        import routes_pos
        import routes_pos_enhanced
        import routes_export
        import routes_stripe_checkout
        import routes_onboarding
        import routes_group_booking
        import routes_private_booking
        
        # Register blueprints
        from routes_stripe_checkout import stripe_checkout_bp
        app.register_blueprint(stripe_checkout_bp)
        
        from routes_onboarding import onboarding_bp
        app.register_blueprint(onboarding_bp)
    
    return app

# Start Flask server in a background thread
def start_server(host='127.0.0.1', port=5000):
    """Start the Flask application server in a background thread"""
    app = create_app()
    app.config['DEBUG'] = False
    app.config['TESTING'] = False
    app.run(host=host, port=port, threaded=True)

# Main application entry point
def main():
    """Main entry point for the desktop application"""
    # Setup environment
    setup_environment()
    
    # Start Flask in a background thread
    server_thread = threading.Thread(target=start_server)
    server_thread.daemon = True
    server_thread.start()
    
    # Start the webview window
    logger.info("Starting Aloha Light Center desktop application")
    webview.create_window(
        'Aloha Light Center',
        'http://127.0.0.1:5000',
        width=1200, 
        height=800, 
        resizable=True,
        min_size=(800, 600), 
        text_select=True
    )
    webview.start(gui='cef' if sys.platform == 'win32' else None)

if __name__ == "__main__":
    main()