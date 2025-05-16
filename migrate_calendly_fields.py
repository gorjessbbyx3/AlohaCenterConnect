"""
Migration script to add Calendly tracking fields to Service and Package models.
"""
from app import app, db
from datetime import datetime

def migrate():
    print("Starting migration of Calendly tracking fields...")
    
    # Add Calendly tracking columns to Service table
    with app.app_context():
        db.engine.execute('''
        ALTER TABLE service
        ADD COLUMN IF NOT EXISTS calendly_event_type_id VARCHAR(128),
        ADD COLUMN IF NOT EXISTS calendly_synced BOOLEAN DEFAULT FALSE,
        ADD COLUMN IF NOT EXISTS calendly_last_sync TIMESTAMP
        ''')
        
        # Add Calendly tracking columns to Package table
        db.engine.execute('''
        ALTER TABLE package
        ADD COLUMN IF NOT EXISTS calendly_event_type_id VARCHAR(128),
        ADD COLUMN IF NOT EXISTS calendly_synced BOOLEAN DEFAULT FALSE,
        ADD COLUMN IF NOT EXISTS calendly_last_sync TIMESTAMP
        ''')
        
        db.session.commit()
        print("Migration completed successfully!")

if __name__ == "__main__":
    migrate()