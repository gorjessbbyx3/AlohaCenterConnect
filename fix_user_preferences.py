"""
Script to add preferences_json column to User table and migrate any existing data
"""
import json
from app import app, db
from sqlalchemy import text

def fix_user_preferences():
    """Add preferences_json column to User table and migrate any existing data"""
    with app.app_context():
        # Check if preferences_json column already exists
        result = db.session.execute(text("SELECT column_name FROM information_schema.columns WHERE table_name='user' AND column_name='preferences_json'"))
        if not result.scalars().all():
            print("Adding preferences_json column to User table...")
            
            # Add the new column
            db.session.execute(text("ALTER TABLE \"user\" ADD COLUMN preferences_json TEXT DEFAULT '{}'"))
            
            # Check if the old preferences column exists
            result = db.session.execute(text("SELECT column_name FROM information_schema.columns WHERE table_name='user' AND column_name='preferences'"))
            if result.scalars().all():
                print("Migrating data from preferences to preferences_json column...")
                # Try to migrate data from the old column, if it exists
                try:
                    # This might fail if the column doesn't exist or data formats are incompatible
                    db.session.execute(text("UPDATE \"user\" SET preferences_json = preferences::text"))
                    # Drop the old column if migration successful
                    db.session.execute(text("ALTER TABLE \"user\" DROP COLUMN preferences"))
                except Exception as e:
                    print(f"Migration failed: {str(e)}")

            db.session.commit()
            print("User table updated successfully.")
        else:
            print("preferences_json column already exists.")

if __name__ == '__main__':
    fix_user_preferences()