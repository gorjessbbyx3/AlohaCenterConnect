"""
Script to create specialized rooms with capacity settings
"""

from app import app, db
from models import Room

def create_specialized_rooms():
    """Create specialized rooms with capacity settings"""
    print("Creating specialized rooms...")
    
    with app.app_context():
        # First make sure the capacity column exists in the database
        try:
            # Check if a room already exists
            first_room = Room.query.first()
            # If the room exists, try to access the capacity attribute
            if first_room and not hasattr(first_room, 'capacity'):
                print("Adding capacity column to Room table...")
                # Use db.engine.execute for direct SQL
                with db.engine.connect() as conn:
                    conn.execute("ALTER TABLE room ADD COLUMN IF NOT EXISTS capacity INTEGER DEFAULT 1")
                    conn.commit()
                print("Capacity column added.")
        except Exception as e:
            print(f"Error checking/adding capacity column: {e}")
            print("Continuing with room creation - the model has been updated.")
            
        # Try to create specialized rooms
        rooms_data = [
            {
                "name": "Group Room",
                "description": "A comfortable group room with 6 chairs, perfect for small group sessions and workshops.",
                "capacity": 6,
                "is_active": True
            },
            {
                "name": "Event Space",
                "description": "Large event room for yoga and sound bowl sessions with capacity for up to 10 people.",
                "capacity": 10,
                "is_active": True
            },
            {
                "name": "Private Suite 1",
                "description": "Intimate private room with space for 1-2 people, designed for one-on-one sessions.",
                "capacity": 2,
                "is_active": True
            },
            {
                "name": "Private Suite 2",
                "description": "Cozy private room with space for 1-2 people, ideal for individual treatments.",
                "capacity": 2,
                "is_active": True
            }
        ]
        
        # Create each room if it doesn't already exist
        for room_data in rooms_data:
            existing_room = Room.query.filter_by(name=room_data["name"]).first()
            if existing_room:
                print(f"Room '{room_data['name']}' already exists, updating capacity...")
                existing_room.capacity = room_data["capacity"]
            else:
                new_room = Room(
                    name=room_data["name"],
                    description=room_data["description"],
                    capacity=room_data["capacity"],
                    is_active=room_data["is_active"]
                )
                db.session.add(new_room)
                print(f"Added room: {room_data['name']} (capacity: {room_data['capacity']})")
        
        # Commit all changes
        db.session.commit()
        print("Specialized rooms created successfully!")

if __name__ == "__main__":
    create_specialized_rooms()