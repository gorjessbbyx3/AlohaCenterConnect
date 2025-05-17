"""
Script to add more specialized rooms to the database
"""

from app import app, db
from models import Room

def create_additional_rooms():
    """Create additional rooms with specific capacities"""
    print("Creating additional specialized rooms...")
    
    # Sample additional room data
    new_rooms = [
        {
            "name": "Group Room",
            "description": "A comfortable group room with 6 chairs, perfect for small group sessions and workshops.",
            "is_active": True,
            "capacity": 6
        },
        {
            "name": "Event Space",
            "description": "Large event room for yoga and sound bowl sessions with capacity for up to 10 people.",
            "is_active": True,
            "capacity": 10
        },
        {
            "name": "Private Suite 1",
            "description": "Intimate private room with space for 1-2 people, designed for one-on-one sessions.",
            "is_active": True,
            "capacity": 2
        },
        {
            "name": "Private Suite 2",
            "description": "Cozy private room with space for 1-2 people, ideal for individual treatments.",
            "is_active": True,
            "capacity": 2
        }
    ]
    
    # Check if any of these rooms already exist by name
    for room_data in new_rooms:
        existing_room = Room.query.filter_by(name=room_data["name"]).first()
        if existing_room:
            print(f"Room '{room_data['name']}' already exists, skipping.")
            continue
        
        # Add the new room
        room = Room(**room_data)
        db.session.add(room)
        print(f"Added room: {room_data['name']} (capacity: {room_data['capacity']})")
    
    db.session.commit()
    print("Additional rooms created successfully!")

if __name__ == "__main__":
    with app.app_context():
        create_additional_rooms()