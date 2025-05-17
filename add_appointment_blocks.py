"""
Script to add setup and cleanup blocks to Jessica's appointment
This adds 10-minute blocks before and after her appointment
"""

from app import app, db
from models import Appointment, Client, Service, Room, AppointmentService
from datetime import datetime, timedelta

def add_setup_cleanup_blocks():
    """Add 10-minute setup and cleanup blocks to Jessica's appointment"""
    print("Adding setup and cleanup blocks to Jessica's appointment...")
    
    # Find Jessica's appointment
    jessica = Client.query.filter_by(email="jhoutz@aloha-center.org").first()
    
    if not jessica:
        print("Jessica Houtz not found as a client.")
        return
    
    # Get the year from the current date
    current_date = datetime.now()
    year = current_date.year
    month = 5  # May
    
    # The main appointment start and end time
    main_appointment_start = datetime(year, month, 20, 12, 0, 0)
    main_appointment_end = main_appointment_start + timedelta(hours=2)
    
    # Find the appointment
    main_appointment = Appointment.query.filter_by(
        client_id=jessica.id,
        start_time=main_appointment_start,
        end_time=main_appointment_end
    ).first()
    
    if not main_appointment:
        print("Main appointment for Jessica not found.")
        return
    
    # Check if setup and cleanup blocks already exist
    setup_start = main_appointment_start - timedelta(minutes=10)
    setup_end = main_appointment_start
    
    cleanup_start = main_appointment_end
    cleanup_end = main_appointment_end + timedelta(minutes=10)
    
    existing_setup = Appointment.query.filter_by(
        room_id=main_appointment.room_id,
        start_time=setup_start,
        end_time=setup_end
    ).first()
    
    existing_cleanup = Appointment.query.filter_by(
        room_id=main_appointment.room_id,
        start_time=cleanup_start,
        end_time=cleanup_end
    ).first()
    
    # Find or create a setup service
    setup_service = Service.query.filter_by(name="Room Setup").first()
    if not setup_service:
        setup_service = Service(
            name="Room Setup",
            description="10-minute preparation block for setting up a room before an appointment",
            price=0,
            duration=10,
            category_id=1,  # Assuming category 1 is administrative
            is_active=True
        )
        db.session.add(setup_service)
        db.session.flush()
        print("Created Room Setup service")
    
    # Find or create a cleanup service
    cleanup_service = Service.query.filter_by(name="Room Cleanup").first()
    if not cleanup_service:
        cleanup_service = Service(
            name="Room Cleanup",
            description="10-minute block for cleaning up a room after an appointment",
            price=0,
            duration=10,
            category_id=1,  # Assuming category 1 is administrative
            is_active=True
        )
        db.session.add(cleanup_service)
        db.session.flush()
        print("Created Room Cleanup service")
    
    # Create setup appointment block if it doesn't exist
    if not existing_setup:
        setup_appointment = Appointment(
            client_id=jessica.id,
            room_id=main_appointment.room_id,
            start_time=setup_start,
            end_time=setup_end,
            status="scheduled",
            notes="Setup time for Light System session"
        )
        db.session.add(setup_appointment)
        db.session.flush()
        
        # Add the service to the appointment
        setup_app_service = AppointmentService(
            appointment_id=setup_appointment.id,
            service_id=setup_service.id,
            price=0,
            is_addon=False
        )
        db.session.add(setup_app_service)
        print(f"Created 10-minute setup block before Jessica's appointment: {setup_start.strftime('%I:%M %p')} - {setup_end.strftime('%I:%M %p')}")
    else:
        print("Setup block already exists")
    
    # Create cleanup appointment block if it doesn't exist
    if not existing_cleanup:
        cleanup_appointment = Appointment(
            client_id=jessica.id,
            room_id=main_appointment.room_id,
            start_time=cleanup_start,
            end_time=cleanup_end,
            status="scheduled",
            notes="Cleanup time after Light System session"
        )
        db.session.add(cleanup_appointment)
        db.session.flush()
        
        # Add the service to the appointment
        cleanup_app_service = AppointmentService(
            appointment_id=cleanup_appointment.id,
            service_id=cleanup_service.id,
            price=0,
            is_addon=False
        )
        db.session.add(cleanup_app_service)
        print(f"Created 10-minute cleanup block after Jessica's appointment: {cleanup_start.strftime('%I:%M %p')} - {cleanup_end.strftime('%I:%M %p')}")
    else:
        print("Cleanup block already exists")
    
    db.session.commit()
    print("Setup and cleanup blocks added successfully")

if __name__ == "__main__":
    with app.app_context():
        add_setup_cleanup_blocks()