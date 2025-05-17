"""
Script to add test rooms to the database
"""

import os
import sys
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add the current directory to the path so we can import our models
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import Room, Client, Service, Appointment, AppointmentService

def create_test_rooms():
    """Create test treatment rooms"""
    print("Creating test rooms...")
    
    # Check if we already have rooms
    existing_rooms = Room.query.all()
    if existing_rooms:
        print(f"Already have {len(existing_rooms)} rooms in the database.")
        return
    
    # Sample test room data
    test_rooms = [
        {
            "name": "Harmony Room",
            "description": "A peaceful space with soft lighting and calming decor for energy work.",
            "is_active": True
        },
        {
            "name": "Serenity Suite",
            "description": "A larger room with space for group sessions and specialized treatments.",
            "is_active": True
        },
        {
            "name": "Balance Chamber",
            "description": "A private room with specialized equipment for deep healing work.",
            "is_active": True
        },
        {
            "name": "Private Healing Space",
            "description": "An intimate, secluded room for one-on-one intensive healing sessions.",
            "is_active": True
        }
    ]
    
    # Add rooms to database
    for room_data in test_rooms:
        room = Room(**room_data)
        db.session.add(room)
    
    db.session.commit()
    print(f"Created {len(test_rooms)} test rooms.")

def create_jessica_appointment():
    """Create a specific appointment for Jessica Houtz"""
    print("Creating special appointment for Jessica Houtz...")
    
    # Check if Jessica already exists as a client
    jessica = Client.query.filter_by(email="jhoutz@aloha-center.org").first()
    
    if not jessica:
        # Create Jessica as a client
        jessica = Client(
            first_name="Jessica",
            last_name="Houtz",
            email="jhoutz@aloha-center.org",
            phone="8084529779",
            address="123 Aloha Way",
            city="Honolulu",
            state="HI",
            zip_code="96815",
            notes="Prefers private room, has a pet companion for therapy sessions"
        )
        db.session.add(jessica)
        db.session.flush()
        print(f"Created client: Jessica Houtz")
    
    # Find the Light System™ Balancing service
    light_service = Service.query.filter_by(name="Light System™ Balancing").first()
    if not light_service:
        print("Error: Light System™ Balancing service not found.")
        return
    
    # Find the Private Healing Space
    private_room = Room.query.filter_by(name="Private Healing Space").first()
    if not private_room:
        print("Error: Private Healing Space room not found.")
        return
    
    # Create the appointment for May 20th at 12pm for 2 hours
    from datetime import datetime, timedelta
    
    # Get the year and month from the current date
    current_date = datetime.now()
    year = current_date.year
    month = 5  # May
    
    # Create the appointment start time (May 20th at 12pm)
    start_time = datetime(year, month, 20, 12, 0, 0)
    # End time is 2 hours later
    end_time = start_time + timedelta(hours=2)
    
    # Check if this appointment already exists
    existing_appointment = Appointment.query.filter_by(
        client_id=jessica.id,
        start_time=start_time,
        end_time=end_time
    ).first()
    
    if existing_appointment:
        print("This appointment already exists.")
        return
    
    # Create the appointment
    appointment = Appointment(
        client_id=jessica.id,
        room_id=private_room.id,
        start_time=start_time,
        end_time=end_time,
        status="scheduled",
        notes="Light session with pet companion. Client will pay with cash."
    )
    
    db.session.add(appointment)
    db.session.flush()
    
    # Add the service to the appointment
    app_service = AppointmentService(
        appointment_id=appointment.id,
        service_id=light_service.id,
        price=light_service.price,
        is_addon=False
    )
    
    db.session.add(app_service)
    db.session.commit()
    
    print(f"Created appointment for Jessica Houtz on {start_time.strftime('%B %d at %I:%M %p')} for Light System™ Balancing")

if __name__ == "__main__":
    with app.app_context():
        create_test_rooms()
        create_jessica_appointment()
        print("Room and special appointment creation complete!")