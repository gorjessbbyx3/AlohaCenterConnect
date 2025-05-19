"""
Script to add schedule_json and preferences_json fields to User table
"""

from app import app, db
from sqlalchemy import text

def add_schedule_columns():
    """Add schedule columns to User table safely"""
    with app.app_context():
        try:
            # Check if the column already exists before adding it
            # Add schedule_json column
            db.session.execute(text("""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns 
                        WHERE table_name='user' AND column_name='schedule_json'
                    ) THEN
                        ALTER TABLE "user" ADD COLUMN schedule_json TEXT DEFAULT '{}';
                    END IF;
                END $$;
            """))
            
            # Add preferences_json column
            db.session.execute(text("""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns 
                        WHERE table_name='user' AND column_name='preferences_json'
                    ) THEN
                        ALTER TABLE "user" ADD COLUMN preferences_json TEXT DEFAULT '{}';
                    END IF;
                END $$;
            """))
            
            # Commit changes
            db.session.commit()
            print("Successfully added schedule_json and preferences_json columns to User table")
            
        except Exception as e:
            db.session.rollback()
            print(f"Error adding columns: {str(e)}")
            raise

if __name__ == "__main__":
    add_schedule_columns()