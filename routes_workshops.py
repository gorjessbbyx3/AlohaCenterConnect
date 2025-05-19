"""
Workshop and Class Management Routes
This module provides routes for managing workshops, classes, and sessions
including scheduling, registration, and waitlist management.
"""
from flask import render_template, request, redirect, url_for, flash, jsonify
from flask_login import current_user, login_required
from datetime import datetime, timedelta, time
import json
import calendar

from app import app, db
from models_workshop import (
    Workshop, WorkshopSession, WorkshopRegistration,
    WorkshopWaitlist, WorkshopMaterial, RecurringWorkshopPattern
)
from models import User, Client, Room, Transaction
from utils import format_currency, send_email

# Workshop Management Routes
@app.route('/workshops', methods=['GET'])
@login_required
def workshops_home():
    """
    Main workshops/classes management page
    """
    # Get active workshops
    active_workshops = Workshop.query.filter_by(is_active=True).all()
    
    # Get upcoming workshop sessions
    upcoming_sessions = WorkshopSession.query.filter(
        WorkshopSession.start_time > datetime.now(),
        WorkshopSession.status != 'cancelled'
    ).order_by(WorkshopSession.start_time).limit(10).all()
    
    # Get staff who can instruct workshops
    instructors = User.query.filter(
        (User.role == 'staff') | (User.role == 'admin'),
        User.is_active == True
    ).all()
    
    # Get rooms that can be used for workshops
    rooms = Room.query.filter(
        Room.capacity > 2,  # Only rooms that can handle groups
        Room.is_active == True
    ).all()
    
    return render_template(
        'workshops/home.html',
        active_workshops=active_workshops,
        upcoming_sessions=upcoming_sessions,
        instructors=instructors,
        rooms=rooms
    )

@app.route('/workshops/new', methods=['GET', 'POST'])
@login_required
def create_workshop():
    """
    Create a new workshop or class
    """
    if request.method == 'POST':
        try:
            # Get form data
            name = request.form.get('name')
            description = request.form.get('description')
            duration = int(request.form.get('duration', 60))
            capacity = int(request.form.get('capacity', 10))
            price = float(request.form.get('price', 0))
            workshop_type = request.form.get('workshop_type', 'workshop')
            materials_included = request.form.get('materials_included')
            prerequisites = request.form.get('prerequisites')
            image_url = request.form.get('image_url')
            
            # Validate form data
            if not name:
                flash('Workshop name is required', 'danger')
                return redirect(url_for('create_workshop'))
            
            # Create new workshop
            workshop = Workshop(
                name=name,
                description=description,
                duration=duration,
                capacity=capacity,
                price=price,
                workshop_type=workshop_type,
                materials_included=materials_included,
                prerequisites=prerequisites,
                image_url=image_url
            )
            
            db.session.add(workshop)
            db.session.commit()
            
            flash(f'Workshop "{name}" created successfully', 'success')
            return redirect(url_for('workshop_details', workshop_id=workshop.id))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error creating workshop: {str(e)}")
            flash(f"Error creating workshop: {str(e)}", 'danger')
            return redirect(url_for('workshops_home'))
    
    # GET request - render form
    return render_template('workshops/create.html')

@app.route('/workshops/<int:workshop_id>', methods=['GET'])
@login_required
def workshop_details(workshop_id):
    """
    View workshop details and sessions
    """
    workshop = Workshop.query.get_or_404(workshop_id)
    
    # Get upcoming sessions for this workshop
    upcoming_sessions = WorkshopSession.query.filter(
        WorkshopSession.workshop_id == workshop_id,
        WorkshopSession.start_time > datetime.now(),
        WorkshopSession.status != 'cancelled'
    ).order_by(WorkshopSession.start_time).all()
    
    # Get past sessions for this workshop
    past_sessions = WorkshopSession.query.filter(
        WorkshopSession.workshop_id == workshop_id,
        WorkshopSession.start_time <= datetime.now()
    ).order_by(WorkshopSession.start_time.desc()).all()
    
    # Get materials for this workshop
    materials = WorkshopMaterial.query.filter_by(workshop_id=workshop_id).all()
    
    # Get recurring patterns
    recurring_patterns = RecurringWorkshopPattern.query.filter_by(
        workshop_id=workshop_id, 
        active=True
    ).all()
    
    return render_template(
        'workshops/details.html',
        workshop=workshop,
        upcoming_sessions=upcoming_sessions,
        past_sessions=past_sessions,
        materials=materials,
        recurring_patterns=recurring_patterns
    )

@app.route('/workshops/<int:workshop_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_workshop(workshop_id):
    """
    Edit an existing workshop
    """
    workshop = Workshop.query.get_or_404(workshop_id)
    
    if request.method == 'POST':
        try:
            # Get form data
            workshop.name = request.form.get('name')
            workshop.description = request.form.get('description')
            workshop.duration = int(request.form.get('duration', 60))
            workshop.capacity = int(request.form.get('capacity', 10))
            workshop.price = float(request.form.get('price', 0))
            workshop.workshop_type = request.form.get('workshop_type', 'workshop')
            workshop.materials_included = request.form.get('materials_included')
            workshop.prerequisites = request.form.get('prerequisites')
            workshop.image_url = request.form.get('image_url')
            workshop.is_active = bool(request.form.get('is_active', True))
            workshop.last_updated = datetime.utcnow()
            
            db.session.commit()
            
            flash(f'Workshop "{workshop.name}" updated successfully', 'success')
            return redirect(url_for('workshop_details', workshop_id=workshop.id))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error updating workshop: {str(e)}")
            flash(f"Error updating workshop: {str(e)}", 'danger')
            return redirect(url_for('edit_workshop', workshop_id=workshop_id))
    
    # GET request - render form
    return render_template('workshops/edit.html', workshop=workshop)

# Workshop Session Management
@app.route('/workshops/<int:workshop_id>/sessions/new', methods=['GET', 'POST'])
@login_required
def create_workshop_session(workshop_id):
    """
    Create a new session for a workshop
    """
    workshop = Workshop.query.get_or_404(workshop_id)
    
    if request.method == 'POST':
        try:
            # Get form data
            room_id = request.form.get('room_id')
            instructor_id = request.form.get('instructor_id')
            start_date = request.form.get('start_date')
            start_time = request.form.get('start_time')
            max_participants = request.form.get('max_participants')
            notes = request.form.get('notes')
            
            # Validate form data
            if not room_id or not instructor_id or not start_date or not start_time:
                flash('All required fields must be filled', 'danger')
                return redirect(url_for('create_workshop_session', workshop_id=workshop_id))
            
            # Parse start time
            start_datetime_str = f"{start_date} {start_time}"
            start_datetime = datetime.strptime(start_datetime_str, '%Y-%m-%d %H:%M')
            end_datetime = start_datetime + timedelta(minutes=workshop.duration)
            
            # Create workshop session
            session = WorkshopSession(
                workshop_id=workshop_id,
                room_id=room_id,
                instructor_id=instructor_id,
                start_time=start_datetime,
                end_time=end_datetime,
                max_participants=max_participants or workshop.capacity,
                notes=notes
            )
            
            db.session.add(session)
            db.session.commit()
            
            flash(f'Workshop session created for {start_datetime.strftime("%B %d, %Y at %I:%M %p")}', 'success')
            return redirect(url_for('workshop_details', workshop_id=workshop_id))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error creating workshop session: {str(e)}")
            flash(f"Error creating workshop session: {str(e)}", 'danger')
            return redirect(url_for('create_workshop_session', workshop_id=workshop_id))
    
    # GET request - render form
    instructors = User.query.filter(
        (User.role == 'staff') | (User.role == 'admin'),
        User.is_active == True
    ).all()
    
    rooms = Room.query.filter(
        Room.capacity >= workshop.capacity,
        Room.is_active == True
    ).all()
    
    return render_template(
        'workshops/create_session.html',
        workshop=workshop,
        instructors=instructors,
        rooms=rooms
    )

@app.route('/workshops/sessions/<int:session_id>', methods=['GET'])
@login_required
def session_details(session_id):
    """
    View details of a specific workshop session
    """
    session = WorkshopSession.query.get_or_404(session_id)
    workshop = session.workshop
    
    # Get registrations for this session
    registrations = WorkshopRegistration.query.filter_by(
        session_id=session_id
    ).all()
    
    # Get waitlist for this session
    waitlist = WorkshopWaitlist.query.filter_by(
        session_id=session_id
    ).order_by(WorkshopWaitlist.priority.desc(), WorkshopWaitlist.join_date).all()
    
    return render_template(
        'workshops/session_details.html',
        session=session,
        workshop=workshop,
        registrations=registrations,
        waitlist=waitlist
    )

@app.route('/workshops/sessions/<int:session_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_session(session_id):
    """
    Edit a workshop session
    """
    session = WorkshopSession.query.get_or_404(session_id)
    workshop = session.workshop
    
    if request.method == 'POST':
        try:
            # Get form data
            session.room_id = request.form.get('room_id')
            session.instructor_id = request.form.get('instructor_id')
            start_date = request.form.get('start_date')
            start_time = request.form.get('start_time')
            session.max_participants = request.form.get('max_participants') or workshop.capacity
            session.notes = request.form.get('notes')
            session.status = request.form.get('status')
            
            # Parse start time
            start_datetime_str = f"{start_date} {start_time}"
            start_datetime = datetime.strptime(start_datetime_str, '%Y-%m-%d %H:%M')
            end_datetime = start_datetime + timedelta(minutes=workshop.duration)
            
            session.start_time = start_datetime
            session.end_time = end_datetime
            session.updated_at = datetime.utcnow()
            
            db.session.commit()
            
            flash(f'Workshop session updated successfully', 'success')
            return redirect(url_for('session_details', session_id=session_id))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error updating workshop session: {str(e)}")
            flash(f"Error updating workshop session: {str(e)}", 'danger')
            return redirect(url_for('edit_session', session_id=session_id))
    
    # GET request - render form
    instructors = User.query.filter(
        (User.role == 'staff') | (User.role == 'admin'),
        User.is_active == True
    ).all()
    
    rooms = Room.query.filter(
        Room.capacity >= workshop.capacity,
        Room.is_active == True
    ).all()
    
    return render_template(
        'workshops/edit_session.html',
        session=session,
        workshop=workshop,
        instructors=instructors,
        rooms=rooms
    )

# Registration Management
@app.route('/workshops/sessions/<int:session_id>/register', methods=['GET', 'POST'])
@login_required
def register_client(session_id):
    """
    Register a client for a workshop session
    """
    session = WorkshopSession.query.get_or_404(session_id)
    workshop = session.workshop
    
    if request.method == 'POST':
        try:
            # Get form data
            client_id = request.form.get('client_id')
            special_needs = request.form.get('special_needs')
            notes = request.form.get('notes')
            
            # Validate client selection
            if not client_id:
                flash('You must select a client to register', 'danger')
                return redirect(url_for('register_client', session_id=session_id))
            
            # Check if client is already registered
            existing_registration = WorkshopRegistration.query.filter_by(
                session_id=session_id,
                client_id=client_id,
                status='registered'
            ).first()
            
            if existing_registration:
                flash('This client is already registered for this workshop session', 'warning')
                return redirect(url_for('session_details', session_id=session_id))
            
            # Check if session is full
            if session.is_full:
                # Add to waitlist instead
                waitlist_entry = WorkshopWaitlist(
                    session_id=session_id,
                    client_id=client_id,
                    notes=f"Attempted registration: {notes}"
                )
                db.session.add(waitlist_entry)
                db.session.commit()
                
                flash('This session is full. Client has been added to the waitlist.', 'warning')
                return redirect(url_for('session_details', session_id=session_id))
            
            # Create registration
            registration = WorkshopRegistration(
                session_id=session_id,
                client_id=client_id,
                special_needs=special_needs,
                notes=notes
            )
            
            # Update participant count
            session.current_participants += 1
            
            db.session.add(registration)
            db.session.commit()
            
            # Send confirmation email
            client = Client.query.get(client_id)
            if client and client.email:
                try:
                    send_workshop_confirmation_email(registration.id)
                    registration.confirmation_email_sent = True
                    db.session.commit()
                except Exception as e:
                    app.logger.error(f"Failed to send confirmation email: {str(e)}")
            
            flash(f'Client successfully registered for {workshop.name}', 'success')
            return redirect(url_for('session_details', session_id=session_id))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error registering client: {str(e)}")
            flash(f"Error registering client: {str(e)}", 'danger')
            return redirect(url_for('register_client', session_id=session_id))
    
    # GET request - render form
    clients = Client.query.order_by(Client.last_name, Client.first_name).all()
    
    return render_template(
        'workshops/register_client.html',
        session=session,
        workshop=workshop,
        clients=clients
    )

@app.route('/workshops/registrations/<int:registration_id>/cancel', methods=['POST'])
@login_required
def cancel_registration(registration_id):
    """
    Cancel a client's registration in a workshop
    """
    registration = WorkshopRegistration.query.get_or_404(registration_id)
    session = registration.session
    
    try:
        # Update registration status
        registration.status = 'cancelled'
        
        # Decrement participant count
        if session.current_participants > 0:
            session.current_participants -= 1
        
        db.session.commit()
        
        # Process from waitlist if available
        if session.available_spots > 0:
            process_waitlist(session.id)
        
        flash('Registration cancelled successfully', 'success')
        return redirect(url_for('session_details', session_id=session.id))
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error cancelling registration: {str(e)}")
        flash(f"Error cancelling registration: {str(e)}", 'danger')
        return redirect(url_for('session_details', session_id=session.id))

@app.route('/workshops/registrations/<int:registration_id>/check-in', methods=['POST'])
@login_required
def check_in_client(registration_id):
    """
    Check in a client for a workshop
    """
    registration = WorkshopRegistration.query.get_or_404(registration_id)
    
    try:
        registration.checked_in = True
        registration.check_in_time = datetime.utcnow()
        db.session.commit()
        
        flash('Client checked in successfully', 'success')
        return redirect(url_for('session_details', session_id=registration.session_id))
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error checking in client: {str(e)}")
        flash(f"Error checking in client: {str(e)}", 'danger')
        return redirect(url_for('session_details', session_id=registration.session_id))

# Waitlist Management
@app.route('/workshops/sessions/<int:session_id>/waitlist/add', methods=['POST'])
@login_required
def add_to_waitlist(session_id):
    """
    Add a client to the waitlist for a workshop
    """
    session = WorkshopSession.query.get_or_404(session_id)
    
    try:
        # Get form data
        client_id = request.form.get('client_id')
        priority = request.form.get('priority', 0)
        notes = request.form.get('notes')
        
        # Check if client is already on waitlist
        existing_waitlist = WorkshopWaitlist.query.filter_by(
            session_id=session_id,
            client_id=client_id
        ).first()
        
        if existing_waitlist:
            flash('This client is already on the waitlist for this session', 'warning')
            return redirect(url_for('session_details', session_id=session_id))
        
        # Add to waitlist
        waitlist_entry = WorkshopWaitlist(
            session_id=session_id,
            client_id=client_id,
            priority=priority,
            notes=notes
        )
        
        db.session.add(waitlist_entry)
        db.session.commit()
        
        flash('Client added to waitlist successfully', 'success')
        return redirect(url_for('session_details', session_id=session_id))
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error adding to waitlist: {str(e)}")
        flash(f"Error adding to waitlist: {str(e)}", 'danger')
        return redirect(url_for('session_details', session_id=session_id))

@app.route('/workshops/waitlist/<int:waitlist_id>/remove', methods=['POST'])
@login_required
def remove_from_waitlist(waitlist_id):
    """
    Remove a client from the waitlist
    """
    waitlist_entry = WorkshopWaitlist.query.get_or_404(waitlist_id)
    session_id = waitlist_entry.session_id
    
    try:
        db.session.delete(waitlist_entry)
        db.session.commit()
        
        flash('Client removed from waitlist', 'success')
        return redirect(url_for('session_details', session_id=session_id))
        
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error removing from waitlist: {str(e)}")
        flash(f"Error removing from waitlist: {str(e)}", 'danger')
        return redirect(url_for('session_details', session_id=session_id))

# Recurring Workshop Patterns
@app.route('/workshops/<int:workshop_id>/recurring', methods=['GET', 'POST'])
@login_required
def manage_recurring_patterns(workshop_id):
    """
    Manage recurring workshop patterns
    """
    workshop = Workshop.query.get_or_404(workshop_id)
    
    if request.method == 'POST':
        try:
            # Get form data
            instructor_id = request.form.get('instructor_id')
            room_id = request.form.get('room_id')
            day_of_week = int(request.form.get('day_of_week'))
            start_time_str = request.form.get('start_time')
            end_time_str = request.form.get('end_time')
            start_date = request.form.get('start_date')
            end_date = request.form.get('end_date')
            frequency = request.form.get('frequency', 'weekly')
            
            # Parse times
            start_time = datetime.strptime(start_time_str, '%H:%M').time()
            end_time = datetime.strptime(end_time_str, '%H:%M').time()
            
            # Parse dates
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            if end_date:
                end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            
            # Create pattern
            pattern = RecurringWorkshopPattern(
                workshop_id=workshop_id,
                instructor_id=instructor_id,
                room_id=room_id,
                day_of_week=day_of_week,
                start_time=start_time,
                end_time=end_time,
                start_date=start_date,
                end_date=end_date,
                frequency=frequency
            )
            
            db.session.add(pattern)
            db.session.commit()
            
            # Generate sessions based on pattern
            generate_recurring_sessions(pattern.id)
            
            flash('Recurring workshop pattern created successfully', 'success')
            return redirect(url_for('workshop_details', workshop_id=workshop_id))
            
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error creating recurring pattern: {str(e)}")
            flash(f"Error creating recurring pattern: {str(e)}", 'danger')
            return redirect(url_for('manage_recurring_patterns', workshop_id=workshop_id))
    
    # GET request - render form
    instructors = User.query.filter(
        (User.role == 'staff') | (User.role == 'admin'),
        User.is_active == True
    ).all()
    
    rooms = Room.query.filter(
        Room.capacity >= workshop.capacity,
        Room.is_active == True
    ).all()
    
    recurring_patterns = RecurringWorkshopPattern.query.filter_by(
        workshop_id=workshop_id
    ).all()
    
    return render_template(
        'workshops/recurring.html',
        workshop=workshop,
        instructors=instructors,
        rooms=rooms,
        recurring_patterns=recurring_patterns,
        days_of_week=list(enumerate(calendar.day_name))
    )

# Helper Functions
def send_workshop_confirmation_email(registration_id):
    """
    Send confirmation email for workshop registration
    """
    registration = WorkshopRegistration.query.get(registration_id)
    if not registration:
        return False
    
    session = registration.session
    workshop = session.workshop
    client = registration.client
    
    if not client.email:
        return False
    
    subject = f"Confirmation: {workshop.name} Registration"
    
    # Format date and time
    formatted_date = session.start_time.strftime("%A, %B %d, %Y")
    formatted_start_time = session.start_time.strftime("%I:%M %p")
    formatted_end_time = session.end_time.strftime("%I:%M %p")
    
    # Email content
    text_content = f"""
    Dear {client.first_name},
    
    Thank you for registering for {workshop.name}!
    
    Workshop Details:
    - Date: {formatted_date}
    - Time: {formatted_start_time} - {formatted_end_time}
    - Location: {session.room.name}
    - Instructor: {session.instructor.first_name} {session.instructor.last_name}
    
    Please arrive 10-15 minutes early to check in.
    
    {workshop.prerequisites or ''}
    
    What to bring:
    {workshop.materials_included or 'All materials are provided.'}
    
    If you need to cancel or reschedule, please contact us at least 24 hours in advance.
    
    We look forward to seeing you!
    
    Sincerely,
    Aloha Light Center
    """
    
    # Send email
    try:
        send_email(client.email, subject, text_content=text_content)
        return True
    except Exception as e:
        app.logger.error(f"Error sending confirmation email: {str(e)}")
        return False

def process_waitlist(session_id):
    """
    Process waitlist for a session with available spots
    """
    session = WorkshopSession.query.get(session_id)
    if not session or session.is_full:
        return False
    
    # Get next person on waitlist by priority then join date
    next_waitlisted = WorkshopWaitlist.query.filter_by(
        session_id=session_id
    ).order_by(
        WorkshopWaitlist.priority.desc(),
        WorkshopWaitlist.join_date
    ).first()
    
    if not next_waitlisted:
        return False
    
    try:
        # Create registration for this person
        registration = WorkshopRegistration(
            session_id=session_id,
            client_id=next_waitlisted.client_id,
            notes=f"Moved from waitlist: {next_waitlisted.notes}"
        )
        
        # Update session count
        session.current_participants += 1
        
        # Mark as notified
        next_waitlisted.notified = True
        next_waitlisted.notification_date = datetime.utcnow()
        
        db.session.add(registration)
        
        # Remove from waitlist
        db.session.delete(next_waitlisted)
        
        db.session.commit()
        
        # Send notification email
        client = Client.query.get(next_waitlisted.client_id)
        if client and client.email:
            try:
                send_waitlist_notification_email(registration.id)
                registration.confirmation_email_sent = True
                db.session.commit()
            except Exception as e:
                app.logger.error(f"Failed to send waitlist notification email: {str(e)}")
        
        return True
    
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error processing waitlist: {str(e)}")
        return False

def send_waitlist_notification_email(registration_id):
    """
    Send notification email when client is moved from waitlist to registered
    """
    registration = WorkshopRegistration.query.get(registration_id)
    if not registration:
        return False
    
    session = registration.session
    workshop = session.workshop
    client = registration.client
    
    if not client.email:
        return False
    
    subject = f"Good News: You're In! {workshop.name} Registration"
    
    # Format date and time
    formatted_date = session.start_time.strftime("%A, %B %d, %Y")
    formatted_start_time = session.start_time.strftime("%I:%M %p")
    formatted_end_time = session.end_time.strftime("%I:%M %p")
    
    # Email content
    text_content = f"""
    Dear {client.first_name},
    
    Great news! A spot has opened up in {workshop.name} and you've been moved from the waitlist to registered status.
    
    Workshop Details:
    - Date: {formatted_date}
    - Time: {formatted_start_time} - {formatted_end_time}
    - Location: {session.room.name}
    - Instructor: {session.instructor.first_name} {session.instructor.last_name}
    
    Please arrive 10-15 minutes early to check in.
    
    {workshop.prerequisites or ''}
    
    What to bring:
    {workshop.materials_included or 'All materials are provided.'}
    
    If you need to cancel your registration, please contact us as soon as possible so we can offer the spot to someone else.
    
    We look forward to seeing you!
    
    Sincerely,
    Aloha Light Center
    """
    
    # Send email
    try:
        send_email(client.email, subject, text_content=text_content)
        return True
    except Exception as e:
        app.logger.error(f"Error sending waitlist notification email: {str(e)}")
        return False

def generate_recurring_sessions(pattern_id):
    """
    Generate sessions based on a recurring pattern
    """
    pattern = RecurringWorkshopPattern.query.get(pattern_id)
    if not pattern:
        return False
    
    workshop = pattern.workshop
    
    # Calculate date range
    start_date = pattern.start_date
    end_date = pattern.end_date or (start_date + timedelta(days=180))  # Default to 6 months if no end date
    
    # Get day of week as integer (0-6, Monday is 0)
    pattern_day = pattern.day_of_week
    
    # Find first occurrence date
    current_date = start_date
    while current_date.weekday() != pattern_day:
        current_date += timedelta(days=1)
    
    # Create sessions
    sessions_created = 0
    while current_date <= end_date:
        # Create the datetime objects for start and end time
        start_datetime = datetime.combine(current_date, pattern.start_time)
        end_datetime = datetime.combine(current_date, pattern.end_time)
        
        # Create the session
        session = WorkshopSession(
            workshop_id=pattern.workshop_id,
            room_id=pattern.room_id,
            instructor_id=pattern.instructor_id,
            start_time=start_datetime,
            end_time=end_datetime,
            max_participants=workshop.capacity,
            notes=f"Auto-generated from recurring pattern"
        )
        
        db.session.add(session)
        sessions_created += 1
        
        # Move to next occurrence based on frequency
        if pattern.frequency == 'weekly':
            current_date += timedelta(days=7)
        elif pattern.frequency == 'biweekly':
            current_date += timedelta(days=14)
        elif pattern.frequency == 'monthly':
            # Move to same day in next month
            month = current_date.month + 1
            year = current_date.year + month // 13
            month = month % 12 or 12
            day = min(current_date.day, calendar.monthrange(year, month)[1])
            current_date = current_date.replace(year=year, month=month, day=day)
    
    try:
        db.session.commit()
        return sessions_created
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error generating recurring sessions: {str(e)}")
        return False