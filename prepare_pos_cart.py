"""
Script to prepare POS cart for Jessica's main appointment, excluding setup/cleanup blocks
"""

from app import app, db
from models import Client, Appointment, AppointmentService, Service
from datetime import datetime

def prepare_pos_cart():
    """Prepare POS cart for Jessica's appointment by finding setup/cleanup service IDs to exclude"""
    print("Preparing POS cart information for Jessica's appointment...")
    
    # Find Jessica's client record
    jessica = Client.query.filter_by(email="jhoutz@aloha-center.org").first()
    if not jessica:
        print("Error: Jessica Houtz not found as a client.")
        return
    
    # Get the current year
    current_date = datetime.now()
    year = current_date.year
    month = 5  # May
    
    # Get all three appointment times
    main_time = datetime(year, month, 20, 12, 0, 0)
    setup_time = datetime(year, month, 20, 11, 50, 0)
    cleanup_time = datetime(year, month, 20, 14, 0, 0)
    
    # Find Jessica's appointments
    main_appointment = Appointment.query.filter_by(client_id=jessica.id, start_time=main_time).first()
    setup_appointment = Appointment.query.filter_by(client_id=jessica.id, start_time=setup_time).first()
    cleanup_appointment = Appointment.query.filter_by(client_id=jessica.id, start_time=cleanup_time).first()
    
    if not main_appointment:
        print("Error: Main appointment for Jessica not found.")
        return
    
    # Get the services associated with each appointment
    if main_appointment:
        main_services = AppointmentService.query.filter_by(appointment_id=main_appointment.id).all()
        print(f"\nMain Appointment Services (These should be INCLUDED on invoice):")
        for svc in main_services:
            service = Service.query.get(svc.service_id)
            print(f"- ID: {service.id}, Name: {service.name}, Price: ${service.price:.2f}")
    
    # Get setup services
    if setup_appointment:
        setup_services = AppointmentService.query.filter_by(appointment_id=setup_appointment.id).all()
        print(f"\nSetup Block Services (These should be EXCLUDED from invoice):")
        for svc in setup_services:
            service = Service.query.get(svc.service_id)
            print(f"- ID: {service.id}, Name: {service.name}, Price: ${service.price:.2f}")
    
    # Get cleanup services
    if cleanup_appointment:
        cleanup_services = AppointmentService.query.filter_by(appointment_id=cleanup_appointment.id).all()
        print(f"\nCleanup Block Services (These should be EXCLUDED from invoice):")
        for svc in cleanup_services:
            service = Service.query.get(svc.service_id)
            print(f"- ID: {service.id}, Name: {service.name}, Price: ${service.price:.2f}")
    
    # Find the services to exclude (Room Setup and Room Cleanup)
    setup_service = Service.query.filter_by(name="Room Setup").first()
    cleanup_service = Service.query.filter_by(name="Room Cleanup").first()
    
    services_to_exclude = []
    if setup_service:
        services_to_exclude.append(setup_service.id)
    if cleanup_service:
        services_to_exclude.append(cleanup_service.id)
    
    print(f"\nInstructions for POS:")
    print(f"1. Access POS at: /pos?client_id={jessica.id}")
    print(f"2. When adding services to the cart, EXCLUDE these service IDs: {services_to_exclude}")
    print(f"3. Only include the main service: Light System™ Balancing")
    print(f"4. Complete the transaction with cash payment as requested by the client")

if __name__ == "__main__":
    with app.app_context():
        prepare_pos_cart()