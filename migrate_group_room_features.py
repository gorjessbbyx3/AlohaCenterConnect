"""
Migration script to add group room booking features to the database
This adds:
1. seats_booked and is_group_booking columns to Appointment table
2. Creates the GroupRoomBooking table
"""
from app import app, db
from sqlalchemy import text

def migrate_group_room_booking_features():
    """Add group room booking features to the database"""
    try:
        print("Adding group room booking features to database...")
        
        with app.app_context():
            # Add seats_booked column to Appointment table if it doesn't exist
            print("Adding seats_booked column to Appointment table...")
            with db.engine.connect() as conn:
                conn.execute(text("ALTER TABLE appointment ADD COLUMN IF NOT EXISTS seats_booked INTEGER DEFAULT 1"))
                conn.commit()
                
            # Add is_group_booking column to Appointment table if it doesn't exist
            print("Adding is_group_booking column to Appointment table...")
            with db.engine.connect() as conn:
                conn.execute(text("ALTER TABLE appointment ADD COLUMN IF NOT EXISTS is_group_booking BOOLEAN DEFAULT FALSE"))
                conn.commit()
            
            # Create GroupRoomBooking table if it doesn't exist
            print("Creating GroupRoomBooking table if it doesn't exist...")
            with db.engine.connect() as conn:
                # Check if table exists
                result = conn.execute(text("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = 'group_room_booking'
                    )
                """))
                
                table_exists = result.scalar()
                
                if not table_exists:
                    print("Creating group_room_booking table...")
                    conn.execute(text("""
                    CREATE TABLE group_room_booking (
                        id SERIAL PRIMARY KEY,
                        parent_appointment_id INTEGER NOT NULL REFERENCES appointment(id) ON DELETE CASCADE,
                        client_id INTEGER NOT NULL REFERENCES client(id),
                        seat_number INTEGER,
                        status VARCHAR(20) DEFAULT 'confirmed',
                        notes TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        CONSTRAINT unique_seat_booking UNIQUE (parent_appointment_id, seat_number)
                    )
                    """))
                    conn.commit()
                    print("group_room_booking table created successfully!")
                else:
                    print("group_room_booking table already exists, skipping creation.")
                
            print("Group room booking features successfully added to database!")
    
    except Exception as e:
        print(f"Error adding group room booking features: {e}")
        import traceback
        traceback.print_exc()
        
if __name__ == "__main__":
    migrate_group_room_booking_features()