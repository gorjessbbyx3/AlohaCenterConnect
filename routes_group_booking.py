"""
Routes for handling various room booking types:
1. Private room bookings for couples or individuals with pets (everyone starts/finishes together)
2. Group room bookings for multiple clients who don't need to be together
"""
from flask import render_template, request, redirect, url_for, flash, jsonify
from flask_login import current_user, login_required
from dateutil import parser
from datetime import datetime, timedelta

from app import app, db
from models import Room, Appointment, Client, GroupRoomBooking, Service

@app.route('/room-bookings', methods=['GET'])
@login_required
def room_bookings_home():
    """
    Main landing page for both types of room bookings
    """
    # Get private rooms (capacity = 2)
    private_rooms = Room.query.filter(Room.capacity <= 2, Room.is_active == True).all()
    
    # Get group rooms (capacity > 2)
    group_rooms = Room.query.filter(Room.capacity > 2, Room.is_active == True).all()
    
    # Get all clients for potential bookings
    clients = Client.query.order_by(Client.last_name, Client.first_name).all()
    
    # Get all active services
    services = Service.query.filter_by(is_active=True).all()
    
    return render_template(
        'room_bookings.html',
        private_rooms=private_rooms,
        group_rooms=group_rooms,
        clients=clients,
        services=services
    )

@app.route('/group-bookings', methods=['GET'])
@login_required
def view_group_bookings():
    """
    View group room bookings where multiple clients can book individual seats
    These are specifically for larger rooms with capacity > 2
    """
    # Get only group rooms (capacity > 2)
    group_rooms = Room.query.filter(Room.capacity > 2, Room.is_active == True).all()
    group_room_ids = [room.id for room in group_rooms]
    
    # Get all active group bookings with available seats in group rooms only
    available_group_bookings = Appointment.query.filter(
        Appointment.is_group_booking == True,
        Appointment.status.in_(['scheduled', 'checked-in']),
        Appointment.room_id.in_(group_room_ids),  # Only in group rooms
        Appointment.start_time > datetime.now(),  # Only future appointments
        # Must have at least one seat available
        Appointment.seats_booked < db.session.query(Room.capacity).filter(Room.id == Appointment.room_id).as_scalar()
    ).order_by(Appointment.start_time).all()
    
    # Get current seat allocations for each group booking
    for booking in available_group_bookings:
        # Get room capacity
        booking.room_capacity = booking.room.capacity
        
        # Get all seat assignments for this booking
        existing_bookings = GroupRoomBooking.query.filter_by(
            parent_appointment_id=booking.id
        ).all()
        
        # Count available seats
        booking.seats_available = booking.room_capacity - booking.seats_booked
        
        # Get assigned seat numbers
        booking.assigned_seats = [b.seat_number for b in existing_bookings]
    
    # Get all clients for dropdown
    clients = Client.query.order_by(Client.last_name, Client.first_name).all()
    
    return render_template(
        'group_bookings.html',
        group_bookings=available_group_bookings,
        clients=clients
    )

@app.route('/group-bookings/<int:appointment_id>/book-seat', methods=['POST'])
@login_required
def book_group_seat(appointment_id):
    """
    Book a seat in an existing group appointment
    """
    try:
        # Get the appointment
        appointment = Appointment.query.get_or_404(appointment_id)
        
        # Verify this is a group booking
        if not appointment.is_group_booking:
            flash('This is not a group booking appointment', 'danger')
            return redirect(url_for('view_group_bookings'))
        
        # Get form data
        client_id = request.form.get('client_id')
        notes = request.form.get('notes', '')
        
        if not client_id:
            flash('Client ID is required', 'danger')
            return redirect(url_for('view_group_bookings'))
        
        # Check if appointment still has capacity
        if appointment.seats_booked >= appointment.room.capacity:
            flash('This room is fully booked', 'danger')
            return redirect(url_for('view_group_bookings'))
            
        # Find the next available seat number
        existing_bookings = GroupRoomBooking.query.filter_by(
            parent_appointment_id=appointment_id
        ).all()
        existing_seat_numbers = [b.seat_number for b in existing_bookings]
        
        # Find first available number 
        seat_number = 1
        while seat_number in existing_seat_numbers:
            seat_number += 1
            
        # Create new group booking
        group_booking = GroupRoomBooking(
            parent_appointment_id=appointment_id,
            client_id=client_id,
            seat_number=seat_number,
            status='confirmed',
            notes=notes or 'Booked through group booking system'
        )
        db.session.add(group_booking)
        
        # Update the appointment's seats_booked count
        appointment.seats_booked += 1
        
        db.session.commit()
        
        flash(f'Seat successfully booked for client in the group room', 'success')
        
        # Redirect back to group bookings page
        return redirect(url_for('view_group_bookings'))
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error booking group seat: {str(e)}")
        flash(f"Error booking seat: {str(e)}", 'danger')
        return redirect(url_for('view_group_bookings'))

@app.route('/group-bookings/<int:appointment_id>/cancel-seat/<int:group_booking_id>', methods=['POST'])
@login_required
def cancel_group_seat(appointment_id, group_booking_id):
    """
    Cancel a seat in a group booking
    """
    try:
        # Get the group booking
        group_booking = GroupRoomBooking.query.get_or_404(group_booking_id)
        
        # Verify it belongs to the specified appointment
        if group_booking.parent_appointment_id != appointment_id:
            flash('Invalid booking information', 'danger')
            return redirect(url_for('view_group_bookings'))
        
        # Get the parent appointment
        appointment = Appointment.query.get(appointment_id)
        
        # Mark the booking as cancelled
        group_booking.status = 'cancelled'
        
        # Decrement the seats_booked count in the appointment
        if appointment.seats_booked > 1:  # Always leave at least 1 seat for the main client
            appointment.seats_booked -= 1
        
        db.session.commit()
        
        flash(f'Seat booking has been cancelled', 'success')
        
        # Redirect back to group bookings page
        return redirect(url_for('view_group_bookings'))
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error cancelling group seat: {str(e)}")
        flash(f"Error cancelling seat: {str(e)}", 'danger')
        return redirect(url_for('view_group_bookings'))