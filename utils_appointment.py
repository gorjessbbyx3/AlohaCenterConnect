"""
Appointment Utilities

This module provides utility functions for appointment management,
including automatic addition of setup and cleanup blocks.
"""

from datetime import timedelta
from app import db
from models import Appointment, Service, AppointmentService

def add_appointment_blocks(appointment):
    """
    Add 10-minute setup and cleanup blocks to an appointment
    
    Args:
        appointment: The main appointment to add blocks to
        
    Returns:
        tuple: (setup_appointment, cleanup_appointment) - the created setup and cleanup blocks
    """
    # Make sure the necessary services exist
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
    
    # Calculate setup block time (10 minutes before appointment)
    setup_start = appointment.start_time - timedelta(minutes=10)
    setup_end = appointment.start_time
    
    # Calculate cleanup block time (10 minutes after appointment)
    cleanup_start = appointment.end_time
    cleanup_end = appointment.end_time + timedelta(minutes=10)
    
    # Check if setup block already exists
    existing_setup = Appointment.query.filter_by(
        room_id=appointment.room_id,
        start_time=setup_start,
        end_time=setup_end
    ).first()
    
    # Check if cleanup block already exists
    existing_cleanup = Appointment.query.filter_by(
        room_id=appointment.room_id,
        start_time=cleanup_start,
        end_time=cleanup_end
    ).first()
    
    setup_appointment = None
    cleanup_appointment = None
    
    # Create setup block if it doesn't exist
    if not existing_setup:
        service_name = get_first_service_name(appointment)
        setup_appointment = Appointment(
            client_id=appointment.client_id,
            room_id=appointment.room_id,
            staff_id=appointment.staff_id,
            start_time=setup_start,
            end_time=setup_end,
            status="scheduled",
            notes=f"Setup time for {service_name}"
        )
        db.session.add(setup_appointment)
        db.session.flush()
        
        # Add setup service to the appointment
        setup_app_service = AppointmentService(
            appointment_id=setup_appointment.id,
            service_id=setup_service.id,
            price=0,
            is_addon=False
        )
        db.session.add(setup_app_service)
    else:
        setup_appointment = existing_setup
    
    # Create cleanup block if it doesn't exist
    if not existing_cleanup:
        service_name = get_first_service_name(appointment)
        cleanup_appointment = Appointment(
            client_id=appointment.client_id,
            room_id=appointment.room_id,
            staff_id=appointment.staff_id,
            start_time=cleanup_start,
            end_time=cleanup_end,
            status="scheduled",
            notes=f"Cleanup time after {service_name}"
        )
        db.session.add(cleanup_appointment)
        db.session.flush()
        
        # Add cleanup service to the appointment
        cleanup_app_service = AppointmentService(
            appointment_id=cleanup_appointment.id,
            service_id=cleanup_service.id,
            price=0,
            is_addon=False
        )
        db.session.add(cleanup_app_service)
    else:
        cleanup_appointment = existing_cleanup
    
    return (setup_appointment, cleanup_appointment)

def get_first_service_name(appointment):
    """Get the name of the first service in an appointment"""
    if appointment.appointment_services:
        service_id = appointment.appointment_services[0].service_id
        service = Service.query.get(service_id)
        if service:
            return service.name
    return "appointment"

def exclude_setup_cleanup_from_invoice(invoice_items):
    """
    Filter out setup and cleanup services from invoice items
    
    Args:
        invoice_items: List of items to be included in an invoice
        
    Returns:
        list: Filtered list with setup and cleanup items removed
    """
    setup_service = Service.query.filter_by(name="Room Setup").first()
    cleanup_service = Service.query.filter_by(name="Room Cleanup").first()
    
    # IDs of services to exclude
    exclude_ids = []
    if setup_service:
        exclude_ids.append(setup_service.id)
    if cleanup_service:
        exclude_ids.append(cleanup_service.id)
    
    # Filter out items with these service IDs
    filtered_items = [item for item in invoice_items if item.service_id not in exclude_ids]
    
    return filtered_items