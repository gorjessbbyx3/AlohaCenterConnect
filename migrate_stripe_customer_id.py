"""
Migration script to add the stripe_customer_id field to Client table
"""

import sys
import logging
from app import app, db
from sqlalchemy import text

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def add_stripe_customer_id_column():
    """Add the stripe_customer_id column to Client table if it doesn't exist"""
    try:
        with app.app_context():
            # Check if column already exists
            with db.engine.connect() as conn:
                # PostgreSQL-specific query to check if column exists
                result = conn.execute(
                    text("SELECT column_name FROM information_schema.columns WHERE table_name='client' AND column_name='stripe_customer_id'")
                )
                column_exists = result.fetchone() is not None
                
                if not column_exists:
                    logger.info("Adding stripe_customer_id column to client table")
                    conn.execute(
                        text("ALTER TABLE client ADD COLUMN stripe_customer_id VARCHAR(120) UNIQUE")
                    )
                    logger.info("Column added successfully")
                else:
                    logger.info("stripe_customer_id column already exists, skipping")
                
                # Commit the transaction
                conn.commit()
                
            return True
    except Exception as e:
        logger.error(f"Error adding column: {str(e)}")
        return False

if __name__ == "__main__":
    success = add_stripe_customer_id_column()
    if success:
        logger.info("Migration completed successfully")
    else:
        logger.error("Migration failed")
        sys.exit(1)