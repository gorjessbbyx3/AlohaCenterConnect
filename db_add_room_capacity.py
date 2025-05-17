"""
Script to add capacity column to the Room table and 
create specialized rooms with different capacities
"""

from app import app, db
from sqlalchemy import text

def add_capacity_column():
    """Add the capacity column to Room table"""
    print("Adding capacity column to Room table...")
    
    with app.app_context():
        # Add the capacity column if it doesn't exist
        conn = db.engine.connect()
        try:
            conn.execute(text("ALTER TABLE room ADD COLUMN IF NOT EXISTS capacity INTEGER DEFAULT 1"))
            conn.commit()
            print("Successfully added capacity column to Room table.")
        except Exception as e:
            print(f"Error adding capacity column: {e}")
            conn.rollback()
            
        # Now add the specialized rooms
        try:
            # Create a fresh connection after possible error
            conn = db.engine.connect()
            # Check for Group Room
            result = conn.execute(text("SELECT id FROM room WHERE name = 'Group Room'"))
            if result.rowcount == 0:
                conn.execute(
                    text("INSERT INTO room (name, description, capacity, is_active, created_at) VALUES "
                         "('Group Room', 'A comfortable group room with 6 chairs, perfect for small group sessions and workshops.', 6, true, NOW())")
                )
                print("Added Group Room with capacity of 6")
            else:
                conn.execute(text("UPDATE room SET capacity = 6 WHERE name = 'Group Room'"))
                print("Updated Group Room capacity to 6")
                
            # Check for Event Space
            result = conn.execute(text("SELECT id FROM room WHERE name = 'Event Space'"))
            if result.rowcount == 0:
                conn.execute(
                    text("INSERT INTO room (name, description, capacity, is_active, created_at) VALUES "
                         "('Event Space', 'Large event room for yoga and sound bowl sessions with capacity for up to 10 people.', 10, true, NOW())")
                )
                print("Added Event Space with capacity of 10")
            else:
                conn.execute(text("UPDATE room SET capacity = 10 WHERE name = 'Event Space'"))
                print("Updated Event Space capacity to 10")
                
            # Check for Private Suite 1
            result = conn.execute(text("SELECT id FROM room WHERE name = 'Private Suite 1'"))
            if result.rowcount == 0:
                conn.execute(
                    text("INSERT INTO room (name, description, capacity, is_active, created_at) VALUES "
                         "('Private Suite 1', 'Intimate private room with space for 1-2 people, designed for one-on-one sessions.', 2, true, NOW())")
                )
                print("Added Private Suite 1 with capacity of 2")
            else:
                conn.execute(text("UPDATE room SET capacity = 2 WHERE name = 'Private Suite 1'"))
                print("Updated Private Suite 1 capacity to 2")
                
            # Check for Private Suite 2
            result = conn.execute(text("SELECT id FROM room WHERE name = 'Private Suite 2'"))
            if result.rowcount == 0:
                conn.execute(
                    text("INSERT INTO room (name, description, capacity, is_active, created_at) VALUES "
                         "('Private Suite 2', 'Cozy private room with space for 1-2 people, ideal for individual treatments.', 2, true, NOW())")
                )
                print("Added Private Suite 2 with capacity of 2")
            else:
                conn.execute(text("UPDATE room SET capacity = 2 WHERE name = 'Private Suite 2'"))
                print("Updated Private Suite 2 capacity to 2")
                
            # Update existing rooms with default capacity if needed
            conn.execute(text("UPDATE room SET capacity = 2 WHERE capacity IS NULL AND name LIKE '%Private%'"))
            conn.execute(text("UPDATE room SET capacity = 4 WHERE capacity IS NULL AND name = 'Serenity Suite'"))
            conn.execute(text("UPDATE room SET capacity = 1 WHERE capacity IS NULL"))
            
            conn.commit()
            print("Successfully added/updated specialized rooms!")
        except Exception as e:
            print(f"Error adding specialized rooms: {e}")
            conn.rollback()

if __name__ == "__main__":
    add_capacity_column()