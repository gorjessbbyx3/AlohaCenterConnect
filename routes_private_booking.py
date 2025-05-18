"""
Routes to handle private room bookings
for couples or individuals with pets (all start/finish together)
"""
from flask import render_template, request, redirect, url_for, flash, jsonify
from flask_login import current_user, login_required
from dateutil import parser
from datetime import datetime, timedelta

from app import app, db
from models import Room, Appointment, Client, Service, Pet, AppointmentService

class CompanionInfo:
    """Simple class to store companion information for templates"""
    def __init__(self, name, is_pet=False, client_id=None, pet_type=None):
        self.name = name
        self.is_pet = is_pet
        self.client_id = client_id
        self.pet_type = pet_type

@app.route('/private-room-bookings', methods=['GET'])
@login_required
def view_private_bookings():
    """
    View private room bookings (for couples or individuals with pets)
    """
    # Get only active private rooms (capacity <= 2)
    private_rooms = Room.query.filter(Room.capacity <= 2, Room.is_active == True).all()
    
    # Log the available rooms for debugging
    app.logger.debug(f"Found {len(private_rooms)} active private rooms")
    
    # Add availability information
    for room in private_rooms:
        # Check if room is currently in use
        current_time = datetime.now()
        current_bookings = Appointment.query.filter(
            Appointment.room_id == room.id,
            Appointment.status.in_(['scheduled', 'checked-in']),
            Appointment.start_time <= current_time,
            Appointment.end_time >= current_time
        ).count()
        
        room.is_available = current_bookings == 0
    
    # Get upcoming private room bookings
    upcoming_bookings = Appointment.query.filter(
        Appointment.room_id.in_([r.id for r in private_rooms]),
        Appointment.status.in_(['scheduled', 'checked-in']),
        Appointment.start_time > datetime.now()
    ).order_by(Appointment.start_time).all()
    
    # Add companion information
    for booking in upcoming_bookings:
        # Check for notes about companions
        companion_info = None
        
        if booking.notes and ('with pet:' in booking.notes.lower() or 'with companion:' in booking.notes.lower()):
            note_parts = booking.notes.split(':', 1)
            if len(note_parts) > 1:
                companion_name = note_parts[1].strip()
                
                if 'with pet:' in booking.notes.lower():
                    # Extract pet type if available
                    pet_type = None
                    if '(' in companion_name and ')' in companion_name:
                        name_parts = companion_name.split('(', 1)
                        companion_name = name_parts[0].strip()
                        pet_type = name_parts[1].split(')', 1)[0].strip()
                    
                    companion_info = CompanionInfo(
                        name=companion_name,
                        is_pet=True,
                        pet_type=pet_type
                    )
                else:
                    companion_info = CompanionInfo(
                        name=companion_name,
                        is_pet=False
                    )
        
        booking.companion = companion_info
    
    # Get all clients for the booking form
    clients = Client.query.order_by(Client.last_name, Client.first_name).all()
    
    # Get all active services
    services = Service.query.filter_by(is_active=True).order_by(Service.name).all()
    
    return render_template(
        'private_room_bookings.html',
        private_rooms=private_rooms,
        upcoming_bookings=upcoming_bookings,
        clients=clients,
        services=services
    )

@app.route('/private-room-bookings/create', methods=['POST'])
@login_required
def create_private_booking():
    """
    Create a new private room booking (for couples or individuals with pets)
    """
    try:
        # Get form data
        client_id = request.form.get('client_id')
        room_id = request.form.get('room_id')
        appointment_date = request.form.get('appointment_date')
        start_time_str = request.form.get('start_time')
        end_time_str = request.form.get('end_time')
        notes = request.form.get('notes', '')
        add_blocks = request.form.get('add_blocks') == 'on'
        
        # Handle service IDs (could be a single value or list)
        service_ids = request.form.getlist('service_ids')
        
        # Validate required fields
        if not client_id or not room_id or not appointment_date or not start_time_str or not end_time_str:
            flash('All required fields must be filled out', 'danger')
            return redirect(url_for('view_private_bookings'))
        
        # Parse date and time
        try:
            start_time = parser.parse(f"{appointment_date} {start_time_str}")
            end_time = parser.parse(f"{appointment_date} {end_time_str}")
            
            # If end time is before start time, assume it's the next day
            if end_time < start_time:
                end_time = end_time + timedelta(days=1)
        except Exception as e:
            flash(f'Invalid date or time format: {str(e)}', 'danger')
            return redirect(url_for('view_private_bookings'))
        
        # Check room capacity
        room = Room.query.get(room_id)
        if not room:
            flash('Selected room not found', 'danger')
            return redirect(url_for('view_private_bookings'))
        
        # Handle companion information
        has_companion = request.form.get('has_companion') == 'on'
        companion_notes = ""
        
        if has_companion:
            companion_type = request.form.get('companion_type')
            companion_name = request.form.get('companion_name')
            
            if companion_type == 'pet':
                pet_type = request.form.get('pet_type')
                if pet_type == 'other':
                    pet_type = request.form.get('other_pet_type')
                
                if pet_type:
                    companion_notes = f"With Pet: {companion_name} ({pet_type})"
                else:
                    companion_notes = f"With Pet: {companion_name}"
            else:
                companion_client_id = request.form.get('companion_client_id')
                if companion_client_id:
                    companion = Client.query.get(companion_client_id)
                    if companion:
                        companion_name = f"{companion.first_name} {companion.last_name}"
                
                companion_notes = f"With Companion: {companion_name}"
        
        # Combine regular notes with companion notes
        if companion_notes:
            if notes:
                notes = f"{notes}\n\n{companion_notes}"
            else:
                notes = companion_notes
        
        # Check room availability
        existing_bookings = Appointment.query.filter(
            Appointment.room_id == room_id,
            Appointment.status.in_(['scheduled', 'checked-in']),
            Appointment.start_time < end_time,
            Appointment.end_time > start_time
        ).all()
        
        if existing_bookings:
            flash('This room is already booked during this time', 'danger')
            return redirect(url_for('view_private_bookings'))
        
        # Create the appointment
        appointment = Appointment(
            client_id=client_id,
            room_id=room_id,
            staff_id=current_user.id,
            start_time=start_time,
            end_time=end_time,
            notes=notes,
            is_group_booking=False,  # Private booking is not a group booking
            seats_booked=1 if not has_companion else 2  # 1 person or 2 if with companion/pet
        )
        
        db.session.add(appointment)
        db.session.flush()  # Get the appointment ID without committing
        
        # Add services to the appointment
        for service_id in service_ids:
            service = Service.query.get(service_id)
            if service:
                app_service = AppointmentService(
                    appointment_id=appointment.id,
                    service_id=service.id,
                    price=service.price,
                    is_addon=False
                )
                db.session.add(app_service)
        
        # Add setup and cleanup blocks if requested
        if add_blocks:
            # Add a 15-minute setup block before
            setup_start = start_time - timedelta(minutes=15)
            setup_end = start_time
            setup_appointment = Appointment(
                client_id=client_id,
                room_id=room_id,
                staff_id=current_user.id,
                start_time=setup_start,
                end_time=setup_end,
                notes="Setup time for private room booking",
                status="scheduled"
            )
            db.session.add(setup_appointment)
            
            # Add a 15-minute cleanup block after
            cleanup_start = end_time
            cleanup_end = end_time + timedelta(minutes=15)
            cleanup_appointment = Appointment(
                client_id=client_id,
                room_id=room_id,
                staff_id=current_user.id,
                start_time=cleanup_start,
                end_time=cleanup_end,
                notes="Cleanup time after private room booking",
                status="scheduled"
            )
            db.session.add(cleanup_appointment)
        
        db.session.commit()
        
        flash('Private room booking created successfully', 'success')
        return redirect(url_for('view_private_bookings'))
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error creating private room booking: {str(e)}")
        flash(f"Error creating booking: {str(e)}", 'danger')
        return redirect(url_for('view_private_bookings'))

@app.route('/private-room-bookings/<int:appointment_id>/cancel', methods=['POST'])
@login_required
def cancel_private_booking(appointment_id):
    """
    Cancel a private room booking
    """
    try:
        # Get the appointment
        appointment = Appointment.query.get_or_404(appointment_id)
        
        # Get cancellation notes if any
        cancellation_notes = request.form.get('cancellation_notes', '')
        
        # Update appointment status
        appointment.status = 'cancelled'
        
        # Add cancellation notes if provided
        if cancellation_notes:
            if appointment.notes:
                appointment.notes = f"{appointment.notes}\n\nCancellation Reason: {cancellation_notes}"
            else:
                appointment.notes = f"Cancellation Reason: {cancellation_notes}"
        
        db.session.commit()
        
        flash('Booking cancelled successfully', 'success')
        return redirect(url_for('view_private_bookings'))
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error cancelling private booking: {str(e)}")
        flash(f"Error cancelling booking: {str(e)}", 'danger')
        return redirect(url_for('view_private_bookings'))