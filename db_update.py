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
        # First check if the columns exist
        inspector = sa.inspect(db.engine)
        columns = [col['name'] for col in inspector.get_columns('service')]
        
        # If columns don't exist, add them
        with db.engine.begin() as conn:
            if 'calendly_event_type_id' not in columns:
                conn.execute(sa.text("ALTER TABLE service ADD COLUMN calendly_event_type_id VARCHAR(128)"))
                print("Added calendly_event_type_id column")
            
            if 'calendly_synced' not in columns:
                conn.execute(sa.text("ALTER TABLE service ADD COLUMN calendly_synced BOOLEAN DEFAULT FALSE"))
                print("Added calendly_synced column")
            
            if 'calendly_last_sync' not in columns:
                conn.execute(sa.text("ALTER TABLE service ADD COLUMN calendly_last_sync TIMESTAMP"))
                print("Added calendly_last_sync column")
        
        print("Database schema updated for Calendly integration")

if __name__ == "__main__":
    reset_calendly_columns()