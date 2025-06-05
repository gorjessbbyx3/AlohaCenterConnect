"""
Script to fix room status widget by creating test rooms and ensuring proper display
"""
import os
from datetime import datetime

def create_rooms():
    """Create test rooms for the room status widget"""
    try:
        # Set up environment
        if 'DATABASE_URL' not in os.environ:
            os.environ['DATABASE_URL'] = os.environ.get('DATABASE_URL', 'sqlite:///instance/aloha_light.db')
        
        from app import app, db
        from models import Room
        
        with app.app_context():
            # Check if rooms already exist
            existing_rooms = Room.query.count()
            print(f"Found {existing_rooms} existing rooms")
            
            if existing_rooms == 0:
                # Create treatment rooms
                rooms_to_create = [
                    {'name': 'Treatment Room 1', 'description': 'Main treatment room with massage table', 'capacity': 1},
                    {'name': 'Treatment Room 2', 'description': 'Secondary treatment room', 'capacity': 1},
                    {'name': 'Group Room', 'description': 'Large room for group sessions', 'capacity': 6},
                    {'name': 'Consultation Room', 'description': 'Private consultation space', 'capacity': 2},
                    {'name': 'Meditation Room', 'description': 'Quiet space for meditation', 'capacity': 8},
                ]
                
                for room_data in rooms_to_create:
                    room = Room(
                        name=room_data['name'],
                        description=room_data['description'],
                        capacity=room_data['capacity'],
                        is_active=True
                    )
                    db.session.add(room)
                    print(f"Created room: {room_data['name']} (capacity: {room_data['capacity']})")
                
                db.session.commit()
                print("✓ Successfully created test rooms")
            else:
                # Update existing rooms to ensure they have capacity
                rooms = Room.query.all()
                for room in rooms:
                    if not hasattr(room, 'capacity') or room.capacity is None:
                        room.capacity = 1  # Default capacity
                        print(f"Updated capacity for room: {room.name}")
                
                db.session.commit()
                print("✓ Updated existing rooms with capacity")
            
            # Verify rooms are working
            all_rooms = Room.query.filter_by(is_active=True).all()
            print(f"\nActive rooms in database:")
            for room in all_rooms:
                print(f"- {room.name}: {room.capacity} capacity")
                
            return True
            
    except Exception as e:
        print(f"Error creating rooms: {e}")
        return False

def test_room_status_data():
    """Test the room status data generation"""
    try:
        from app import app, db
        from models import Room, Appointment
        
        with app.app_context():
            rooms = Room.query.filter_by(is_active=True).all()
            room_status = []
            now = datetime.now()
            
            for room in rooms:
                # Find current appointments in this room
                current_appointments = Appointment.query.filter(
                    Appointment.room_id == room.id,
                    Appointment.start_time <= now,
                    Appointment.end_time >= now,
                    Appointment.status.in_(['scheduled', 'checked-in'])
                ).all()
                
                # Calculate occupied chairs
                occupied_chairs = len(current_appointments)
                
                room_status.append({
                    'room': room,
                    'current_appointment': current_appointments[0] if current_appointments else None,
                    'occupied_chairs': occupied_chairs,
                    'available_chairs': room.capacity - occupied_chairs,
                    'is_available': occupied_chairs < room.capacity,
                    'is_full': occupied_chairs >= room.capacity
                })
            
            print(f"\nRoom status data:")
            for status in room_status:
                room = status['room']
                available = "✓ Available" if status['is_available'] else "✗ Full"
                print(f"- {room.name}: {available} ({status['available_chairs']}/{room.capacity} chairs free)")
            
            return room_status
            
    except Exception as e:
        print(f"Error testing room status: {e}")
        return []

if __name__ == "__main__":
    print("Fixing room status widget...")
    
    if create_rooms():
        print("\nTesting room status data generation...")
        room_status = test_room_status_data()
        
        if room_status:
            print(f"\n✓ Room status widget should now display {len(room_status)} rooms")
        else:
            print("\n✗ Room status data generation failed")
    else:
        print("\n✗ Failed to create rooms")