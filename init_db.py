"""
Database initialization script

This script will:
1. Create all database tables if they don't exist
2. Create an admin user with the provided credentials if it doesn't exist
"""

import os
import sys
from app import app, db
from utils import create_admin_user
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, 
                   format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def init_db():
    """Initialize the database with required data."""
    try:
        # Create tables
        with app.app_context():
            logger.info("Creating database tables...")
            db.create_all()
            logger.info("Database tables created successfully.")
            
            # Create admin user
            admin_username = "webmaster"
            admin_email = "admin@aloha-light-center.org"
            admin_password = "Camputer69!"
            
            logger.info(f"Creating admin user: {admin_username}")
            if create_admin_user(admin_username, admin_email, admin_password):
                logger.info("Admin user created successfully.")
            else:
                logger.info("Admin user already exists.")
                
            logger.info("Database initialization completed successfully.")
    except Exception as e:
        logger.error(f"Error initializing database: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    init_db()