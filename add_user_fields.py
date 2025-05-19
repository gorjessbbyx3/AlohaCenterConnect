"""
Script to add employment_type, specialty, phone, and profile_image_url fields to User table
"""

from app import app, db
from sqlalchemy import text

def add_user_columns():
    """Add new columns to User table safely"""
    with app.app_context():
        try:
            # Check if the column already exists before adding it
            # Add employment_type column
            db.session.execute(text("""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns 
                        WHERE table_name='user' AND column_name='employment_type'
                    ) THEN
                        ALTER TABLE "user" ADD COLUMN employment_type VARCHAR(20) DEFAULT 'staff';
                    END IF;
                END $$;
            """))
            
            # Add specialty column
            db.session.execute(text("""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns 
                        WHERE table_name='user' AND column_name='specialty'
                    ) THEN
                        ALTER TABLE "user" ADD COLUMN specialty VARCHAR(64);
                    END IF;
                END $$;
            """))
            
            # Add phone column
            db.session.execute(text("""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns 
                        WHERE table_name='user' AND column_name='phone'
                    ) THEN
                        ALTER TABLE "user" ADD COLUMN phone VARCHAR(20);
                    END IF;
                END $$;
            """))
            
            # Add profile_image_url column
            db.session.execute(text("""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns 
                        WHERE table_name='user' AND column_name='profile_image_url'
                    ) THEN
                        ALTER TABLE "user" ADD COLUMN profile_image_url VARCHAR(256);
                    END IF;
                END $$;
            """))
            
            # Commit changes
            db.session.commit()
            print("Successfully added missing columns to User table")
            
        except Exception as e:
            db.session.rollback()
            print(f"Error adding columns: {str(e)}")
            raise

if __name__ == "__main__":
    add_user_columns()