"""
Script to add new columns to the Appointment table for setup/cleanup blocks
This adds is_setup_block, is_cleanup_block, exclude_from_invoice, and parent_appointment_id columns
"""
from app import app, db
from models import Appointment
from sqlalchemy import text

def add_columns_safely():
    """Add the new columns to Appointment table safely"""
    with app.app_context():
        # Check if columns already exist
        existing_columns = get_existing_columns('appointment')
        
        # Add is_setup_block column if it doesn't exist
        if 'is_setup_block' not in existing_columns:
            db.session.execute(text('ALTER TABLE appointment ADD COLUMN is_setup_block BOOLEAN DEFAULT FALSE'))
            print("Added is_setup_block column")
        
        # Add is_cleanup_block column if it doesn't exist
        if 'is_cleanup_block' not in existing_columns:
            db.session.execute(text('ALTER TABLE appointment ADD COLUMN is_cleanup_block BOOLEAN DEFAULT FALSE'))
            print("Added is_cleanup_block column")
        
        # Add exclude_from_invoice column if it doesn't exist
        if 'exclude_from_invoice' not in existing_columns:
            db.session.execute(text('ALTER TABLE appointment ADD COLUMN exclude_from_invoice BOOLEAN DEFAULT FALSE'))
            print("Added exclude_from_invoice column")
        
        # Add parent_appointment_id column if it doesn't exist
        if 'parent_appointment_id' not in existing_columns:
            db.session.execute(text('ALTER TABLE appointment ADD COLUMN parent_appointment_id INTEGER'))
            print("Added parent_appointment_id column")
            
            # Add foreign key constraint
            db.session.execute(text(
                'ALTER TABLE appointment ADD CONSTRAINT fk_parent_appointment '
                'FOREIGN KEY (parent_appointment_id) REFERENCES appointment(id)'
            ))
            print("Added foreign key constraint for parent_appointment_id")
        
        # Add created_by column if it doesn't exist
        if 'created_by' not in existing_columns:
            db.session.execute(text('ALTER TABLE appointment ADD COLUMN created_by INTEGER'))
            print("Added created_by column")
            
            # Add foreign key constraint
            db.session.execute(text(
                'ALTER TABLE appointment ADD CONSTRAINT fk_created_by '
                'FOREIGN KEY (created_by) REFERENCES "user"(id)'
            ))
            print("Added foreign key constraint for created_by")
        
        db.session.commit()
        print("Migration completed successfully")

def get_existing_columns(table_name):
    """Get existing column names for a table"""
    columns_query = text(f"""
        SELECT column_name 
        FROM information_schema.columns 
        WHERE table_name = '{table_name}'
    """)
    result = db.session.execute(columns_query)
    return [row[0] for row in result]

if __name__ == "__main__":
    add_columns_safely()