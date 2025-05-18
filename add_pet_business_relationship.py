"""
Script to add business_id column to the Pet table and other missing columns
This script adds the necessary columns for the pet management system
"""
from app import app, db
from sqlalchemy import text

def add_columns():
    """Add new columns to Pet table safely using ALTER TABLE statements"""
    with app.app_context():
        print("Adding missing columns to Pet table...")
        
        # Define the columns to add
        columns_to_add = [
            ("business_id", "INTEGER REFERENCES business(id)"),
            ("vaccination_status", "VARCHAR(20) DEFAULT 'unknown'"),
            ("vaccination_expiry", "TIMESTAMP"),
            ("light_system_history", "TEXT"),
            ("last_treatment_date", "TIMESTAMP"),
            ("special_needs", "TEXT"),
            ("emergency_contact", "VARCHAR(100)"),
            ("photo_url", "VARCHAR(255)"),
            ("weight", "FLOAT"),
            ("age", "INTEGER"),
            ("color", "VARCHAR(64)"),
            ("breed", "VARCHAR(64)"),
            ("microchip_id", "VARCHAR(64)"),
            ("is_spayed_neutered", "BOOLEAN DEFAULT FALSE")
        ]
        
        # Check which columns already exist
        existing_columns = get_existing_columns("pet")
        
        # Add each column if it doesn't exist
        for column_name, column_def in columns_to_add:
            if column_name not in existing_columns:
                print(f"Adding column: {column_name}")
                sql = f"ALTER TABLE pet ADD COLUMN IF NOT EXISTS {column_name} {column_def}"
                db.session.execute(text(sql))
            else:
                print(f"Column already exists: {column_name}")
        
        # Commit the changes
        db.session.commit()
        print("Migration completed successfully!")

def get_existing_columns(table_name):
    """Get a list of existing columns for a table"""
    sql = f"""
    SELECT column_name 
    FROM information_schema.columns 
    WHERE table_name = '{table_name}'
    """
    result = db.session.execute(text(sql))
    return [row[0] for row in result]

if __name__ == "__main__":
    add_columns()