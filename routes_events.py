"""
Event Management Routes for Aloha Light Center

This module provides routes for creating, viewing, editing, and managing events,
as well as handling event registrations and integration with the appointment system.
"""
import os
import json
import logging
from datetime import datetime, timedelta

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from sqlalchemy import func, or_, and_

from app import app, db
from models import (
    Event, EventRegistration, Room, Client, Business, User, Service,
    Appointment, Transaction, TransactionItem
)
from utils import format_currency, send_notification

# Create blueprint
events_bp = Blueprint('events', __name__)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Event Routes
@events_bp.route('/events')
@login_required
def events_list():
    """Display a list of all events"""
    # Get filter parameters
    status_filter = request.args.get('status', 'all')
    date_filter = request.args.get('date', 'upcoming')
    
    # Base query
    query = Event.query
    
    # Apply status filter
    if status_filter != 'all':
        query = query.filter(Event.event_status == status_filter)
    
    # Apply date filter
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    if date_filter == 'upcoming':
        query = query.filter(Event.start_datetime >= today)
    elif date_filter == 'past':
        query = query.filter(Event.start_datetime < today)
    elif date_filter == 'thismonth':
        next_month = today.replace(day=28) + timedelta(days=4)
        first_day_next_month = next_month.replace(day=1)
        query = query.filter(
            and_(Event.start_datetime >= today, 
                 Event.start_datetime < first_day_next_month)
        )
    
    # Order events
    events = query.order_by(Event.start_datetime).all()
    
    # Get rooms for filtering
    rooms = Room.query.filter_by(is_active=True).all()
    
    return render_template(
        'events/list.html',
        events=events,
        rooms=rooms,
        status_filter=status_filter,
        date_filter=date_filter
    )

@events_bp.route('/events/calendar')
@login_required
def events_calendar():
    """Display events in a calendar view"""
    return render_template('events/calendar.html')

@events_bp.route('/events/calendar/data')
@login_required
def events_calendar_data():
    """API endpoint to provide event data for the calendar"""
    # Get date range from request
    start_date = request.args.get('start', None)
    end_date = request.args.get('end', None)
    
    if start_date:
        start_date = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
    else:
        start_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    if end_date:
        end_date = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
    else:
        end_date = start_date + timedelta(days=30)
    
    # Get events in range
    events = Event.query.filter(
        and_(Event.start_datetime >= start_date, 
             Event.start_datetime <= end_date)
    ).all()
    
    # Format events for calendar
    calendar_events = []
    for event in events:
        # Determine color based on event status
        color = '#3788d8'  # Default blue
        if event.event_status == 'canceled':
            color = '#dc3545'  # Red
        elif event.event_status == 'completed':
            color = '#28a745'  # Green
        
        # Create calendar event object
        calendar_event = {
            'id': event.id,
            'title': event.title,
            'start': event.start_datetime.isoformat(),
            'end': event.end_datetime.isoformat(),
            'url': url_for('events.event_detail', event_id=event.id),
            'backgroundColor': color,
            'borderColor': color,
            'extendedProps': {
                'location': event.location or '',
                'participants': event.current_participants,
                'maxParticipants': event.max_participants,
                'status': event.event_status
            }
        }
        calendar_events.append(calendar_event)
    
    return jsonify(calendar_events)

@events_bp.route('/events/new', methods=['GET', 'POST'])
@login_required
def event_new():
    """Create a new event"""
    if request.method == 'POST':
        try:
            # Get form data
            title = request.form.get('title')
            description = request.form.get('description')
            start_datetime = datetime.fromisoformat(request.form.get('start_datetime'))
            end_datetime = datetime.fromisoformat(request.form.get('end_datetime'))
            location = request.form.get('location')
            room_id = request.form.get('room_id')
            if room_id == '':
                room_id = None
            else:
                room_id = int(room_id)
            
            max_participants = request.form.get('max_participants')
            if max_participants == '':
                max_participants = None
            else:
                max_participants = int(max_participants)
            
            event_type = request.form.get('event_type')
            registration_required = request.form.get('registration_required') == 'on'
            
            registration_deadline = request.form.get('registration_deadline')
            if registration_deadline:
                registration_deadline = datetime.fromisoformat(registration_deadline)
            
            price = request.form.get('price')
            if price:
                price = float(price)
            else:
                price = 0
            
            is_public = request.form.get('is_public') == 'on'
            organizer_name = request.form.get('organizer_name')
            organizer_contact = request.form.get('organizer_contact')
            
            # Create new event
            event = Event(
                title=title,
                description=description,
                start_datetime=start_datetime,
                end_datetime=end_datetime,
                location=location,
                room_id=room_id,
                max_participants=max_participants,
                event_type=event_type,
                registration_required=registration_required,
                registration_deadline=registration_deadline,
                price=price,
                is_public=is_public,
                organizer_name=organizer_name,
                organizer_contact=organizer_contact,
                event_status='scheduled'
            )
            
            db.session.add(event)
            db.session.commit()
            
            # Create blocked time in appointment system if using a room
            if room_id:
                appointment = Appointment(
                    event_id=event.id,
                    room_id=room_id,
                    start_time=start_datetime,
                    end_time=end_datetime,
                    status='scheduled',
                    appointment_type='event',
                    notes=f"Reserved for event: {title}"
                )
                db.session.add(appointment)
                db.session.commit()
            
            flash(f'Event "{title}" created successfully!', 'success')
            return redirect(url_for('events.event_detail', event_id=event.id))
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error creating event: {e}")
            flash(f'Error creating event: {str(e)}', 'danger')
    
    # GET request - show the form
    rooms = Room.query.filter_by(is_active=True).all()
    
    return render_template(
        'events/new.html',
        rooms=rooms,
        event_types=['workshop', 'class', 'seminar', 'retreat', 'fundraiser', 'community', 'other']
    )

@events_bp.route('/events/<int:event_id>')
@login_required
def event_detail(event_id):
    """Show details for a specific event"""
    event = Event.query.get_or_404(event_id)
    registrations = EventRegistration.query.filter_by(event_id=event_id).all()
    
    # Get appointment if one exists
    appointment = Appointment.query.filter_by(event_id=event_id).first()
    
    return render_template(
        'events/detail.html',
        event=event,
        registrations=registrations,
        appointment=appointment
    )

@events_bp.route('/events/<int:event_id>/edit', methods=['GET', 'POST'])
@login_required
def event_edit(event_id):
    """Edit an event"""
    event = Event.query.get_or_404(event_id)
    
    if request.method == 'POST':
        try:
            # Update event with form data
            event.title = request.form.get('title')
            event.description = request.form.get('description')
            
            # Get start and end times
            new_start = datetime.fromisoformat(request.form.get('start_datetime'))
            new_end = datetime.fromisoformat(request.form.get('end_datetime'))
            
            # Track if times have changed
            times_changed = (new_start != event.start_datetime or 
                             new_end != event.end_datetime)
            
            event.start_datetime = new_start
            event.end_datetime = new_end
            
            event.location = request.form.get('location')
            
            # Handle room
            new_room_id = request.form.get('room_id')
            if new_room_id == '':
                new_room_id = None
            else:
                new_room_id = int(new_room_id)
            
            room_changed = new_room_id != event.room_id
            event.room_id = new_room_id
            
            # Other fields
            max_participants = request.form.get('max_participants')
            if max_participants == '':
                event.max_participants = None
            else:
                event.max_participants = int(max_participants)
            
            event.event_type = request.form.get('event_type')
            event.registration_required = request.form.get('registration_required') == 'on'
            
            registration_deadline = request.form.get('registration_deadline')
            if registration_deadline:
                event.registration_deadline = datetime.fromisoformat(registration_deadline)
            else:
                event.registration_deadline = None
            
            price = request.form.get('price')
            if price:
                event.price = float(price)
            else:
                event.price = 0
            
            event.is_public = request.form.get('is_public') == 'on'
            event.organizer_name = request.form.get('organizer_name')
            event.organizer_contact = request.form.get('organizer_contact')
            event.event_status = request.form.get('event_status')
            
            # Save event changes
            db.session.commit()
            
            # Update or create appointment if needed
            if event.room_id:
                appointment = Appointment.query.filter_by(event_id=event.id).first()
                
                if appointment:
                    # Update existing appointment
                    if room_changed:
                        appointment.room_id = event.room_id
                    
                    if times_changed:
                        appointment.start_time = event.start_datetime
                        appointment.end_time = event.end_datetime
                    
                    appointment.notes = f"Reserved for event: {event.title}"
                else:
                    # Create new appointment
                    appointment = Appointment(
                        event_id=event.id,
                        room_id=event.room_id,
                        start_time=event.start_datetime,
                        end_time=event.end_datetime,
                        status='scheduled',
                        appointment_type='event',
                        notes=f"Reserved for event: {event.title}"
                    )
                    db.session.add(appointment)
                
                db.session.commit()
            else:
                # Remove appointment if room was unassigned
                appointment = Appointment.query.filter_by(event_id=event.id).first()
                if appointment:
                    db.session.delete(appointment)
                    db.session.commit()
            
            flash(f'Event "{event.title}" updated successfully!', 'success')
            return redirect(url_for('events.event_detail', event_id=event.id))
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error updating event: {e}")
            flash(f'Error updating event: {str(e)}', 'danger')
    
    # GET request - show the form
    rooms = Room.query.filter_by(is_active=True).all()
    
    return render_template(
        'events/edit.html',
        event=event,
        rooms=rooms,
        event_types=['workshop', 'class', 'seminar', 'retreat', 'fundraiser', 'community', 'other']
    )

@events_bp.route('/events/<int:event_id>/delete', methods=['POST'])
@login_required
def event_delete(event_id):
    """Delete an event"""
    event = Event.query.get_or_404(event_id)
    
    try:
        # Delete associated appointment if exists
        appointment = Appointment.query.filter_by(event_id=event_id).first()
        if appointment:
            db.session.delete(appointment)
        
        # Store event title for flash message
        event_title = event.title
        
        # Delete event (will cascade delete registrations)
        db.session.delete(event)
        db.session.commit()
        
        flash(f'Event "{event_title}" has been deleted.', 'success')
        return redirect(url_for('events.events_list'))
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting event: {e}")
        flash(f'Error deleting event: {str(e)}', 'danger')
        return redirect(url_for('events.event_detail', event_id=event_id))

# Event Registration Routes
@events_bp.route('/events/<int:event_id>/register', methods=['GET', 'POST'])
@login_required
def event_register(event_id):
    """Register a client for an event"""
    event = Event.query.get_or_404(event_id)
    
    # Check if registration is still open
    now = datetime.now()
    if event.registration_deadline and now > event.registration_deadline:
        flash('Registration for this event has closed.', 'warning')
        return redirect(url_for('events.event_detail', event_id=event_id))
    
    # Check if event is full
    if event.is_fully_booked():
        flash('This event is fully booked.', 'warning')
        return redirect(url_for('events.event_detail', event_id=event_id))
    
    if request.method == 'POST':
        try:
            # Determine if registering a client or business
            registration_type = request.form.get('registration_type')
            
            client_id = None
            business_id = None
            
            if registration_type == 'client':
                client_id = int(request.form.get('client_id'))
                attendee_name = Client.query.get(client_id).first_name + ' ' + Client.query.get(client_id).last_name
                attendee_email = Client.query.get(client_id).email
                attendee_phone = Client.query.get(client_id).phone
            elif registration_type == 'business':
                business_id = int(request.form.get('business_id'))
                attendee_name = Business.query.get(business_id).name
                attendee_email = Business.query.get(business_id).email
                attendee_phone = Business.query.get(business_id).phone
            else:  # new attendee
                attendee_name = request.form.get('attendee_name')
                attendee_email = request.form.get('attendee_email')
                attendee_phone = request.form.get('attendee_phone')
            
            # Get registration details
            number_of_guests = int(request.form.get('number_of_guests', 1))
            special_requests = request.form.get('special_requests')
            notes = request.form.get('notes')
            
            # Check if enough space
            available_space = event.get_availability()
            if available_space is not None and number_of_guests > available_space:
                flash(f'Not enough space available. Only {available_space} spots left.', 'danger')
                return redirect(url_for('events.event_register', event_id=event_id))
            
            # Create registration
            registration = EventRegistration(
                event_id=event_id,
                client_id=client_id,
                business_id=business_id,
                attendee_name=attendee_name,
                attendee_email=attendee_email,
                attendee_phone=attendee_phone,
                special_requests=special_requests,
                number_of_guests=number_of_guests,
                notes=notes
            )
            
            # If event has a price, set payment status to pending
            if event.price > 0:
                registration.payment_status = 'pending'
                registration.payment_amount = event.price * number_of_guests
            else:
                registration.payment_status = 'paid'
                registration.payment_amount = 0
            
            db.session.add(registration)
            
            # Update participant count
            event.current_participants += number_of_guests
            
            db.session.commit()
            
            # If payment is required, redirect to payment page
            if event.price > 0:
                return redirect(url_for('events.registration_payment', registration_id=registration.id))
            
            flash(f'Successfully registered for "{event.title}"!', 'success')
            return redirect(url_for('events.event_detail', event_id=event_id))
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error registering for event: {e}")
            flash(f'Error registering for event: {str(e)}', 'danger')
    
    # GET request - show the form
    clients = Client.query.order_by(Client.last_name, Client.first_name).all()
    businesses = Business.query.order_by(Business.name).all()
    
    return render_template(
        'events/register.html',
        event=event,
        clients=clients,
        businesses=businesses
    )

@events_bp.route('/registrations/<int:registration_id>/payment', methods=['GET', 'POST'])
@login_required
def registration_payment(registration_id):
    """Process payment for event registration"""
    registration = EventRegistration.query.get_or_404(registration_id)
    event = Event.query.get(registration.event_id)
    
    if request.method == 'POST':
        try:
            # Process payment
            payment_method = request.form.get('payment_method')
            
            # Create transaction
            client_id = registration.client_id
            
            transaction = Transaction(
                client_id=client_id,
                date=datetime.now(),
                subtotal=registration.payment_amount,
                tax=0,
                total=registration.payment_amount,
                payment_method=payment_method,
                payment_status='completed',
                notes=f"Event registration: {event.title}"
            )
            
            db.session.add(transaction)
            db.session.flush()  # Get transaction ID without committing
            
            # Create transaction item
            transaction_item = TransactionItem(
                transaction_id=transaction.id,
                description=f"Event registration: {event.title} - {registration.number_of_guests} guests",
                quantity=registration.number_of_guests,
                price=event.price,
                amount=registration.payment_amount,
                item_type='event'
            )
            
            db.session.add(transaction_item)
            
            # Update registration
            registration.payment_status = 'paid'
            registration.transaction_id = str(transaction.id)
            
            db.session.commit()
            
            flash('Payment processed successfully!', 'success')
            return redirect(url_for('events.event_detail', event_id=event.id))
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error processing payment: {e}")
            flash(f'Error processing payment: {str(e)}', 'danger')
    
    return render_template(
        'events/payment.html',
        registration=registration,
        event=event
    )

@events_bp.route('/registrations/<int:registration_id>/cancel', methods=['POST'])
@login_required
def registration_cancel(registration_id):
    """Cancel an event registration"""
    registration = EventRegistration.query.get_or_404(registration_id)
    event = Event.query.get(registration.event_id)
    
    try:
        # Update registration status
        registration.status = 'canceled'
        
        # Reduce participant count
        event.current_participants -= registration.number_of_guests
        if event.current_participants < 0:
            event.current_participants = 0
        
        db.session.commit()
        
        flash('Registration has been canceled.', 'success')
        return redirect(url_for('events.event_detail', event_id=event.id))
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error canceling registration: {e}")
        flash(f'Error canceling registration: {str(e)}', 'danger')
        return redirect(url_for('events.event_detail', event_id=event.id))

# Register blueprint
app.register_blueprint(events_bp, url_prefix='/events')