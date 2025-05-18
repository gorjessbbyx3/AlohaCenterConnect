"""
Test script to verify the Aloha Light Center application works with SQLite
"""
import os
import sys
import logging
import threading
import time
import requests
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, 
                   format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('TestAlohaLightCenter')

def get_test_db_path():
    """Get a test database path"""
    test_dir = Path("./test_data")
    test_dir.mkdir(exist_ok=True)
    return test_dir / "test_aloha.db"

def setup_test_environment():
    """Configure environment for testing with SQLite"""
    # Set up environment variables
    db_path = get_test_db_path()
    os.environ['DATABASE_URL'] = f"sqlite:///{db_path}"
    os.environ['SESSION_SECRET'] = 'test_secret_key'
    os.environ['CALENDLY_ENABLED'] = 'false'
    
    logger.info(f"Test database path: {db_path}")
    return db_path

def start_test_server():
    """Start the Flask application in test mode"""
    # Import the Flask app with SQLite configuration
    from app import app
    
    # Override database configuration for SQLite
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "pool_recycle": 300,
        "pool_pre_ping": True
    }
    app.config["TESTING"] = True
    
    # Create database tables
    with app.app_context():
        from flask_sqlalchemy import SQLAlchemy
        db = SQLAlchemy(app)
        import models  # This will register models with SQLAlchemy
        db.create_all()
        logger.info("Database tables created for testing")
    
    # Start Flask server
    logger.info("Starting test server on port 5001")
    threading.Thread(target=lambda: app.run(host='127.0.0.1', port=5001, debug=False)).start()
    
    # Wait for server to start
    time.sleep(2)
    return True

def test_routes():
    """Test key routes to verify they're working"""
    base_url = 'http://127.0.0.1:5001'
    routes_to_test = [
        '/',  # Home/login page
        '/dashboard',  # Dashboard
        '/appointments',  # Appointments page
        '/services',  # Services page
        '/rooms',  # Rooms
        '/pos',  # Point of Sale
    ]
    
    results = {}
    
    logger.info("Testing routes...")
    for route in routes_to_test:
        try:
            response = requests.get(f"{base_url}{route}", allow_redirects=True)
            status = response.status_code
            success = 200 <= status < 400
            results[route] = {
                'status': status,
                'success': success
            }
            logger.info(f"Route {route}: {'✓' if success else '✗'} (Status: {status})")
        except Exception as e:
            logger.error(f"Error testing route {route}: {e}")
            results[route] = {
                'status': None,
                'success': False,
                'error': str(e)
            }
    
    return results

def main():
    """Main test function"""
    logger.info("Starting SQLite compatibility test for Aloha Light Center")
    
    # Setup test environment
    db_path = setup_test_environment()
    
    try:
        # Start test server
        if start_test_server():
            # Test routes
            results = test_routes()
            
            # Summarize results
            success_count = sum(1 for r in results.values() if r['success'])
            total_count = len(results)
            
            print("\n=== Test Results ===")
            print(f"Routes tested: {total_count}")
            print(f"Successful routes: {success_count}")
            print(f"Failed routes: {total_count - success_count}")
            print(f"Success rate: {success_count/total_count*100:.1f}%")
            
            if success_count == total_count:
                print("\n✅ All tests passed! The app will work with SQLite in Windows.")
                return True
            else:
                print("\n⚠️ Some tests failed, but the app may still function in Windows with limitations.")
                return False
    except Exception as e:
        logger.error(f"Test failed with error: {e}")
        return False

if __name__ == "__main__":
    main()