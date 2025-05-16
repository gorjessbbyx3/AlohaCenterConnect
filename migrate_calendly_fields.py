
from app import app, db
from models import Service

def migrate_calendly_fields():
    with app.app_context():
        # Add columns if they don't exist
        try:
            db.engine.execute('ALTER TABLE service ADD COLUMN calendly_event_type_id VARCHAR(128)')
            print("Added calendly_event_type_id column")
        except Exception as e:
            print(f"Error adding calendly_event_type_id: {e}")

        try:
            db.engine.execute('ALTER TABLE service ADD COLUMN calendly_synced BOOLEAN DEFAULT FALSE')
            print("Added calendly_synced column")
        except Exception as e:
            print(f"Error adding calendly_synced: {e}")

        try:
            db.engine.execute('ALTER TABLE service ADD COLUMN calendly_last_sync TIMESTAMP')
            print("Added calendly_last_sync column")
        except Exception as e:
            print(f"Error adding calendly_last_sync: {e}")

if __name__ == "__main__":
    migrate_calendly_fields()
