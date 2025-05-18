"""
Script to update room capacities to match center requirements:
- 2 private rooms (capacity: 2 people each)
- 1 group room (capacity: 6 people)
- 1 studio room (capacity: 10 people)
"""
from app import app, db
from models import Room

def update_room_capacities():
    with app.app_context():
        # Get existing rooms or create them if they don't exist
        rooms = Room.query.all()
        
        if not rooms:
            # Create rooms if none exist
            private_room1 = Room(
                name="Private Room 1",
                description="Private treatment room for individual services",
                capacity=2,
                is_active=True
            )
            
            private_room2 = Room(
                name="Private Room 2",
                description="Private treatment room for individual services",
                capacity=2,
                is_active=True
            )
            
            group_room = Room(
                name="Group Room",
                description="Larger room that can accommodate multiple clients",
                capacity=6,
                is_active=True
            )
            
            studio_room = Room(
                name="Studio",
                description="Large studio space for events, yoga, and sound healing sessions",
                capacity=10,
                is_active=True
            )
            
            db.session.add_all([private_room1, private_room2, group_room, studio_room])
            print("Created 4 new rooms with specified capacities")
        else:
            # Update existing rooms to match the requirements
            room_configs = [
                {"index": 0, "name": "Private Room 1", "capacity": 2},
                {"index": 1, "name": "Private Room 2", "capacity": 2},
                {"index": 2, "name": "Group Room", "capacity": 6},
                {"index": 3, "name": "Studio", "capacity": 10}
            ]
            
            # Update existing rooms or create new ones if needed
            for i, config in enumerate(room_configs):
                if i < len(rooms):
                    # Update existing room
                    rooms[i].name = config["name"]
                    rooms[i].capacity = config["capacity"]
                    if "Group Room" in config["name"]:
                        rooms[i].description = "Larger room that can accommodate multiple clients"
                    elif "Studio" in config["name"]:
                        rooms[i].description = "Large studio space for events, yoga, and sound healing sessions"
                    else:
                        rooms[i].description = "Private treatment room for individual services"
                    print(f"Updated room: {rooms[i].name} with capacity {rooms[i].capacity}")
                else:
                    # Create new room
                    new_room = Room(
                        name=config["name"],
                        capacity=config["capacity"],
                        is_active=True
                    )
                    if "Group Room" in config["name"]:
                        new_room.description = "Larger room that can accommodate multiple clients"
                    elif "Studio" in config["name"]:
                        new_room.description = "Large studio space for events, yoga, and sound healing sessions"
                    else:
                        new_room.description = "Private treatment room for individual services"
                    db.session.add(new_room)
                    print(f"Created new room: {new_room.name} with capacity {new_room.capacity}")
        
        db.session.commit()
        print("Room capacities have been updated successfully")

if __name__ == "__main__":
    update_room_capacities()
    print("Room update complete")