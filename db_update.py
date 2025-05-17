from app import app, db
from flask_migrate import Migrate
import sqlalchemy as sa
from sqlalchemy.schema import CreateTable
from models import Service, Package

# Initialize Flask-Migrate
migrate = Migrate(app, db)

def reset_calendly_columns():
    """Fix Calendly integration by ensuring columns exist and are properly configured."""
    with app.app_context():
        # First check if the columns exist in Service table
        inspector = sa.inspect(db.engine)
        service_columns = [col['name'] for col in inspector.get_columns('service')]
        
        # If columns don't exist in Service table, add them
        with db.engine.begin() as conn:
            if 'calendly_event_type_id' not in service_columns:
                conn.execute(sa.text("ALTER TABLE service ADD COLUMN calendly_event_type_id VARCHAR(128)"))
                print("Added calendly_event_type_id column to service table")
            
            if 'calendly_synced' not in service_columns:
                conn.execute(sa.text("ALTER TABLE service ADD COLUMN calendly_synced BOOLEAN DEFAULT FALSE"))
                print("Added calendly_synced column to service table")
            
            if 'calendly_last_sync' not in service_columns:
                conn.execute(sa.text("ALTER TABLE service ADD COLUMN calendly_last_sync TIMESTAMP"))
                print("Added calendly_last_sync column to service table")
                
        # Check if the columns exist in Package table
        package_columns = [col['name'] for col in inspector.get_columns('package')]
        
        # If columns don't exist in Package table, add them
        with db.engine.begin() as conn:
            if 'calendly_event_type_id' not in package_columns:
                conn.execute(sa.text("ALTER TABLE package ADD COLUMN calendly_event_type_id VARCHAR(128)"))
                print("Added calendly_event_type_id column to package table")
            
            if 'calendly_synced' not in package_columns:
                conn.execute(sa.text("ALTER TABLE package ADD COLUMN calendly_synced BOOLEAN DEFAULT FALSE"))
                print("Added calendly_synced column to package table")
            
            if 'calendly_last_sync' not in package_columns:
                conn.execute(sa.text("ALTER TABLE package ADD COLUMN calendly_last_sync TIMESTAMP"))
                print("Added calendly_last_sync column to package table")
        
        print("Database schema updated for Calendly integration")

if __name__ == "__main__":
    reset_calendly_columns()