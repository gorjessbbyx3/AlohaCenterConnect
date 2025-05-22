from datetime import datetime, timedelta
import json
import os
import logging
import uuid
import math
import requests
import io
import csv
from flask import render_template, request, redirect, url_for, flash, jsonify, session, send_file, make_response
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash
from dateutil import parser
from sqlalchemy import func
from pdf_generator import generate_invoice_pdf, generate_appointment_receipt

from app import app, db
import logging
# Configure logging for this module
logger = logging.getLogger(__name__)

from models import (
    User, Client, Pet, PetVaccination, ServiceCategory, Service, Package, PackageService,
    Room, Appointment, AppointmentService, Transaction, TransactionItem,
    GiftCard, GiftCardTransaction, Grant, GrantGoal, GrantAccomplishment,
    GrantTestimonial, IntakeForm, Notification, FundraisingCampaign, FundraisingDonation,
    GroupRoomBooking, Business
)
from appointment_reminders import send_reminders
from utils import calculate_tax, format_currency, send_notification, generate_gift_card_code
import calendly_integration
import stripe_integration
from api_routes import api

# Register API blueprint
app.register_blueprint(api)

# Pet Management routes
@app.route('/pets')
@login_required
def pets_list():
    """Display a list of all pets"""
    # Query parameters
    search = request.args.get('search', '')
    owner_type = request.args.get('owner_type', 'all')
    status = request.args.get('vaccination_status', 'all')
    
    # Base query
    query = Pet.query
    
    # Apply search filter
    if search:
        query = query.filter(
            func.lower(Pet.name).contains(search.lower()) |
            func.lower(Pet.species).contains(search.lower()) |
            func.lower(Pet.breed).contains(search.lower())
        )
    
    # Apply owner type filter
    if owner_type == 'client':
        query = query.filter(Pet.client_id.isnot(None))
    elif owner_type == 'business':
        query = query.filter(Pet.business_id.isnot(None))
    
    # Apply vaccination status filter
    if status == 'up-to-date':
        query = query.filter(Pet.vaccination_status == 'up-to-date')
    elif status == 'expired':
        query = query.filter(Pet.vaccination_status == 'expired')
    elif status == 'unknown':
        query = query.filter(Pet.vaccination_status == 'unknown')
    
    # Execute query and get pets
    pets = query.order_by(Pet.name).all()
    
    # Count pets by category
    total_pets = Pet.query.count()
    client_pets = Pet.query.filter(Pet.client_id.isnot(None)).count()
    business_pets = Pet.query.filter(Pet.business_id.isnot(None)).count()
    
    # Count pets by vaccination status
    up_to_date = Pet.query.filter(Pet.vaccination_status == 'up-to-date').count()
    expired = Pet.query.filter(Pet.vaccination_status == 'expired').count()
    unknown = Pet.query.filter(Pet.vaccination_status == 'unknown').count()
    
    return render_template(
        'pets/list.html',
        pets=pets,
        search=search,
        owner_type=owner_type,
        status=status,
        stats={
            'total': total_pets,
            'client': client_pets,
            'business': business_pets,
            'up_to_date': up_to_date,
            'expired': expired,
            'unknown': unknown
        }
    )

@app.route('/pets/<int:pet_id>')
@login_required
def pet_detail(pet_id):
    """Show details for a specific pet"""
    pet = Pet.query.get_or_404(pet_id)
    
    # Update vaccination status
    update_pet_vaccination_status(pet)
    
    # Get vaccinations
    vaccinations = PetVaccination.query.filter_by(pet_id=pet_id).order_by(PetVaccination.expiry_date.desc()).all()
    
    # Get past appointments
    appointments = Appointment.query.filter_by(pet_id=pet_id).order_by(Appointment.start_time.desc()).all()
    
    # Get owner information
    owner = None
    if pet.client_id:
        owner = {
            'type': 'client',
            'data': pet.client,
            'name': f"{pet.client.first_name} {pet.client.last_name}",
            'url': url_for('client_profile', client_id=pet.client_id)
        }
    elif pet.business_id:
        owner = {
            'type': 'business',
            'data': pet.business,
            'name': pet.business.name,
            'url': '#'
        }
    
    return render_template(
        'pets/detail.html',
        pet=pet,
        vaccinations=vaccinations,
        appointments=appointments,
        owner=owner,
        now=datetime.now()
    )
    
@app.route('/pets/<int:pet_id>/vaccinations/new', methods=['GET', 'POST'])
@login_required
def vaccination_new(pet_id):
    """Add a new vaccination record for a pet"""
    pet = Pet.query.get_or_404(pet_id)
    
    if request.method == 'POST':
        try:
            # Get form data
            vaccination_type = request.form.get('type')
            date_administered = datetime.fromisoformat(request.form.get('date_administered'))
            expiry_date = datetime.fromisoformat(request.form.get('expiry_date'))
            administered_by = request.form.get('administered_by')
            certificate_number = request.form.get('certificate_number')
            notes = request.form.get('notes')
            
            # Create new vaccination record
            vaccination = PetVaccination()
            vaccination.pet_id = pet_id
            vaccination.type = vaccination_type
            vaccination.date_administered = date_administered
            vaccination.expiry_date = expiry_date
            vaccination.administered_by = administered_by
            vaccination.certificate_number = certificate_number
            vaccination.notes = notes
            
            db.session.add(vaccination)
            db.session.commit()
            
            # Update pet's vaccination status
            update_pet_vaccination_status(pet)
            db.session.commit()
            
            flash(f'Vaccination record added for {pet.name}!', 'success')
            return redirect(url_for('pet_detail', pet_id=pet_id))
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error adding vaccination: {e}")
            flash(f'Error adding vaccination: {str(e)}', 'danger')
    
    # GET request - show the form
    # Get common vaccination types
    vaccination_types = [
        'Rabies', 
        'Distemper', 
        'Parvovirus', 
        'Bordetella', 
        'Leptospirosis', 
        'Lyme Disease',
        'Feline Leukemia',
        'Canine Influenza',
        'FVRCP',
        'Other'
    ]
    
    return render_template(
        'pets/vaccination_new.html',
        pet=pet,
        vaccination_types=vaccination_types
    )

# Helper function for pet vaccination status
def update_pet_vaccination_status(pet):
    """Update a pet's vaccination status based on its vaccination records"""
    # Get all vaccinations for the pet
    vaccinations = PetVaccination.query.filter_by(pet_id=pet.id).all()
    
    if not vaccinations:
        pet.vaccination_status = 'unknown'
        pet.vaccination_expiry = None
        return
    
    # Check if any vaccinations are valid
    now = datetime.now()
    valid_vaccinations = [v for v in vaccinations if v.expiry_date > now]
    
    if valid_vaccinations:
        # Pet has valid vaccinations
        pet.vaccination_status = 'up-to-date'
        # Set expiry to the soonest expiring vaccination
        next_expiry = min(valid_vaccinations, key=lambda v: v.expiry_date)
        pet.vaccination_expiry = next_expiry.expiry_date
    else:
        # All vaccinations are expired
        pet.vaccination_status = 'expired'
        # Set expiry to the most recently expired vaccination
        most_recent = max(vaccinations, key=lambda v: v.expiry_date)
        pet.vaccination_expiry = most_recent.expiry_date

# Light System routes
@app.route('/light-system')
@login_required
def light_system():
    """
    Render The Light System (TLS) page with spiritually compliant descriptions and handbook download.
    """
    # Get Light System related services
    light_services = Service.query.filter(
        (Service.name.ilike('%light%')) | 
        (Service.description.ilike('%light%')) |
        (Service.description.ilike('%energy%')) |
        (Service.description.ilike('%therapy%'))
    ).all()
    
    # Get all clients for the intake form dropdown
    clients = Client.query.order_by(Client.last_name, Client.first_name).all()
    
    return render_template(
        'light_system.html',
        light_services=light_services,
        clients=clients
    )

@app.route('/light-system/intake/<int:client_id>')
@app.route('/light-system/intake/<int:client_id>/<form_type>')
@login_required
def light_system_intake(client_id, form_type='general'):
    """
    Render the Light System intake and waiver form for a client.
    
    Args:
        client_id (int): Client ID
        form_type (str): Type of intake form
            - 'general': General Light System intake form
            - 'quantum': Quantum Synchronization intake form
            - 'coherence': Spiritual Coherence intake form
            - 'resonance': Frequency Resonance intake form
            - 'cellular': Cellular Regeneration intake form
    """
    client = Client.query.get_or_404(client_id)
    
    # Valid form types
    valid_forms = ['general', 'quantum', 'coherence', 'resonance', 'cellular']
    
    # Ensure valid form type
    if form_type not in valid_forms:
        form_type = 'general'
    
    # Check if client already has the requested Light System intake form
    form_type_key = f'light_system_{form_type}'
    existing_form = IntakeForm.query.filter_by(
        client_id=client_id,
        form_type=form_type_key
    ).first()
    
    # If form exists, pre-populate with existing data
    form_data = existing_form.form_data if existing_form else {}
    
    # Get form title and description based on form type
    form_titles = {
        'general': 'General Light System™ Intake',
        'quantum': 'Quantum Synchronization Intake',
        'coherence': 'Spiritual Coherence Intake',
        'resonance': 'Frequency Resonance Intake',
        'cellular': 'Cellular Regeneration Intake'
    }
    
    form_descriptions = {
        'general': 'This form gathers essential information to customize your Light System™ experience and documents your consent to our terms.',
        'quantum': 'Prepare for your Quantum Synchronization session by sharing your energetic state and spiritual goals.',
        'coherence': 'Help us tailor your Spiritual Coherence session to align with your unique spiritual frequency.',
        'resonance': 'Share your frequency sensitivity and vibrational patterns for an optimized Frequency Resonance session.',
        'cellular': 'Provide details about your cellular health awareness for a tailored Cellular Regeneration session.'
    }
    
    return render_template(
        'light_system_intake.html',
        client=client,
        form_data=form_data,
        form_type=form_type,
        form_type_key=form_type_key,
        form_title=form_titles[form_type],
        form_description=form_descriptions[form_type],
        valid_forms=valid_forms
    )

@app.route('/light-system/intake/<int:client_id>/submit', methods=['POST'])
@login_required
def submit_light_system_intake(client_id):
    """
    Process the Light System intake and waiver form submission.
    """
    try:
        client = Client.query.get_or_404(client_id)
        form_type = request.form.get('form_type_key', 'light_system_general')
        
        # Common form fields
        form_data = {
            'energyLevel': request.form.get('energyLevel'),
            'conditions': request.form.getlist('conditions'),
            'goals': request.form.get('goals'),
            'practices': request.form.getlist('practices'),
            'sensitivity': request.form.get('sensitivity'),
            'additionalInfo': request.form.get('additionalInfo'),
            'waiverAccepted': 'waiverAccepted' in request.form,
            'submittedAt': datetime.now().isoformat()
        }
        
        # Form-specific fields
        if 'quantum' in form_type:
            form_data.update({
                'synchronizationLevel': request.form.get('synchronizationLevel'),
                'quantumAwareness': request.form.get('quantumAwareness')
            })
        elif 'coherence' in form_type:
            form_data.update({
                'spiritualTraditions': request.form.getlist('spiritualTraditions'),
                'coherenceExperience': request.form.get('coherenceExperience')
            })
        elif 'resonance' in form_type:
            form_data.update({
                'resonanceExperience': request.form.get('resonanceExperience'),
                'frequencySensitivity': request.form.get('frequencySensitivity')
            })
        elif 'cellular' in form_type:
            form_data.update({
                'cellularAwareness': request.form.get('cellularAwareness'),
                'regenerationGoals': request.form.get('regenerationGoals')
            })
        
        # Check if client already has this type of Light System intake form
        existing_form = IntakeForm.query.filter_by(
            client_id=client_id,
            form_type=form_type
        ).first()
        
        if existing_form:
            # Update existing form
            existing_form.form_data = form_data
            existing_form.updated_at = datetime.now()
        else:
            # Create new form
            new_form = IntakeForm(
                client_id=client_id,
                form_type=form_type,
                form_data=form_data
            )
            db.session.add(new_form)
        
        db.session.commit()
        
        # Create notification for form submission
        notification_message = f"Light System {form_type.replace('light_system_', '').title()} intake form submitted by {client.first_name} {client.last_name}"
        send_notification("client", "Light System Intake Submitted", notification_message, client.id)
        
        flash('Light System intake form submitted successfully', 'success')
        return redirect(url_for('client_profile', client_id=client_id))
    except Exception as e:
        db.session.rollback()
        flash(f'Error submitting intake form: {str(e)}', 'error')
        return redirect(url_for('light_system_intake', client_id=client_id))

# Checkout routes

@app.route('/checkout/<int:client_id>', methods=['GET'])
@app.route('/checkout/<int:client_id>/<org_type>', methods=['GET'])
@login_required
def client_checkout(client_id, org_type='nonprofit'):
    """
    Render checkout page for a client.
    
    Args:
        client_id (int): Client ID
        org_type (str): Organization type ('nonprofit' or 'business')
    """
    # Get client info
    client = Client.query.get_or_404(client_id)
    
    # Get items to check out (could be from cart or appointment)
    # For demo purposes, we'll use sample data
    items = []
    subtotal = 0
    
    # Get appointment items if specified in query string
    appointment_id = request.args.get('appointment_id')
    if appointment_id:
        # Get appointment services
        appointment = Appointment.query.get(appointment_id)
        if appointment:
            items = [
                {
                    'id': svc.service_id,
                    'name': svc.service.name,
                    'type': 'service',
                    'quantity': 1,
                    'price': svc.price
                }
                for svc in appointment.appointment_services
            ]
    else:
        # Sample items for demo
        items = [
            {
                'id': 1,
                'name': 'Massage Therapy',
                'type': 'service',
                'quantity': 1,
                'price': 85.00
            },
            {
                'id': 2,
                'name': 'Aromatherapy',
                'type': 'addon',
                'quantity': 1,
                'price': 15.00
            }
        ]
    
    # Calculate subtotal
    subtotal = sum(item['price'] * item['quantity'] for item in items)
    
    # Calculate tax
    tax_rate = 0.04  # 4% tax rate
    tax = subtotal * tax_rate
    
    # Calculate total
    total = subtotal + tax
    
    # Available add-ons
    addons = [
        {
            'id': 3,
            'name': 'Hot Stone Treatment',
            'price': 25.00
        },
        {
            'id': 4,
            'name': 'Essential Oil Blend',
            'price': 12.00
        },
        {
            'id': 5,
            'name': 'Cupping Therapy',
            'price': 35.00
        },
        {
            'id': 6,
            'name': 'Foot Scrub',
            'price': 18.00
        }
    ]
    
    # Get Stripe publishable key for the organization type
    stripe_publishable_key = stripe_integration.get_publishable_key(org_type)
    
    return render_template('checkout.html',
                          client=client,
                          items=items,
                          addons=addons,
                          subtotal=subtotal,
                          tax_rate=tax_rate,
                          tax=tax,
                          total=total,
                          org_type=org_type,
                          stripe_publishable_key=stripe_publishable_key)

# Routes for authentication
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            next_page = request.args.get('next')
            # Validate that next_page is a relative URL to prevent open redirect
            if next_page:
                from urllib.parse import urlparse
                parsed_url = urlparse(next_page)
                # Ensure the URL has no netloc component (domain) and is relative
                if parsed_url.netloc or not next_page.startswith('/'):
                    next_page = None
            return redirect(next_page or url_for('dashboard'))
        else:
            flash('Invalid energy signature. Please realign your access credentials.', 'error')
    
    # Pass current year to the template
    current_year = datetime.now().year
    return render_template('login.html', current_year=current_year)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

# Feedback route
@app.route('/feedback')
@login_required
def feedback():
    """
    Render client feedback page
    """
    return render_template('feedback.html')

# Staff route
@app.route('/staff')
@login_required
def staff():
    """
    Render staff management page
    """
    staff_list = User.query.all()
    return render_template('staff.html', staff=staff_list)

# Reports route
@app.route('/reports', methods=['GET', 'POST'])
@login_required
def reports():
    """
    Render financial reports and analytics page with comprehensive reporting options
    """
    try:
        # Process date range if submitted
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        report_type = request.args.get('report_type', 'monthly')
        
        # Set default date range (last 30 days) if not provided
        if not start_date:
            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
            
        # Parse date strings to datetime objects
        start_date_obj = datetime.strptime(start_date, '%Y-%m-%d')
        end_date_obj = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1) - timedelta(seconds=1)  # End of day
        
        # Get transactions for financial reports within date range
        transactions = Transaction.query.filter(
            Transaction.transaction_date.between(start_date_obj, end_date_obj)
        ).order_by(Transaction.transaction_date.desc()).all()
        
        # Get recent transactions for transaction register (limit 50)
        recent_transactions = Transaction.query.order_by(Transaction.transaction_date.desc()).limit(50).all()
        
        # Generate daily revenue data for reports
        daily_revenue = {}
        for transaction in Transaction.query.filter(
            Transaction.transaction_date.between(start_date_obj, end_date_obj)
        ).all():
            date_str = transaction.transaction_date.strftime('%Y-%m-%d')
            if date_str not in daily_revenue:
                daily_revenue[date_str] = {
                    'date': date_str,
                    'total': 0,
                    'count': 0,
                    'services': 0,
                    'products': 0,
                    'donations': 0,
                    'other': 0
                }
            
            daily_revenue[date_str]['total'] += transaction.total
            daily_revenue[date_str]['count'] += 1
            
            # Categorize transaction items
            for item in transaction.items:
                if hasattr(item, 'item_type'):
                    if item.item_type == 'service':
                        daily_revenue[date_str]['services'] += item.price
                    elif item.item_type == 'product':
                        daily_revenue[date_str]['products'] += item.price
                    elif item.item_type == 'donation':
                        daily_revenue[date_str]['donations'] += item.price
                    else:
                        daily_revenue[date_str]['other'] += item.price
                else:
                    daily_revenue[date_str]['other'] += item.price
        
        # Convert to list and sort by date
        daily_revenue_list = list(daily_revenue.values())
        daily_revenue_list.sort(key=lambda x: x['date'])
        
        # Generate monthly revenue summary
        monthly_revenue = {}
        for date_str, data in daily_revenue.items():
            month_str = date_str[:7]  # YYYY-MM
            if month_str not in monthly_revenue:
                monthly_revenue[month_str] = {
                    'month': month_str,
                    'total': 0,
                    'count': 0,
                    'services': 0,
                    'products': 0,
                    'donations': 0,
                    'other': 0
                }
            
            monthly_revenue[month_str]['total'] += data['total']
            monthly_revenue[month_str]['count'] += data['count']
            monthly_revenue[month_str]['services'] += data['services']
            monthly_revenue[month_str]['products'] += data['products']
            monthly_revenue[month_str]['donations'] += data['donations']
            monthly_revenue[month_str]['other'] += data['other']
        
        # Convert to list and sort by month
        monthly_revenue_list = list(monthly_revenue.values())
        monthly_revenue_list.sort(key=lambda x: x['month'])
        
        # Get donation reports
        donations = FundraisingDonation.query.filter(
            FundraisingDonation.created_at.between(start_date_obj, end_date_obj)
        ).order_by(FundraisingDonation.created_at.desc()).all()
        
        # Get active fundraising campaigns
        campaigns = FundraisingCampaign.query.filter_by(is_active=True).all()
        
        # Calculate top services by revenue
        service_revenue = {}
        for transaction in transactions:
            for item in transaction.items:
                if hasattr(item, 'service_id') and item.service_id:
                    service_id = item.service_id
                    if service_id not in service_revenue:
                        service = Service.query.get(service_id)
                        service_name = service.name if service else f"Service #{service_id}"
                        service_revenue[service_id] = {
                            'id': service_id,
                            'name': service_name,
                            'revenue': 0,
                            'count': 0
                        }
                    service_revenue[service_id]['revenue'] += item.price
                    service_revenue[service_id]['count'] += 1
        
        # Sort services by revenue
        top_services = sorted(
            service_revenue.values(), 
            key=lambda x: x['revenue'], 
            reverse=True
        )[:10]  # Top 10 services
        
        # Calculate statistics
        total_revenue = sum(t.total for t in transactions) if transactions else 0
        avg_transaction = total_revenue / len(transactions) if transactions else 0
        total_donations = sum(d.amount for d in donations) if donations else 0
        donation_count = len(donations)
        
        # Get grant-related metrics 
        active_grants = Grant.query.filter_by(status='active').all()
        pending_grants = Grant.query.filter_by(status='pending').all()
        completed_grants = Grant.query.filter_by(status='completed').all()
        upcoming_grants = Grant.query.filter_by(status='upcoming').all()
        total_grant_funding = sum(float(g.amount or 0) for g in active_grants)
        
        # Calculate revenue by payment method
        payment_methods = {}
        for transaction in transactions:
            method = transaction.payment_method or 'Other'
            if method not in payment_methods:
                payment_methods[method] = 0
            payment_methods[method] += transaction.total
        
        # Convert to list for chart display
        payment_methods_list = [
            {'method': method, 'amount': amount}
            for method, amount in payment_methods.items()
        ]
        
        # Calculate recurring donor statistics
        recurring_donors_count = 0
        new_donors_count = 0
        this_month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        # Get all service categories for the reports
        service_categories = ServiceCategory.query.all()
        
        return render_template(
            'reports.html',
            transactions=recent_transactions,
            start_date=start_date,
            end_date=end_date,
            report_type=report_type,
            total_revenue=total_revenue,
            avg_transaction=avg_transaction,
            daily_revenue=daily_revenue_list,
            monthly_revenue=monthly_revenue_list,
            top_services=top_services,
            payment_methods=payment_methods_list,
            donations=donations,
            campaigns=campaigns,
            total_donations=total_donations,
            donation_count=donation_count,
            recurring_donors_count=recurring_donors_count,
            new_donors_count=new_donors_count,
            financial_reports=donations[:5],  # Use most recent donations for financial reports section
            active_grants=active_grants,
            pending_grants=pending_grants,
            completed_grants=completed_grants,
            upcoming_grants=upcoming_grants,
            total_grant_funding=total_grant_funding,
            service_categories=service_categories,
            format_currency=format_currency,
            current_year=datetime.now().year
        )
    except Exception as e:
        app.logger.error(f"Error loading reports: {str(e)}", exc_info=True)
        flash(f'Error loading reports: {str(e)}', 'error')
        return render_template('reports.html')

# Save sticky note
@app.route('/save-note', methods=['POST'])
@login_required
def save_note():
    """
    Save sticky note content for the current user
    """
    try:
        data = request.get_json()
        note_content = data.get('content', '')
        
        # Update user preferences with sticky note content
        preferences = current_user.preferences
        preferences['sticky_note'] = note_content
        current_user.preferences = preferences
        
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        app.logger.error(f"Error saving note: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

# Dashboard route
@app.route('/')
@login_required
def dashboard():
    # Get upcoming appointments
    upcoming_appointments = Appointment.query.filter(
        Appointment.start_time >= datetime.now(),
        Appointment.status.in_(['scheduled', 'checked-in'])
    ).order_by(Appointment.start_time).limit(5).all()
    
    # Get staff and practitioners for Staff Management widget
    users = User.query.filter(User.role.in_(['practitioner', 'staff', 'volunteer'])).order_by(User.username).all()
    
    # Get room status, sorted alphabetically
    rooms = Room.query.filter_by(is_active=True).order_by(Room.name).all()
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
        
        # Calculate total chairs occupied
        occupied_chairs = 0
        for appt in current_appointments:
            # For group bookings, count the seats booked
            if appt.is_group_booking and appt.seats_booked:
                occupied_chairs += appt.seats_booked
            else:
                # For regular appointments, count as 1 chair
                occupied_chairs += 1
                
        # Set a default current appointment for display
        current_appointment = current_appointments[0] if current_appointments else None
        
        # Create available chairs array for display (occupied chairs shown first)
        chairs = []
        for i in range(room.capacity):
            if i < occupied_chairs:
                chairs.append(True)  # Occupied chair
            else:
                chairs.append(False)  # Available chair
        
        room_status.append({
            'room': room,
            'current_appointment': current_appointment,
            'chairs': chairs,
            'occupied_chairs': occupied_chairs,
            'available_chairs': room.capacity - occupied_chairs,
            'is_available': occupied_chairs < room.capacity,
            'is_full': occupied_chairs >= room.capacity
        })
    
    # Get unread notifications
    notifications = Notification.query.filter_by(
        user_id=current_user.id, 
        is_read=False
    ).order_by(Notification.created_at.desc()).limit(5).all()
    
    # Get all grants for dashboard widget
    active_grants = Grant.query.filter_by(status='active').all()
    pending_grants = Grant.query.filter_by(status='pending').all()
    completed_grants = Grant.query.filter_by(status='completed').all()
    upcoming_grants = Grant.query.filter_by(status='upcoming').all()
    all_grants = Grant.query.all()
    
    # Calculate grant metrics for dashboard widget
    active_count = len(active_grants)
    pending_count = len(pending_grants)
    completed_count = len(completed_grants)
    upcoming_count = len(upcoming_grants)
    
    # Calculate funding metrics
    total_funding = sum(float(grant.amount or 0) for grant in all_grants)
    active_funding = sum(float(grant.amount or 0) for grant in active_grants)
    pending_funding = sum(float(grant.amount or 0) for grant in pending_grants)
    completed_funding = sum(float(grant.amount or 0) for grant in completed_grants)
    spent_amount = total_funding * 0.45  # Example: 45% of total funding spent
    
    # Get today's appointments
    today = datetime.now().date()
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())
    
    today_appointments = Appointment.query.filter(
        Appointment.start_time >= today_start,
        Appointment.start_time <= today_end
    ).order_by(Appointment.start_time).all()
    
    # Get services and packages
    services = Service.query.filter_by(is_active=True).all()
    packages = Package.query.filter_by(is_active=True).all()
    
    # Format current date for display using spiritual language
    current_date = datetime.now().strftime("%B %d, %Y")
    
    # Get sticky note content for the current user
    sticky_note_content = ""
    if hasattr(current_user, 'preferences') and current_user.preferences:
        if isinstance(current_user.preferences, dict) and 'sticky_note' in current_user.preferences:
            sticky_note_content = current_user.preferences.get('sticky_note', '')
    
    # Calculate metrics for dashboard
    appointments_today = len(today_appointments)
    clients_booked = len(set([appt.client_id for appt in upcoming_appointments])) if upcoming_appointments else 0
    revenue_percentage = 75  # Example: 75% of monthly goal
    daily_revenue = 450.00  # Example daily revenue
    
    # Calculate financial summary metrics
    monthly_revenue = 8750.00  # Example monthly revenue
    monthly_appointments = 48  # Example monthly appointments count
    monthly_new_clients = 12  # Example new clients this month
    grant_funding = 25000.00  # Example available grant funding
    
    # Get fundraising campaigns
    from models import FundraisingCampaign, FundraisingDonation
    
    # Get featured campaigns for the main widget
    featured_campaigns = FundraisingCampaign.query.filter_by(
        is_active=True,
        is_featured=True
    ).order_by(FundraisingCampaign.end_date).limit(2).all()
    
    # Get all active campaigns
    active_campaigns = FundraisingCampaign.query.filter_by(
        is_active=True
    ).order_by(FundraisingCampaign.end_date).all()
    
    # Get recent donations
    recent_donations = FundraisingDonation.query.order_by(
        FundraisingDonation.created_at.desc()
    ).limit(5).all()
    
    # Calculate fundraising stats
    total_raised = db.session.query(func.sum(FundraisingCampaign.current_amount)).scalar() or 0
    total_goal = db.session.query(func.sum(FundraisingCampaign.target_amount)).filter_by(is_active=True).scalar() or 0
    total_donors = FundraisingDonation.query.distinct(FundraisingDonation.donor_email).count()
    campaign_count = FundraisingCampaign.query.filter_by(is_active=True).count()
    
    # Fundraising stats dictionary for dashboard
    fundraising_stats = {
        'total_raised': total_raised,
        'total_goal': total_goal,
        'progress_percentage': int((total_raised / total_goal * 100) if total_goal > 0 else 0),
        'total_donors': total_donors,
        'campaign_count': campaign_count
    }
    
    return render_template(
        'basic_dashboard.html',
        upcoming_appointments=upcoming_appointments,
        room_status=room_status,
        rooms=rooms,
        timedelta=timedelta,
        now=datetime.now(),
        notifications=notifications,
        active_grants=active_grants,
        pending_grants=pending_grants,
        completed_grants=completed_grants,
        upcoming_grants=upcoming_grants,
        grants=all_grants,
        today_appointments=today_appointments,
        services=services,
        packages=packages,
        featured_campaigns=featured_campaigns,
        active_campaigns=active_campaigns, 
        campaigns=featured_campaigns,
        recent_donations=recent_donations,
        fundraising_stats=fundraising_stats,
        current_date=current_date,
        sticky_note_content=sticky_note_content,
        appointments_today=appointments_today,
        clients_booked=clients_booked,
        revenue_percentage=revenue_percentage,
        daily_revenue=daily_revenue,
        monthly_revenue=monthly_revenue,
        users=users,
        monthly_appointments=monthly_appointments,
        monthly_new_clients=monthly_new_clients,
        grant_funding=grant_funding,
        # Grant widget variables
        active_count=active_count,
        pending_count=pending_count,
        completed_count=completed_count,
        upcoming_count=upcoming_count,
        total_funding=total_funding,
        active_funding=active_funding,
        pending_funding=pending_funding,
        completed_funding=completed_funding,
        spent_amount=spent_amount,
        # Fundraising variables are already included above
    )

# Fundraising routes
@app.route('/fundraising')
@login_required
def fundraising():
    """
    Render the fundraising management page
    """
    # Get all campaigns
    campaigns = FundraisingCampaign.query.order_by(FundraisingCampaign.end_date).all()
    
    # Get recent donations
    donations = FundraisingDonation.query.order_by(
        FundraisingDonation.created_at.desc()
    ).all()
    
    # Calculate fundraising stats
    total_raised = db.session.query(func.sum(FundraisingCampaign.current_amount)).scalar() or 0
    total_goal = db.session.query(func.sum(FundraisingCampaign.target_amount)).scalar() or 0
    
    return render_template(
        'fundraising.html',
        campaigns=campaigns,
        donations=donations,
        total_raised=total_raised,
        total_goal=total_goal,
        now=datetime.now(),
        timedelta=timedelta
    )

@app.route('/create-campaign', methods=['POST'])
@login_required
def create_campaign():
    """Create a new fundraising campaign"""
    name = request.form.get('name')
    description = request.form.get('description')
    target_amount = float(request.form.get('target_amount', 0))
    end_date = request.form.get('end_date')
    
    if end_date:
        end_date = datetime.strptime(end_date, '%Y-%m-%d')
    
    campaign = FundraisingCampaign(
        name=name,
        description=description,
        target_amount=target_amount,
        current_amount=0,
        is_active=True,
        end_date=end_date
    )
    
    db.session.add(campaign)
    db.session.commit()
    
    flash(f'Fundraising campaign "{name}" created successfully!', 'success')
    return redirect(url_for('fundraising'))

@app.route('/create-manual-donation', methods=['POST'])
@login_required
def create_manual_donation():
    """Record a manual donation"""
    campaign_id = request.form.get('campaign_id')
    donor_name = request.form.get('donor_name')
    donor_email = request.form.get('donor_email')
    amount = float(request.form.get('amount', 0))
    is_anonymous = 'is_anonymous' in request.form
    message = request.form.get('message')
    
    donation = FundraisingDonation(
        campaign_id=campaign_id if campaign_id else None,
        donor_name=donor_name,
        donor_email=donor_email,
        amount=amount,
        is_anonymous=is_anonymous,
        message=message
    )
    
    db.session.add(donation)
    
    # Update campaign amount if associated with a campaign
    if campaign_id:
        campaign = FundraisingCampaign.query.get(campaign_id)
        if campaign:
            campaign.current_amount += amount
    
    db.session.commit()
    
    flash(f'Donation of ${amount:.2f} recorded successfully!', 'success')
    return redirect(url_for('fundraising'))

@app.route('/api/fundraising/toggle-status', methods=['POST'])
@login_required
def toggle_campaign_status():
    """Toggle campaign active status"""
    data = request.json
    campaign_id = data.get('campaign_id')
    is_active = data.get('is_active')
    
    campaign = FundraisingCampaign.query.get(campaign_id)
    if not campaign:
        return jsonify({'success': False, 'message': 'Campaign not found'})
    
    campaign.is_active = is_active
    db.session.commit()
    
    status = "activated" if is_active else "paused"
    return jsonify({
        'success': True, 
        'message': f'Campaign {status} successfully'
    })

# Appointment routes
@app.route('/new-appointment')
@login_required
def new_appointment():
    """
    Render the page for creating a new appointment
    """
    # Get available rooms
    rooms = Room.query.filter_by(is_active=True).all()
    
    # Get all clients
    clients = Client.query.order_by(Client.last_name, Client.first_name).all()
    
    # Get available services
    services = Service.query.filter_by(is_active=True).all()
    
    return render_template(
        'new_appointment.html',
        rooms=rooms,
        clients=clients,
        services=services
    )

@app.route('/appointments')
@login_required
def appointments():
    # Get the selected date from URL parameters or default to today
    date_param = request.args.get('date')
    selected_date = None
    
    if date_param:
        try:
            selected_date = datetime.strptime(date_param, '%Y-%m-%d').date()
        except ValueError:
            selected_date = datetime.now().date()
    else:
        selected_date = datetime.now().date()
    
    # Format selected date for template use
    selected_date_str = selected_date.strftime('%Y-%m-%d')
    
    # Set up start and end dates for the weekly view
    start_date = request.args.get('start_date', selected_date.isoformat())
    end_date = request.args.get('end_date', (selected_date + timedelta(days=6)).isoformat())
    
    try:
        start_date = parser.parse(start_date).date()
        end_date = parser.parse(end_date).date()
    except:
        # Default to current week (Monday to Sunday)
        today = datetime.now().date()
        start_date = today - timedelta(days=today.weekday())  # Monday
        end_date = start_date + timedelta(days=6)  # Sunday
    
    start = datetime.combine(start_date, datetime.min.time())
    end = datetime.combine(end_date, datetime.max.time())
    
    appointments = Appointment.query.filter(
        Appointment.start_time >= start,
        Appointment.start_time <= end
    ).order_by(Appointment.start_time).all()
    
    rooms = Room.query.filter_by(is_active=True).all()
    clients = Client.query.all()
    services = Service.query.filter_by(is_active=True).all()
    
    # Prepare date objects for the template
    # Also prepare the date strings for each day of the week
    week_dates = []
    for day_offset in range(7):
        day_date = start_date + timedelta(days=day_offset)
        week_dates.append({
            'date': day_date.strftime('%Y-%m-%d'),
            'display': day_date.strftime('%a, %b %d')
        })
    
    # Get staff members for filter dropdown
    staff_members = User.query.filter(User.role.in_(['practitioner', 'admin'])).all()
    
    # Get today's appointments for the sidebar
    today_start = datetime.combine(datetime.now().date(), datetime.min.time())
    today_end = datetime.combine(datetime.now().date(), datetime.max.time())
    todays_appointments = Appointment.query.filter(
        Appointment.start_time >= today_start,
        Appointment.start_time <= today_end
    ).order_by(Appointment.start_time).all()
    
    return render_template(
        'appointments.html',
        appointments=appointments,
        rooms=rooms,
        clients=clients,
        services=services,
        staff_members=staff_members,
        start_date=start_date.isoformat(),
        end_date=end_date.isoformat(),
        start_date_obj=start_date,
        end_date_obj=end_date,
        week_dates=week_dates,
        selected_date=selected_date_str,
        todays_appointments=todays_appointments
    )

@app.route('/appointments/<int:appointment_id>')
@login_required
def appointment_details(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    services = Service.query.filter_by(is_active=True).all()
    
    return jsonify({
        'id': appointment.id,
        'client': {
            'id': appointment.client.id,
            'name': f"{appointment.client.first_name} {appointment.client.last_name}",
            'email': appointment.client.email,
            'phone': appointment.client.phone
        },
        'room': appointment.room.name if appointment.room else None,
        'start_time': appointment.start_time.isoformat(),
        'end_time': appointment.end_time.isoformat(),
        'status': appointment.status,
        'notes': appointment.notes,
        'services': [{
            'id': s.service.id,
            'name': s.service.name,
            'price': s.price,
            'is_addon': s.is_addon
        } for s in appointment.appointment_services]
    })

@app.route('/appointments/create', methods=['POST'])
@login_required
def create_appointment():
    try:
        data = request.json
        if not data:
            return jsonify({'error': 'No data provided in request body'}), 400
            
        client_id = data.get('client_id')
        if not client_id:
            return jsonify({'error': 'Client ID is required'}), 400
            
        room_id = data.get('room_id')
        if not room_id:
            return jsonify({'error': 'Room ID is required'}), 400
        
        # Safely parse dates with error handling
        start_time = None
        end_time = None
        if data.get('start_time'):
            try:
                start_time = parser.parse(data.get('start_time'))
            except Exception as e:
                return jsonify({'error': f'Invalid start time format: {str(e)}'}), 400
                
        if data.get('end_time'):
            try:
                end_time = parser.parse(data.get('end_time')) 
            except Exception as e:
                return jsonify({'error': f'Invalid end time format: {str(e)}'}), 400
                
        # Validate that we have both required times
        if not start_time or not end_time:
            return jsonify({'error': 'Start time and end time are required'}), 400
            
        service_ids = data.get('service_ids', [])
        notes = data.get('notes', '')
        add_blocks = data.get('add_blocks', True)  # Default to True if not specified
        
        # Check if this is a group booking
        is_group_booking = data.get('is_group_booking', False)
        seats_booked = int(data.get('seats_booked', 1))
        
        # If it's a group booking, check if the room has enough capacity
        if is_group_booking:
            room = Room.query.get(room_id)
            if not room:
                return jsonify({'error': 'Room not found'}), 404
                
            if seats_booked > room.capacity:
                return jsonify({'error': f'Room only has capacity for {room.capacity} people'}), 400
                
            # Check current room availability and remaining capacity
            existing_bookings = Appointment.query.filter(
                Appointment.room_id == room_id,
                Appointment.status.in_(['scheduled', 'checked-in']),
                Appointment.start_time < end_time,
                Appointment.end_time > start_time
            ).all()
            
            # Calculate total seats already booked in this time slot
            total_seats_booked = sum(booking.seats_booked for booking in existing_bookings)
            seats_available = room.capacity - total_seats_booked
            
            if seats_booked > seats_available:
                return jsonify({'error': f'Only {seats_available} seats available in this room for the selected time slot'}), 400
        
        # Create the appointment
        appointment = Appointment(
            client_id=client_id,
            room_id=room_id,
            staff_id=current_user.id,
            start_time=start_time,
            end_time=end_time,
            notes=notes,
            is_group_booking=is_group_booking,
            seats_booked=seats_booked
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
                
        # For group bookings, create the initial GroupRoomBooking entry for the primary client
        if is_group_booking and seats_booked > 1:
            # Create first seat booking for the primary client
            group_booking = GroupRoomBooking(
                parent_appointment_id=appointment.id,
                client_id=client_id,
                seat_number=1,  # Primary client gets first seat
                status='confirmed',
                notes='Primary booking client'
            )
            db.session.add(group_booking)
            
            # Log the group booking creation
            app.logger.info(f"Created group room booking with {seats_booked} total seats for appointment {appointment.id}")
        
        # If add_blocks is enabled, add setup and cleanup blocks automatically
        if add_blocks:
            from utils_appointment import add_appointment_blocks
            # Add 10-minute setup and cleanup blocks
            setup_block, cleanup_block = add_appointment_blocks(appointment)
        
        db.session.commit()
        
        # Create notification for new appointment
        client = Client.query.get(client_id)
        if client:
            client_name = f"{client.first_name} {client.last_name}" if client.first_name and client.last_name else "Client"
            notification_message = f"New appointment created for {client_name} on {start_time.strftime('%Y-%m-%d %H:%M')}"
            send_notification("appointment", "New Appointment", notification_message, appointment.id)
        
        return jsonify({'success': True, 'appointment_id': appointment.id})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/appointments/<int:appointment_id>/update', methods=['POST'])
@login_required
def update_appointment(appointment_id):
    try:
        appointment = Appointment.query.get_or_404(appointment_id)
        data = request.json
        
        if not data:
            return jsonify({'success': False, 'error': 'No data provided'}), 400
        
        # Validate and update room
        if 'room_id' in data and data['room_id']:
            # Verify room exists
            room = Room.query.get(data['room_id'])
            if not room:
                return jsonify({'success': False, 'error': f'Room with ID {data["room_id"]} not found'}), 404
            appointment.room_id = data['room_id']
            
        # Validate and update start time
        if 'start_time' in data and data['start_time']:
            try:
                new_start_time = parser.parse(data['start_time'])
                appointment.start_time = new_start_time
            except Exception as e:
                return jsonify({'success': False, 'error': f'Invalid start time format: {str(e)}'}), 400
            
        # Validate and update end time
        if 'end_time' in data and data['end_time']:
            try:
                new_end_time = parser.parse(data['end_time'])
                # Verify end time is after start time
                if 'start_time' in data and new_end_time <= appointment.start_time:
                    return jsonify({'success': False, 'error': 'End time must be after start time'}), 400
                appointment.end_time = new_end_time
            except Exception as e:
                return jsonify({'success': False, 'error': f'Invalid end time format: {str(e)}'}), 400
            
        # Validate and update status
        if 'status' in data:
            valid_statuses = ['scheduled', 'confirmed', 'checked_in', 'completed', 'cancelled', 'no_show']
            if data['status'] not in valid_statuses:
                return jsonify({
                    'success': False, 
                    'error': f'Invalid status value. Must be one of: {", ".join(valid_statuses)}'
                }), 400
            appointment.status = data['status']
            
        # Update notes
        if 'notes' in data:
            appointment.notes = data['notes'] if data['notes'] else ""
                
        # If appointment status is changed to completed, calculate duration 
        # and record completion time if not already set
        if 'status' in data and data['status'] == 'completed' and not appointment.completed_at:
            appointment.completed_at = datetime.now()
            
        db.session.commit()
        
        # Create notification for updated appointment
        if 'status' in data and data['status'] != appointment.status:
            client = Client.query.get(appointment.client_id)
            client_name = "Client"
            if client and hasattr(client, 'first_name') and hasattr(client, 'last_name'):
                if client.first_name and client.last_name:
                    client_name = f"{client.first_name} {client.last_name}"
                    
            notification_message = f"Appointment for {client_name} has been updated to {data['status']}"
            send_notification("appointment", "Appointment Updated", notification_message, appointment.id)
        
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/appointments/<int:appointment_id>/check-in', methods=['POST'])
@login_required
def check_in_appointment(appointment_id):
    try:
        appointment = Appointment.query.get_or_404(appointment_id)
        appointment.status = 'checked-in'
        db.session.commit()
        
        # Create notification for check-in
        client = Client.query.get(appointment.client_id)
        client_name = "Client"
        if client and hasattr(client, 'first_name') and hasattr(client, 'last_name'):
            if client.first_name and client.last_name:
                client_name = f"{client.first_name} {client.last_name}"
        
        notification_message = f"{client_name} has checked in for their appointment"
        send_notification("appointment", "Client Check-in", notification_message, appointment.id)
        
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/appointments/<int:appointment_id>/add-service', methods=['POST'])
@login_required
def add_appointment_service(appointment_id):
    try:
        appointment = Appointment.query.get_or_404(appointment_id)
        data = request.json
        
        service_id = data.get('service_id')
        service = Service.query.get_or_404(service_id)
        
        # Add the service as an add-on
        app_service = AppointmentService(
            appointment_id=appointment.id,
            service_id=service.id,
            price=service.price,
            is_addon=True
        )
        
        db.session.add(app_service)
        db.session.commit()
        
        # Update appointment end time if needed
        current_end = appointment.end_time
        new_end = current_end + timedelta(minutes=service.duration)
        
        # Check if this conflicts with other appointments in the same room
        next_appointment = Appointment.query.filter(
            Appointment.room_id == appointment.room_id,
            Appointment.start_time > current_end,
            Appointment.start_time < new_end,
            Appointment.id != appointment.id
        ).first()
        
        if not next_appointment:
            appointment.end_time = new_end
            db.session.commit()
        
        return jsonify({
            'success': True, 
            'service': {
                'id': service.id,
                'name': service.name,
                'price': service.price
            }
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

# Client routes
@app.route('/new-client')
@login_required
def new_client():
    """
    Render the page for creating a new client
    """
    return render_template(
        'new_client.html'
    )

@app.route('/clients')
@login_required
def clients():
    clients_list = Client.query.order_by(Client.last_name, Client.first_name).all()
    pets_list = Pet.query.all()
    businesses_list = Business.query.order_by(Business.name).all()
    
    # Determine client type based on request args (for filtering)
    profile_type = request.args.get('type', 'all')
    
    return render_template('clients.html', 
                          clients=clients_list, 
                          pets=pets_list, 
                          businesses=businesses_list,
                          profile_type=profile_type)
    
@app.route('/create-profile', methods=['POST'])
@login_required
def create_profile():
    """
    Create a new profile (client, pet, or business)
    """
    try:
        profile_type = request.form.get('profile_type')
        
        # Process based on profile type
        if profile_type == 'client':
            # Create new client
            client = Client(
                first_name=request.form.get('client_first_name'),
                last_name=request.form.get('client_last_name'),
                email=request.form.get('client_email'),
                phone=request.form.get('client_phone'),
                address=request.form.get('client_address'),
                city=request.form.get('client_city'),
                state=request.form.get('client_state'),
                zip_code=request.form.get('client_zip_code'),
                notes=request.form.get('client_notes')
            )
            
            db.session.add(client)
            db.session.commit()
            
            # Check if we need to link this client to an existing pet
            if 'link_pet' in request.form and request.form.get('link_pet') == 'yes':
                existing_pet_id = request.form.get('existing_pet_id')
                if existing_pet_id:
                    pet = Pet.query.get(existing_pet_id)
                    if pet:
                        # If pet already has a client and it's not this one
                        if pet.client_id and pet.client_id != client.id:
                            # Create a many-to-many relationship (not directly supported in current model)
                            # For now, we'll switch the pet to this new client
                            # In the future, this could be implemented with a junction table
                            flash(f'Pet {pet.name} was reassigned from previous owner to {client.first_name} {client.last_name}', 'warning')
                        
                        pet.client_id = client.id
                        db.session.commit()
                        flash(f'Successfully linked pet {pet.name} to client', 'success')
            
            flash('Client created successfully!', 'success')
            return redirect(url_for('client_profile', client_id=client.id))
            
        elif profile_type == 'pet':
            # Process pet creation
            pet = Pet(
                name=request.form.get('pet_name'),
                species=request.form.get('pet_species'),
                breed=request.form.get('pet_breed'),
                color=request.form.get('pet_color'),
                microchip_id=request.form.get('pet_microchip'),
                special_needs=request.form.get('pet_special_needs'),
                vaccination_status=request.form.get('pet_vaccination_status', 'unknown')
            )
            
            # Process optional numeric fields
            try:
                if request.form.get('pet_age'):
                    pet.age = int(request.form.get('pet_age'))
                if request.form.get('pet_weight'):
                    pet.weight = float(request.form.get('pet_weight'))
            except (ValueError, TypeError):
                # Handle conversion errors silently
                pass
                
            # Handle boolean fields
            pet.is_spayed_neutered = 'pet_spayed_neutered' in request.form
            
            # Handle owner assignment
            owner_type = request.form.get('owner_type')
            
            if owner_type == 'client':
                # Multiple client owners can be selected
                client_owner_ids = request.form.getlist('client_owner_ids')
                if client_owner_ids and client_owner_ids[0]:  # Check if the list is not empty and first element is not empty
                    # For now, just assign to the first client since our model doesn't directly support many-to-many
                    pet.client_id = int(client_owner_ids[0])
                    
                    # If there are additional owners, note it in the pet's notes
                    if len(client_owner_ids) > 1:
                        additional_owners = []
                        for owner_id in client_owner_ids[1:]:
                            owner = Client.query.get(int(owner_id))
                            if owner:
                                additional_owners.append(f"{owner.first_name} {owner.last_name}")
                        
                        additional_owners_note = "Additional owners: " + ", ".join(additional_owners)
                        if pet.notes:
                            pet.notes += "\n\n" + additional_owners_note
                        else:
                            pet.notes = additional_owners_note
            
            elif owner_type == 'business':
                business_id = request.form.get('business_owner_id')
                if business_id:
                    pet.business_id = int(business_id)
            
            # Save the pet
            db.session.add(pet)
            db.session.commit()
            
            flash('Pet profile created successfully!', 'success')
            if pet.client_id:
                return redirect(url_for('client_profile', client_id=pet.client_id))
            else:
                # Redirect to pets list if no client is associated
                return redirect(url_for('pets.pet_details', pet_id=pet.id))
            
        elif profile_type == 'business':
            # Create new business
            business = Business(
                name=request.form.get('business_name'),
                contact_person=request.form.get('business_contact_person'),
                email=request.form.get('business_email'),
                phone=request.form.get('business_phone'),
                business_type=request.form.get('business_type'),
                address=request.form.get('business_address'),
                city=request.form.get('business_city'),
                state=request.form.get('business_state'),
                zip_code=request.form.get('business_zip_code'),
                notes=request.form.get('business_notes')
            )
            
            db.session.add(business)
            db.session.commit()
            
            flash('Business profile created successfully!', 'success')
            return redirect(url_for('clients'))  # Redirect to the clients page for now
        
        else:
            flash('Invalid profile type specified', 'error')
            return redirect(url_for('clients'))
            
    except Exception as e:
        db.session.rollback()
        flash(f'Error creating profile: {str(e)}', 'error')
        return redirect(url_for('clients'))

@app.route('/clients/<int:client_id>')
@login_required
def client_profile(client_id):
    client = Client.query.get_or_404(client_id)
    pets = Pet.query.filter_by(client_id=client_id).all()
    
    # Get client's appointments
    appointments = Appointment.query.filter_by(client_id=client_id).order_by(Appointment.start_time.desc()).all()
    
    # Get client's transactions
    transactions = Transaction.query.filter_by(client_id=client_id).order_by(Transaction.transaction_date.desc()).all()
    
    # Get client's intake forms
    intake_forms = IntakeForm.query.filter_by(client_id=client_id).all()
    
    return render_template(
        'client_profile.html',
        client=client,
        pets=pets,
        appointments=appointments,
        transactions=transactions,
        intake_forms=intake_forms
    )

@app.route('/clients/create', methods=['POST'])
@login_required
def create_client():
    try:
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        address = request.form.get('address')
        city = request.form.get('city')
        state = request.form.get('state')
        zip_code = request.form.get('zip_code')
        notes = request.form.get('notes')
        
        # Check if client with email already exists
        existing_client = Client.query.filter_by(email=email).first()
        if existing_client:
            flash('A client with this email already exists', 'error')
            return redirect(url_for('clients'))
        
        client = Client(
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            address=address,
            city=city,
            state=state,
            zip_code=zip_code,
            notes=notes
        )
        
        db.session.add(client)
        db.session.commit()
        
        flash('Client added successfully', 'success')
        return redirect(url_for('client_profile', client_id=client.id))
    except Exception as e:
        db.session.rollback()
        flash(f'Error creating client: {str(e)}', 'error')
        return redirect(url_for('clients'))

@app.route('/clients/<int:client_id>/update', methods=['POST'])
@login_required
def update_client(client_id):
    try:
        client = Client.query.get_or_404(client_id)
        
        client.first_name = request.form.get('first_name')
        client.last_name = request.form.get('last_name')
        client.email = request.form.get('email')
        client.phone = request.form.get('phone')
        client.address = request.form.get('address')
        client.city = request.form.get('city')
        client.state = request.form.get('state')
        client.zip_code = request.form.get('zip_code')
        client.notes = request.form.get('notes')
        
        db.session.commit()
        
        flash('Client updated successfully', 'success')
        return redirect(url_for('client_profile', client_id=client.id))
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating client: {str(e)}', 'error')
        return redirect(url_for('client_profile', client_id=client_id))

@app.route('/clients/<int:client_id>/add-pet', methods=['POST'])
@login_required
def add_client_pet(client_id):
    try:
        client = Client.query.get_or_404(client_id)
        
        name = request.form.get('name')
        species = request.form.get('species')
        breed = request.form.get('breed')
        age = request.form.get('age')
        notes = request.form.get('notes')
        
        pet = Pet(
            client_id=client.id,
            name=name,
            species=species,
            breed=breed,
            age=age,
            notes=notes
        )
        
        db.session.add(pet)
        db.session.commit()
        
        flash('Pet added successfully', 'success')
        return redirect(url_for('client_profile', client_id=client.id))
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding pet: {str(e)}', 'error')
        return redirect(url_for('client_profile', client_id=client_id))

@app.route('/clients/<int:client_id>/intake-form', methods=['POST'])
@login_required
def add_intake_form(client_id):
    try:
        client = Client.query.get_or_404(client_id)
        
        form_type = request.form.get('form_type')
        form_data = request.form.to_dict()
        
        # Remove form_type from form_data
        form_data.pop('form_type', None)
        
        intake_form = IntakeForm(
            client_id=client.id,
            form_type=form_type,
            form_data=form_data
        )
        
        db.session.add(intake_form)
        db.session.commit()
        
        flash('Intake form saved successfully', 'success')
        return redirect(url_for('client_profile', client_id=client.id))
    except Exception as e:
        db.session.rollback()
        flash(f'Error saving intake form: {str(e)}', 'error')
        return redirect(url_for('client_profile', client_id=client_id))

# Service routes
@app.route('/services')
@login_required
def services():
    categories = ServiceCategory.query.all()
    services_list = Service.query.order_by(Service.name).all()
    packages_list = Package.query.order_by(Package.name).all()
    
    return render_template(
        'services.html',
        categories=categories,
        services=services_list,
        packages=packages_list
    )

@app.route('/services/create', methods=['POST'])
@login_required
def create_service():
    try:
        # Validate name (required)
        name = request.form.get('name')
        if not name or not name.strip():
            flash('Service name is required', 'error')
            return redirect(url_for('services'))
            
        # Check if a service with the same name already exists
        existing_service = Service.query.filter(Service.name == name.strip()).first()
        if existing_service:
            flash(f'A service with the name "{name}" already exists', 'error')
            return redirect(url_for('services'))
            
        description = request.form.get('description', '')
        price_str = request.form.get('price', '')
        
        # Validate price
        if not price_str:
            flash('Price is required', 'error')
            return redirect(url_for('services'))
            
        # Check for NaN or invalid price
        try:
            if price_str.lower() == 'nan':
                flash('Invalid price value', 'error')
                return redirect(url_for('services'))
            price = float(price_str)
            if price < 0:
                flash('Price cannot be negative', 'error')
                return redirect(url_for('services'))
        except ValueError:
            flash('Invalid price format. Please enter a valid number.', 'error')
            return redirect(url_for('services'))
        
        # Validate duration
        duration_str = request.form.get('duration')
        if not duration_str:
            flash('Duration is required', 'error')
            return redirect(url_for('services'))
            
        try:
            duration = int(duration_str)
            if duration <= 0:
                flash('Duration must be positive', 'error')
                return redirect(url_for('services'))
                
            # Add reasonable upper limit check
            if duration > 480:  # 8 hours in minutes
                flash('Duration seems unusually long. Maximum is 480 minutes (8 hours).', 'warning')
                return redirect(url_for('services'))
        except ValueError:
            flash('Invalid duration format. Please enter a valid number.', 'error')
            return redirect(url_for('services'))
            
        # Validate category
        category_id = request.form.get('category_id')
        if not category_id:
            flash('Service category is required', 'error')
            return redirect(url_for('services'))
            
        # Verify category exists
        try:
            category_id_int = int(category_id)
            category = ServiceCategory.query.get(category_id_int)
            if not category:
                flash('Selected category does not exist', 'error')
                return redirect(url_for('services'))
        except ValueError:
            flash('Invalid category selection', 'error')
            return redirect(url_for('services'))
        
        service = Service(
            name=name.strip(),
            description=description,
            price=price,
            duration=duration,
            category_id=category_id_int,
            is_active=True  # Default to active
        )
        
        db.session.add(service)
        db.session.commit()
        
        flash(f'Service "{name}" created successfully', 'success')
        return redirect(url_for('services'))
    except Exception as e:
        db.session.rollback()
        flash(f'Error creating service: {str(e)}', 'error')
        return redirect(url_for('services'))

@app.route('/services/<int:service_id>/update', methods=['POST'])
@login_required
def update_service(service_id):
    try:
        service = Service.query.get_or_404(service_id)
        
        # Validate name (required)
        name = request.form.get('name')
        if not name or not name.strip():
            flash('Service name is required', 'error')
            return redirect(url_for('services'))
            
        # Check if another service with the same name exists (excluding current service)
        existing_service = Service.query.filter(
            Service.name == name.strip(), 
            Service.id != service_id
        ).first()
        if existing_service:
            flash(f'Another service with the name "{name}" already exists', 'error')
            return redirect(url_for('services'))
        
        # Validate price
        price_str = request.form.get('price', '')
        if not price_str:
            flash('Price is required', 'error')
            return redirect(url_for('services'))
            
        # Check for NaN or invalid price
        try:
            if price_str.lower() == 'nan':
                flash('Invalid price value', 'error')
                return redirect(url_for('services'))
            price = float(price_str)
            if price < 0:
                flash('Price cannot be negative', 'error')
                return redirect(url_for('services'))
        except ValueError:
            flash('Invalid price format. Please enter a valid number.', 'error')
            return redirect(url_for('services'))
        
        # Validate duration
        duration_str = request.form.get('duration')
        if not duration_str:
            flash('Duration is required', 'error')
            return redirect(url_for('services'))
            
        try:
            duration = int(duration_str)
            if duration <= 0:
                flash('Duration must be positive', 'error')
                return redirect(url_for('services'))
                
            # Add reasonable upper limit check
            if duration > 480:  # 8 hours in minutes
                flash('Duration seems unusually long. Maximum is 480 minutes (8 hours).', 'warning')
                return redirect(url_for('services'))
        except ValueError:
            flash('Invalid duration format. Please enter a valid number.', 'error')
            return redirect(url_for('services'))
            
        # Validate category
        category_id = request.form.get('category_id')
        if not category_id:
            flash('Service category is required', 'error')
            return redirect(url_for('services'))
            
        # Verify category exists
        try:
            category_id_int = int(category_id)
            category = ServiceCategory.query.get(category_id_int)
            if not category:
                flash('Selected category does not exist', 'error')
                return redirect(url_for('services'))
        except ValueError:
            flash('Invalid category selection', 'error')
            return redirect(url_for('services'))
        
        # Update service properties
        service.name = name.strip()
        service.description = request.form.get('description', '')
        service.price = price
        service.duration = duration
        service.category_id = category_id_int
        service.is_active = 'is_active' in request.form
        
        db.session.commit()
        
        flash(f'Service "{name}" updated successfully', 'success')
        return redirect(url_for('services'))
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating service: {str(e)}', 'error')
        return redirect(url_for('services'))

@app.route('/categories/create', methods=['POST'])
@login_required
def create_category():
    try:
        # Validate category name (required)
        name = request.form.get('name')
        if not name or not name.strip():
            flash('Category name is required', 'error')
            return redirect(url_for('services'))
            
        # Check if a category with the same name exists
        existing_category = ServiceCategory.query.filter(ServiceCategory.name == name.strip()).first()
        if existing_category:
            flash(f'A category with the name "{name}" already exists', 'error')
            return redirect(url_for('services'))
        
        description = request.form.get('description', '')
        
        # Create the category
        category = ServiceCategory(
            name=name.strip(),
            description=description
        )
        
        db.session.add(category)
        db.session.commit()
        
        flash(f'Category "{name}" created successfully', 'success')
        return redirect(url_for('services'))
    except Exception as e:
        db.session.rollback()
        flash(f'Error creating category: {str(e)}', 'error')
        return redirect(url_for('services'))

@app.route('/packages/create', methods=['POST'])
@login_required
def create_package():
    try:
        # Validate package name (required)
        name = request.form.get('name')
        if not name or not name.strip():
            flash('Package name is required', 'error')
            return redirect(url_for('services'))
        
        # Check if a package with the same name exists
        existing_package = Package.query.filter(Package.name == name.strip()).first()
        if existing_package:
            flash(f'A package with the name "{name}" already exists', 'error')
            return redirect(url_for('services'))
            
        description = request.form.get('description', '')
        price_str = request.form.get('price', '')
        
        # Validate price
        if not price_str:
            flash('Package price is required', 'error')
            return redirect(url_for('services'))
            
        # Check for NaN before conversion
        if price_str.lower() == 'nan':
            flash('Invalid price value', 'error')
            return redirect(url_for('services'))
        
        try:
            price = float(price_str)
            if price < 0:
                flash('Package price cannot be negative', 'error')
                return redirect(url_for('services'))
        except ValueError:
            flash('Package price must be a valid number', 'error')
            return redirect(url_for('services'))
        
        # Validate service selection
        service_ids = request.form.getlist('service_ids')
        if not service_ids:
            flash('At least one service must be selected for the package', 'error')
            return redirect(url_for('services'))
            
        # Validate all selected services exist
        for service_id in service_ids:
            try:
                service_id_int = int(service_id)
                service = Service.query.get(service_id_int)
                if not service:
                    flash(f'Service with ID {service_id} does not exist', 'error')
                    return redirect(url_for('services'))
            except ValueError:
                flash(f'Invalid service ID: {service_id}', 'error')
                return redirect(url_for('services'))
        
        # Create the package
        package = Package(
            name=name.strip(),
            description=description,
            price=price,
            is_active=True  # Default to active
        )
        
        db.session.add(package)
        db.session.flush()  # Get the package ID without committing
        
        # Add the services with quantities
        quantities = request.form.getlist('quantities')
        for i, service_id in enumerate(service_ids):
            try:
                quantity = int(quantities[i]) if i < len(quantities) else 1
                if quantity < 1:
                    quantity = 1  # Ensure at least 1 quantity
            except (ValueError, IndexError):
                quantity = 1  # Default to 1 if missing or invalid
                
            pkg_service = PackageService(
                package_id=package.id,
                service_id=int(service_id),
                quantity=quantity
            )
            db.session.add(pkg_service)
        
        db.session.commit()
        
        flash(f'Package "{name}" created successfully', 'success')
        return redirect(url_for('services'))
    except Exception as e:
        db.session.rollback()
        flash(f'Error creating package: {str(e)}', 'error')
        return redirect(url_for('services'))

# POS routes
@app.route('/pos')
@login_required
def pos():
    clients_list = Client.query.order_by(Client.last_name, Client.first_name).all()
    services_list = Service.query.filter_by(is_active=True).order_by(Service.name).all()
    packages_list = Package.query.filter_by(is_active=True).order_by(Package.name).all()
    categories = ServiceCategory.query.all()
    
    # Get today's appointments
    today = datetime.now().date()
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())
    
    today_appointments = Appointment.query.filter(
        Appointment.start_time >= today_start,
        Appointment.start_time <= today_end,
        Appointment.status.in_(['scheduled', 'checked-in'])
    ).order_by(Appointment.start_time).all()
    
    return render_template(
        'pos.html',
        clients=clients_list,
        services=services_list,
        packages=packages_list,
        categories=categories,
        appointments=today_appointments
    )

@app.route('/pos/checkout', methods=['POST'])
@login_required
def pos_checkout():
    try:
        data = request.json
        
        client_id = data.get('client_id')
        appointment_id = data.get('appointment_id')
        items = data.get('items', [])
        
        # Safe conversion of numeric values with NaN check
        for field in ['subtotal', 'tax', 'tip', 'discount', 'total']:
            value = data.get(field, '0')
            if isinstance(value, str) and value.lower() == 'nan':
                flash('Invalid numeric value', 'error')
                return jsonify({'error': f'Invalid {field} value'}), 400
        
        subtotal = float(data.get('subtotal'))
        tax = float(data.get('tax'))
        tip = float(data.get('tip'))
        discount = float(data.get('discount'))
        total = float(data.get('total'))
        payment_method = data.get('payment_method')
        gift_card_code = data.get('gift_card_code')
        notes = data.get('notes', '')
        
        # Filter out setup and cleanup items from the cart
        # Identify setup and cleanup service IDs
        setup_service = Service.query.filter_by(name="Room Setup").first()
        cleanup_service = Service.query.filter_by(name="Room Cleanup").first()
        service_ids_to_exclude = []
        
        if setup_service:
            service_ids_to_exclude.append(setup_service.id)
        if cleanup_service:
            service_ids_to_exclude.append(cleanup_service.id)
        
        # Filter items
        filtered_items = [item for item in items if int(item.get('service_id', 0)) not in service_ids_to_exclude]
        
        # Create the transaction
        transaction = Transaction(
            client_id=client_id,
            staff_id=current_user.id,
            appointment_id=appointment_id,
            subtotal=subtotal,
            tax=tax,
            tip=tip,
            discount=discount,
            total=total,
            payment_method=payment_method,
            notes=notes
        )
        
        db.session.add(transaction)
        db.session.flush()  # Get the transaction ID without committing
        
        # Add transaction items
        for item in items:
            transaction_item = TransactionItem(
                transaction_id=transaction.id,
                item_type=item.get('type'),
                item_id=item.get('id'),
                name=item.get('name'),
                quantity=item.get('quantity', 1),
                price=item.get('price'),
                discount=item.get('discount', 0),
                total=item.get('total')
            )
            db.session.add(transaction_item)
        
        # Handle gift card payment if applicable
        if payment_method == 'gift_card' and gift_card_code:
            gift_card = GiftCard.query.filter_by(code=gift_card_code, is_active=True).first()
            
            if gift_card and gift_card.current_balance >= total:
                # Record gift card transaction
                gc_transaction = GiftCardTransaction(
                    gift_card_id=gift_card.id,
                    transaction_id=transaction.id,
                    amount=total,
                    balance_before=gift_card.current_balance,
                    balance_after=gift_card.current_balance - total,
                    transaction_type='redeem'
                )
                
                # Update gift card balance
                gift_card.current_balance -= total
                
                db.session.add(gc_transaction)
            else:
                db.session.rollback()
                return jsonify({'success': False, 'error': 'Invalid gift card or insufficient balance'}), 400
        
        # Update appointment status if applicable
        if appointment_id:
            appointment = Appointment.query.get(appointment_id)
            if appointment:
                appointment.status = 'completed'
        
        # Update client loyalty points
        client = Client.query.get(client_id)
        if client:
            # Add 1 point for every $10 spent
            points_earned = int(total / 10)
            client.loyalty_points += points_earned
        
        db.session.commit()
        
        return jsonify({
            'success': True, 
            'transaction_id': transaction.id,
            'points_earned': points_earned if client else 0
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

# PDF Generation routes
@app.route('/invoice/pdf/<int:transaction_id>')
@login_required
def generate_invoice_pdf_route(transaction_id):
    """Generate and download PDF invoice for a transaction"""
    try:
        pdf_data = generate_invoice_pdf(transaction_id)
        if not pdf_data:
            flash('Invoice not found or could not be generated.', 'error')
            return redirect(url_for('dashboard'))
        
        # Create a response with the PDF
        return send_file(
            io.BytesIO(pdf_data),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'invoice_{transaction_id}.pdf'
        )
    except Exception as e:
        app.logger.error(f"Error generating invoice PDF: {str(e)}")
        flash(f'Error generating invoice: {str(e)}', 'error')
        return redirect(url_for('dashboard'))

@app.route('/appointment/receipt/<int:appointment_id>')
@login_required
def generate_appointment_receipt_route(appointment_id):
    """Generate and download PDF receipt for an appointment"""
    try:
        pdf_data = generate_appointment_receipt(appointment_id)
        if not pdf_data:
            flash('Appointment receipt not found or could not be generated.', 'error')
            return redirect(url_for('appointments'))
        
        # Create a response with the PDF
        return send_file(
            io.BytesIO(pdf_data),
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'appointment_receipt_{appointment_id}.pdf'
        )
    except Exception as e:
        app.logger.error(f"Error generating appointment receipt: {str(e)}")
        flash(f'Error generating receipt: {str(e)}', 'error')
        return redirect(url_for('appointments'))

# Appointment reminder routes
@app.route('/appointments/send-reminders', methods=['POST'])
@login_required
def send_appointment_reminders():
    """Manually trigger appointment reminders"""
    try:
        from appointment_reminders import run_reminder_job
        result = run_reminder_job()
        
        return jsonify({
            'success': True, 
            'message': f"Reminders processed. Sent: {result['sent']}, Failed: {result['failed']}",
            'details': result
        })
    except Exception as e:
        app.logger.error(f"Error sending reminders: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

# Email PDF routes
@app.route('/invoice/email/<int:transaction_id>', methods=['POST'])
@login_required
def email_invoice_pdf(transaction_id):
    """Email PDF invoice to client"""
    try:
        transaction = Transaction.query.get(transaction_id)
        if not transaction:
            return jsonify({'success': False, 'error': 'Transaction not found'}), 404
            
        client = Client.query.get(transaction.client_id)
        if not client or not client.email:
            return jsonify({'success': False, 'error': 'Client email not available'}), 400
            
        # Generate PDF
        pdf_data = generate_invoice_pdf(transaction_id)
        if not pdf_data:
            return jsonify({'success': False, 'error': 'Could not generate invoice PDF'}), 500
            
        # Send email with PDF attachment
        from email_integration import send_email_with_attachment
        
        subject = f"Your Invoice from Aloha Light Center - #{transaction_id}"
        message = f"""
        Dear {client.first_name},
        
        Thank you for choosing Aloha Light Center. Attached is your invoice #{transaction_id}.
        
        Total: ${transaction.total:.2f}
        Payment Method: {transaction.payment_method.upper()}
        Date: {transaction.transaction_date.strftime('%B %d, %Y')}
        
        If you have any questions about this invoice, please contact us.
        
        Best regards,
        Aloha Light Center
        """
        
        success = send_email_with_attachment(
            to_email=client.email,
            subject=subject,
            message=message,
            attachment_data=pdf_data,
            attachment_name=f'invoice_{transaction_id}.pdf',
            attachment_type='application/pdf'
        )
        
        if success:
            return jsonify({'success': True, 'message': f'Invoice emailed to {client.email}'})
        else:
            return jsonify({'success': False, 'error': 'Failed to send email'}), 500
            
    except Exception as e:
        app.logger.error(f"Error emailing invoice: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

# Gift Card routes
@app.route('/giftcards')
@login_required
def giftcards():
    gift_cards = GiftCard.query.order_by(GiftCard.purchase_date.desc()).all()
    clients_list = Client.query.order_by(Client.last_name, Client.first_name).all()
    
    return render_template('giftcards.html', gift_cards=gift_cards, clients=clients_list)

@app.route('/giftcards/create', methods=['POST'])
@login_required
def create_giftcard():
    try:
        # Validate initial value
        value_str = request.form.get('initial_value', '')
        if not value_str:
            flash('Gift card amount is required', 'error')
            return redirect(url_for('giftcards'))
            
        # Check for NaN before conversion
        if value_str.lower() == 'nan':
            flash('Invalid amount value', 'error')
            return redirect(url_for('giftcards'))
            
        # Additional validation for the amount
        try:
            initial_value = float(value_str)
            
            # Ensure amount is a valid number
            if math.isnan(initial_value):
                flash('Invalid amount value', 'error')
                return redirect(url_for('giftcards'))
                
            # Ensure amount is positive
            if initial_value <= 0:
                flash('Gift card amount must be greater than zero', 'error') 
                return redirect(url_for('giftcards'))
                
            # Set a reasonable upper limit
            if initial_value > 5000:
                flash('Gift card amount exceeds maximum allowed value ($5,000)', 'error')
                return redirect(url_for('giftcards'))
        except ValueError:
            flash('Invalid amount format', 'error')
            return redirect(url_for('giftcards'))
            
        # Get other form data
        is_digital = 'is_digital' in request.form
        recipient_name = request.form.get('recipient_name', '')
        recipient_email = request.form.get('recipient_email', '')
        purchased_by = request.form.get('purchased_by', '')
        
        # Validate recipient if it's a digital gift card
        if is_digital:
            if not recipient_email:
                flash('Recipient email is required for digital gift cards', 'error')
                return redirect(url_for('giftcards'))
                
            # Basic email validation
            if not '@' in recipient_email or not '.' in recipient_email:
                flash('Please enter a valid email address for the recipient', 'error')
                return redirect(url_for('giftcards'))
        
        # Generate a unique code
        code = generate_gift_card_code()
        
        # Verify code is unique
        existing_card = GiftCard.query.filter_by(code=code).first()
        if existing_card:
            # Very unlikely, but try again with a new code if it happens
            code = generate_gift_card_code()
            
        # Calculate expiry date (1 year from now)
        expiry_date = datetime.now() + timedelta(days=365)
        
        # Create the gift card
        gift_card = GiftCard(
            code=code,
            initial_value=initial_value,
            current_balance=initial_value,
            is_digital=is_digital,
            recipient_name=recipient_name.strip() if recipient_name else None,
            recipient_email=recipient_email.strip() if recipient_email else None,
            purchased_by=purchased_by.strip() if purchased_by else None,
            expiry_date=expiry_date
        )
        
        db.session.add(gift_card)
        db.session.commit()
        
        flash(f'Gift card created successfully with code: {code}', 'success')
        return redirect(url_for('giftcards'))
    except Exception as e:
        db.session.rollback()
        flash(f'Error creating gift card: {str(e)}', 'error')
        return redirect(url_for('giftcards'))

@app.route('/giftcards/check', methods=['POST'])
@login_required
def check_giftcard():
    try:
        # Validate code input
        code = request.form.get('code')
        
        if not code or not code.strip():
            return jsonify({
                'success': False, 
                'error': 'Gift card code is required'
            })
            
        # Clean up the code (remove spaces, convert to uppercase)
        code = code.strip().upper()
        
        # Find the gift card
        gift_card = GiftCard.query.filter_by(code=code).first()
        
        if not gift_card:
            return jsonify({
                'success': False, 
                'error': 'Gift card not found. Please verify the code and try again.'
            })
        
        # Check if the gift card is active
        if not gift_card.is_active:
            return jsonify({
                'success': False, 
                'error': 'This gift card is inactive. Please contact customer service for assistance.'
            })
        
        # Check if the gift card has expired
        if gift_card.expiry_date and gift_card.expiry_date < datetime.now():
            days_expired = (datetime.now() - gift_card.expiry_date).days
            return jsonify({
                'success': False, 
                'error': f'This gift card expired {days_expired} days ago on {gift_card.expiry_date.strftime("%B %d, %Y")}.'
            })
            
        # Check if the gift card has a balance
        if gift_card.current_balance <= 0:
            return jsonify({
                'success': False, 
                'error': 'This gift card has a zero balance.'
            })
        
        # Format the currency for display
        formatted_balance = "${:.2f}".format(gift_card.current_balance)
        expiry_formatted = gift_card.expiry_date.strftime("%B %d, %Y") if gift_card.expiry_date else None
        
        # Return the gift card details
        return jsonify({
            'success': True,
            'gift_card': {
                'id': gift_card.id,
                'code': gift_card.code,
                'balance': gift_card.current_balance,
                'balance_formatted': formatted_balance,
                'expiry_date': gift_card.expiry_date.isoformat() if gift_card.expiry_date else None,
                'expiry_date_formatted': expiry_formatted,
                'recipient_name': gift_card.recipient_name
            }
        })
    except Exception as e:
        return jsonify({
            'success': False, 
            'error': f'An error occurred while checking the gift card: {str(e)}'
        }), 500

# Grant routes
@app.route('/grants')
@login_required
def grants():
    grants_list = Grant.query.order_by(Grant.end_date).all()
    
    # Count grants by status
    active_count = sum(1 for g in grants_list if g.status == 'active')
    pending_count = sum(1 for g in grants_list if g.status == 'pending')
    completed_count = sum(1 for g in grants_list if g.status == 'completed')
    upcoming_count = sum(1 for g in grants_list if g.status == 'upcoming')
    
    # Calculate total funding
    total_funding = sum(float(g.amount) for g in grants_list) if grants_list else 0
    
    # Calculate funding by status
    active_funding = sum(float(g.amount) for g in grants_list if g.status == 'active')
    pending_funding = sum(float(g.amount) for g in grants_list if g.status == 'pending')
    completed_funding = sum(float(g.amount) for g in grants_list if g.status == 'completed')
    upcoming_funding = sum(float(g.amount) for g in grants_list if g.status == 'upcoming')
    
    # Current date for calculations
    now = datetime.now()
    
    return render_template(
        'grants_main.html', 
        grants=grants_list,
        active_count=active_count,
        pending_count=pending_count,
        completed_count=completed_count,
        upcoming_count=upcoming_count,
        total_funding=total_funding,
        active_funding=active_funding,
        pending_funding=pending_funding,
        completed_funding=completed_funding,
        upcoming_funding=upcoming_funding,
        now=now
    )

@app.route('/grants/<int:grant_id>')
@login_required
def grant_details(grant_id):
    grant = Grant.query.get_or_404(grant_id)
    goals = GrantGoal.query.filter_by(grant_id=grant_id).all()
    accomplishments = GrantAccomplishment.query.filter_by(grant_id=grant_id).order_by(GrantAccomplishment.date_achieved.desc()).all()
    testimonials = GrantTestimonial.query.filter_by(grant_id=grant_id).order_by(GrantTestimonial.testimonial_date.desc()).all()
    
    # Get all services for dropdown in goal setting
    services = Service.query.filter_by(is_active=True).all()
    
    # Get clients for testimony linking
    clients = Client.query.order_by(Client.last_name).all()
    
    # Calculate funding metrics for charts
    total_budget = float(grant.amount)
    # Use progress percentage instead since progress_amount doesn't exist
    spent_amount = total_budget * 0.45  # Example: 45% of budget spent
    remaining_amount = total_budget - spent_amount
    
    # Current date for calculations
    now = datetime.now()
    
    # For quarterly reporting
    current_year = datetime.now().year
    
    return render_template(
        'grant_details_enhanced.html', 
        grant=grant,
        goals=goals,
        accomplishments=accomplishments,
        testimonials=testimonials,
        services=services,
        clients=clients,
        total_budget=total_budget,
        spent_amount=spent_amount,
        remaining_amount=remaining_amount,
        current_year=current_year,
        now=now
    )

@app.route('/grants/create', methods=['POST'])
@login_required
def create_grant():
    try:
        # Get form data with validation
        name = request.form.get('name', '').strip()
        grantor = request.form.get('grantor', '').strip()
        description = request.form.get('description', '').strip()
        status = request.form.get('status', '')
        
        # Validate required fields
        if not name:
            flash('Grant name is required', 'error')
            return redirect(url_for('grants'))
            
        if not grantor:
            flash('Grantor/funding organization is required', 'error')
            return redirect(url_for('grants'))
        
        # Validate amount
        amount_str = request.form.get('amount', '')
        if not amount_str:
            flash('Grant amount is required', 'error')
            return redirect(url_for('grants'))
            
        # Check for NaN before conversion
        if amount_str.lower() == 'nan':
            flash('Invalid amount value', 'error')
            return redirect(url_for('grants'))
            
        try:
            amount = float(amount_str)
            # Additional amount validation
            if amount <= 0:
                flash('Grant amount must be greater than zero', 'error')
                return redirect(url_for('grants'))
                
            if amount > 10000000:  # $10 million is a reasonable upper limit
                flash('Grant amount exceeds maximum allowed value ($10,000,000)', 'error')
                return redirect(url_for('grants'))
                
        except ValueError:
            flash('Invalid amount format. Please enter a valid number.', 'error')
            return redirect(url_for('grants'))
        
        # Validate status
        valid_statuses = ['active', 'pending', 'upcoming', 'completed', 'rejected']
        if not status or status not in valid_statuses:
            flash('Please select a valid grant status', 'error')
            return redirect(url_for('grants'))
            
        # Handle start date with validation
        start_date = None
        if request.form.get('start_date'):
            try:
                start_date = parser.parse(request.form.get('start_date'))
            except Exception as e:
                flash(f'Invalid start date format. Please use MM/DD/YYYY format.', 'error')
                return redirect(url_for('grants'))
                
        # Handle end date with validation
        end_date = None
        if request.form.get('end_date'):
            try:
                end_date = parser.parse(request.form.get('end_date'))
            except Exception as e:
                flash(f'Invalid end date format. Please use MM/DD/YYYY format.', 'error')
                return redirect(url_for('grants'))
        
        # Validate date range
        if start_date and end_date and end_date < start_date:
            flash('End date cannot be earlier than start date', 'error')
            return redirect(url_for('grants'))
        
        # Convert datetime objects to date objects if they're not None
        if start_date:
            start_date = start_date.date()
        if end_date:
            end_date = end_date.date()
            
        # Check for duplicate grant names from same grantor
        existing_grant = Grant.query.filter_by(name=name, grantor=grantor).first()
        if existing_grant:
            flash(f'A grant with the name "{name}" from "{grantor}" already exists', 'error')
            return redirect(url_for('grants'))
            
        # Create the grant
        grant = Grant(
            name=name,
            grantor=grantor,
            description=description,
            amount=amount,
            start_date=start_date,
            end_date=end_date,
            status=status
        )
        
        db.session.add(grant)
        db.session.commit()
        
        flash(f'Grant "{name}" created successfully', 'success')
        return redirect(url_for('grant_details', grant_id=grant.id))
    except Exception as e:
        db.session.rollback()
        flash(f'Error creating grant: {str(e)}', 'error')
        return redirect(url_for('grants'))

@app.route('/grants/<int:grant_id>/add-goal', methods=['POST'])
@login_required
def add_grant_goal(grant_id):
    try:
        # Find the grant or return 404
        grant = Grant.query.get_or_404(grant_id)
        
        # Get and validate the description
        description = request.form.get('description', '').strip()
        if not description:
            flash('Goal description is required', 'error')
            return redirect(url_for('grant_details', grant_id=grant.id))
            
        # Process target amount if provided
        target_str = request.form.get('target', '')
        target = None
        
        if target_str.strip():
            try:
                target = float(target_str)
                
                # Validate the target amount
                if target <= 0:
                    flash('Target amount must be greater than zero', 'error')
                    return redirect(url_for('grant_details', grant_id=grant.id))
                    
                # Set a reasonable upper limit based on grant amount
                if target > float(grant.amount) * 2:  # Allow up to twice the grant amount
                    flash(f'Target amount seems unusually high (exceeds twice the grant amount)', 'warning')
            except ValueError:
                flash('Invalid target format. Please enter a valid number.', 'error')
                return redirect(url_for('grant_details', grant_id=grant.id))
        
        # Get the service ID if one was selected
        service_id = request.form.get('service_id')
        if service_id:
            # Verify the service exists
            service = Service.query.get(service_id)
            if not service:
                flash('Selected service not found', 'error')
                return redirect(url_for('grant_details', grant_id=grant.id))
        
        # Check for duplicate goals
        existing_goal = GrantGoal.query.filter_by(
            grant_id=grant.id, 
            description=description
        ).first()
        
        if existing_goal:
            flash('A goal with this description already exists for this grant', 'error')
            return redirect(url_for('grant_details', grant_id=grant.id))
        
        # Create the goal
        goal = GrantGoal(
            grant_id=grant.id,
            description=description,
            target=target,
            service_id=service_id if service_id else None
        )
        
        db.session.add(goal)
        db.session.commit()
        
        flash('Goal added successfully', 'success')
        return redirect(url_for('grant_details', grant_id=grant.id))
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding goal: {str(e)}', 'error')
        return redirect(url_for('grant_details', grant_id=grant_id))

@app.route('/grants/<int:grant_id>/update-goal/<int:goal_id>', methods=['POST'])
@login_required
def update_grant_goal(grant_id, goal_id):
    try:
        # Find the goal or return 404
        goal = GrantGoal.query.get_or_404(goal_id)
        
        # Make sure the goal belongs to the specified grant
        if goal.grant_id != grant_id:
            flash('Invalid goal ID', 'error')
            return redirect(url_for('grant_details', grant_id=grant_id))
        
        # Get progress value
        progress_str = request.form.get('current_progress', '')
        
        # Validate progress value
        if not progress_str.strip():
            flash('Progress value is required', 'error')
            return redirect(url_for('grant_details', grant_id=grant_id))
            
        try:
            # Convert to float and validate
            current_progress = float(progress_str)
            
            # Ensure progress is not negative
            if current_progress < 0:
                flash('Progress cannot be negative', 'error')
                return redirect(url_for('grant_details', grant_id=grant_id))
                
            # Get grant for amount validation
            grant = Grant.query.get(grant_id)
            
            # If target is defined for this goal, validate against it
            if goal.target and current_progress > goal.target * 1.5:
                flash(f'Progress value exceeds target by 50%. Please verify this is correct.', 'warning')
                
            # Update the goal progress
            goal.current_progress = current_progress
            
            # Update completion status
            if goal.target and goal.current_progress >= goal.target:
                goal.is_completed = True
                flash('Goal has been marked as completed!', 'success')
            elif goal.is_completed and goal.current_progress < goal.target:
                # If previously completed but now progress is less than target
                goal.is_completed = False
                flash('Goal has been marked as in-progress', 'info')
                
            # Get status update if provided
            status_note = request.form.get('status_note', '').strip()
            if status_note:
                goal.status_notes = status_note
                
            # Save changes
            db.session.commit()
            
            flash('Goal progress updated successfully', 'success')
            return redirect(url_for('grant_details', grant_id=grant_id))
        except ValueError:
            flash('Invalid progress format. Please enter a valid number.', 'error')
            return redirect(url_for('grant_details', grant_id=grant_id))
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating goal: {str(e)}', 'error')
        return redirect(url_for('grant_details', grant_id=grant_id))

@app.route('/grants/<int:grant_id>/add-accomplishment', methods=['POST'])
@login_required
def add_grant_accomplishment(grant_id):
    try:
        # Find the grant or return 404
        grant = Grant.query.get_or_404(grant_id)
        
        # Get and validate the description
        description = request.form.get('description', '').strip()
        if not description:
            flash('Accomplishment description is required', 'error')
            return redirect(url_for('grant_details', grant_id=grant.id))
            
        # Get and validate the date_achieved
        date_achieved = None
        date_str = request.form.get('date_achieved', '')
        
        if date_str:
            try:
                date_achieved = parser.parse(date_str)
                # Check if the date is in the future
                if date_achieved.date() > datetime.now().date():
                    flash('Date achieved cannot be in the future', 'error')
                    return redirect(url_for('grant_details', grant_id=grant.id))
                    
                # Check if the date is before the grant start date (if set)
                if grant.start_date and date_achieved.date() < grant.start_date:
                    flash('Date achieved is before the grant start date. Please verify this is correct.', 'warning')
                
                # Convert to date object
                date_achieved = date_achieved.date()
            except Exception:
                flash('Invalid date format. Please use MM/DD/YYYY format.', 'error')
                return redirect(url_for('grant_details', grant_id=grant.id))
        else:
            # Use current date if none provided
            date_achieved = datetime.now().date()
            
        # Get additional notes
        notes = request.form.get('notes', '').strip()
        
        # Check for duplicates
        existing_accomplishment = GrantAccomplishment.query.filter_by(
            grant_id=grant.id, 
            description=description
        ).first()
        
        if existing_accomplishment:
            flash('An accomplishment with this description already exists for this grant', 'error')
            return redirect(url_for('grant_details', grant_id=grant.id))
            
        # Create the accomplishment
        accomplishment = GrantAccomplishment(
            grant_id=grant.id,
            description=description,
            date_achieved=date_achieved,
            notes=notes
        )
        
        db.session.add(accomplishment)
        db.session.commit()
        
        flash('Accomplishment added successfully', 'success')
        
        # Check if any goal should be marked as completed
        goals = GrantGoal.query.filter_by(grant_id=grant.id, is_completed=False).all()
        
        for goal in goals:
            if description.lower() in goal.description.lower():
                goal.is_completed = True
                db.session.commit()
                flash(f'Related goal "{goal.description}" has been automatically marked as completed!', 'success')
                break
                
        return redirect(url_for('grant_details', grant_id=grant.id))
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding accomplishment: {str(e)}', 'error')
        return redirect(url_for('grant_details', grant_id=grant_id))

@app.route('/grants/<int:grant_id>/add-testimonial', methods=['POST'])
@login_required
def add_grant_testimonial(grant_id):
    try:
        grant = Grant.query.get_or_404(grant_id)
        
        client_id = request.form.get('client_id')
        testimonial = request.form.get('testimonial')
        
        testimonial_date = None
        if request.form.get('testimonial_date'):
            try:
                date_obj = parser.parse(request.form.get('testimonial_date'))
                if date_obj:
                    testimonial_date = date_obj.date()
            except Exception as e:
                flash(f'Invalid testimonial date format: {str(e)}. Using current date instead.', 'warning')
                testimonial_date = datetime.now().date()
                
        is_anonymous = 'is_anonymous' in request.form
        
        testimonial_entry = GrantTestimonial(
            grant_id=grant.id,
            client_id=client_id if not is_anonymous else None,
            testimonial=testimonial,
            testimonial_date=testimonial_date,
            is_anonymous=is_anonymous
        )
        
        db.session.add(testimonial_entry)
        db.session.commit()
        
        flash('Testimonial added successfully', 'success')
        return redirect(url_for('grant_details', grant_id=grant.id))
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding testimonial: {str(e)}', 'error')
        return redirect(url_for('grant_details', grant_id=grant_id))

# Notification routes
@app.route('/notifications')
@login_required
def notifications():
    notifications_list = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
    
    return render_template('notifications.html', notifications=notifications_list)

@app.route('/notifications/mark-read/<int:notification_id>', methods=['POST'])
@login_required
def mark_notification_read(notification_id):
    try:
        notification = Notification.query.get_or_404(notification_id)
        
        if notification.user_id != current_user.id:
            return jsonify({'success': False, 'error': 'Unauthorized'}), 403
        
        notification.is_read = True
        db.session.commit()
        
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/notifications/mark-all-read', methods=['POST'])
@login_required
def mark_all_notifications_read():
    try:
        notifications = Notification.query.filter_by(user_id=current_user.id, is_read=False).all()
        
        for notification in notifications:
            notification.is_read = True
        
        db.session.commit()
        
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

# Settings routes
@app.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    rooms = Room.query.all()
    users = User.query.all()
    
    # Get appointment view types for settings
    appointment_view_types = [
        {'id': 'weekly', 'name': 'Weekly Calendar View'},
        {'id': 'daily', 'name': 'Daily Schedule View'},
        {'id': 'list', 'name': 'List View'}
    ]
    
    # Handle POST requests for different settings forms
    if request.method == 'POST':
        action = request.form.get('action')
        
        # Handle general business settings
        if action == 'general':
            try:
                # Get current user preferences or create new
                if not current_user.preferences_json:
                    preferences = {}
                else:
                    preferences = json.loads(current_user.preferences_json)
                
                # If no general settings exist, initialize the section
                if 'general_settings' not in preferences:
                    preferences['general_settings'] = {}
                
                # Update general settings from form
                preferences['general_settings'].update({
                    'center_name': request.form.get('center_name', 'Aloha Light Center'),
                    'address': request.form.get('address', ''),
                    'phone': request.form.get('phone', ''),
                    'email': request.form.get('email', '')
                })
                
                # Save updated preferences back to user
                current_user.preferences_json = json.dumps(preferences)
                db.session.commit()
                
                flash('General settings updated successfully', 'success')
                return redirect(url_for('settings') + '#general')
            except Exception as e:
                db.session.rollback()
                flash(f'Error updating general settings: {str(e)}', 'error')
                return redirect(url_for('settings') + '#general')
                
        # Handle invoice template settings
        elif action == 'invoice_template':
            try:
                # Get current user preferences or create new
                if not current_user.preferences_json:
                    preferences = {}
                else:
                    preferences = json.loads(current_user.preferences_json)
                
                # If no invoice settings exist, initialize the section
                if 'invoice_settings' not in preferences:
                    preferences['invoice_settings'] = {}
                
                # Update invoice settings from form
                preferences['invoice_settings'].update({
                    'header_text': request.form.get('header_text', 'Aloha Light Center - Invoice'),
                    'footer_text': request.form.get('invoice_footer', 'Thank you for your business!'),
                    'primary_color': request.form.get('invoice_color', '#4f46e5'),
                    'include_logo': 'include_logo' in request.form,
                    'show_tax_details': 'show_tax_details' in request.form,
                    'include_payment_methods': 'include_payment_methods' in request.form,
                    'payment_methods': request.form.get('payment_methods', 'Cash, Check, Credit Card'),
                    'custom_css': request.form.get('custom_css', '')
                })
                
                # Save updated preferences back to user
                current_user.preferences_json = json.dumps(preferences)
                db.session.commit()
                
                flash('Invoice template settings updated successfully', 'success')
                return redirect(url_for('settings') + '#invoice-editor')
            except Exception as e:
                db.session.rollback()
                flash(f'Error updating invoice settings: {str(e)}', 'error')
                return redirect(url_for('settings') + '#invoice-editor')
    
    # Get current settings for template
    invoice_settings = {}
    general_settings = {}
    appointment_view_settings = {}
    
    if current_user.preferences_json:
        try:
            preferences = json.loads(current_user.preferences_json)
            invoice_settings = preferences.get('invoice_settings', {})
            general_settings = preferences.get('general_settings', {})
            appointment_view_settings = preferences.get('appointment_view_settings', {})
        except:
            # If there's an error parsing JSON, use empty settings
            pass
    
    return render_template('settings.html', 
                          rooms=rooms, 
                          users=users, 
                          appointment_view_types=appointment_view_types,
                          invoice_settings=invoice_settings,
                          general_settings=general_settings,
                          appointment_view_settings=appointment_view_settings)
                          
@app.route('/rooms/manage', methods=['GET', 'POST'])
@login_required
def manage_rooms():
    """Room management interface with capacity settings"""
    if request.method == 'POST':
        try:
            action = request.form.get('action')
            if not action:
                flash('No action specified', 'error')
                return redirect(url_for('manage_rooms'))
            
            if action == 'edit':
                room_id = request.form.get('room_id', type=int)
                if not room_id:
                    flash('No room ID provided', 'error')
                    return redirect(url_for('manage_rooms'))
                    
                room = Room.query.get_or_404(room_id)
                
                # Validate name (required)
                name = request.form.get('name')
                if not name or not name.strip():
                    flash('Room name is required', 'error')
                    return redirect(url_for('manage_rooms'))
                
                # Get and validate capacity
                capacity_str = request.form.get('capacity')
                try:
                    capacity = int(capacity_str) if capacity_str else 1
                    if capacity < 1:
                        flash('Capacity must be at least 1', 'error')
                        return redirect(url_for('manage_rooms'))
                except ValueError:
                    flash('Capacity must be a valid number', 'error')
                    return redirect(url_for('manage_rooms'))
                
                room.name = name
                room.description = request.form.get('description', '')
                room.capacity = capacity
                room.is_active = 'is_active' in request.form
                
                db.session.commit()
                flash(f'Room "{room.name}" updated successfully.', 'success')
                
            elif action == 'delete':
                room_id = request.form.get('room_id', type=int)
                if not room_id:
                    flash('No room ID provided', 'error')
                    return redirect(url_for('manage_rooms'))
                    
                room = Room.query.get_or_404(room_id)
                
                # Check if room has appointments before deleting
                appointments = Appointment.query.filter_by(room_id=room_id).count()
                if appointments > 0:
                    flash(f'Cannot delete room "{room.name}" as it has {appointments} appointments. Consider deactivating it instead.', 'danger')
                else:
                    # Add an extra confirmation check for delete operations
                    confirmation = request.form.get('confirm_delete')
                    if not confirmation or confirmation.lower() != 'true':
                        flash('Please confirm deletion', 'warning')
                        return redirect(url_for('manage_rooms'))
                        
                    db.session.delete(room)
                    db.session.commit()
                    flash(f'Room "{room.name}" deleted successfully.', 'success')
            else:
                flash(f'Unknown action: {action}', 'error')
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'error')
        
        return redirect(url_for('manage_rooms'))
    
    # Get all rooms ordered by name
    rooms = Room.query.order_by(Room.name).all()
    return render_template('manage_rooms.html', rooms=rooms)

@app.route('/settings/rooms/create', methods=['POST'])
@login_required
def create_room():
    try:
        # Get and validate room name (required)
        name = request.form.get('name')
        if not name or not name.strip():
            flash('Room name is required', 'error')
            return redirect(url_for('settings'))
            
        # Validate room with same name doesn't already exist
        existing_room = Room.query.filter(Room.name == name.strip()).first()
        if existing_room:
            flash(f'A room with the name "{name}" already exists', 'error')
            return redirect(url_for('settings'))
            
        # Get and validate description
        description = request.form.get('description', '')
        
        # Get and validate capacity
        capacity_str = request.form.get('capacity')
        try:
            capacity = int(capacity_str) if capacity_str else 1
            if capacity < 1:
                flash('Capacity must be at least 1', 'error')
                return redirect(url_for('settings'))
        except ValueError:
            flash('Capacity must be a valid number', 'error')
            return redirect(url_for('settings'))
        
        # Create the room
        room = Room(
            name=name.strip(), 
            description=description,
            capacity=capacity,
            is_active=True  # Default to active
        )
        
        db.session.add(room)
        db.session.commit()
        
        flash(f'Room "{name}" created successfully', 'success')
        return redirect(url_for('settings'))
    except Exception as e:
        db.session.rollback()
        flash(f'Error creating room: {str(e)}', 'error')
        return redirect(url_for('settings'))

@app.route('/settings/users/create', methods=['POST'])
@login_required
def create_user():
    try:
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')
        employment_type = request.form.get('employment_type', 'staff')
        specialty = request.form.get('specialty')
        phone = request.form.get('phone')
        profile_image_url = request.form.get('profile_image_url')
        
        # Validate input
        if not username or not email or not password:
            flash('Username, email, and password are required', 'error')
            return redirect(url_for('settings'))
            
        # Check if user already exists
        existing_user = User.query.filter((User.username == username) | (User.email == email)).first()
        if existing_user:
            flash('A user with this username or email already exists', 'error')
            return redirect(url_for('settings'))
        
        user = User(
            username=username, 
            email=email, 
            role=role,
            employment_type=employment_type,
            specialty=specialty,
            phone=phone,
            profile_image_url=profile_image_url
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        flash('User created successfully', 'success')
        return redirect(url_for('settings'))
    except Exception as e:
        db.session.rollback()
        flash(f'Error creating user: {str(e)}', 'error')
        return redirect(url_for('settings'))
        
@app.route('/admin/update-user/<int:user_id>', methods=['POST'])
@login_required
def admin_update_user(user_id):
    try:
        # Verify admin permissions
        if current_user.role != 'admin':
            flash('You do not have permission to update users', 'error')
            return redirect(url_for('settings'))
            
        # Get the user to update
        user = User.query.get_or_404(user_id)
        
        # Get form data
        username = request.form.get('username')
        email = request.form.get('email')
        role = request.form.get('role')
        employment_type = request.form.get('employment_type')
        specialty = request.form.get('specialty')
        phone = request.form.get('phone')
        profile_image_url = request.form.get('profile_image_url')
        password = request.form.get('password')
        
        # Validate required fields
        if not username or not email:
            flash('Username and email are required', 'error')
            return redirect(url_for('settings'))
            
        # Check if username or email already exists for different user
        existing_user = User.query.filter(
            ((User.username == username) | (User.email == email)) & 
            (User.id != user_id)
        ).first()
        
        if existing_user:
            flash('Another user with this username or email already exists', 'error')
            return redirect(url_for('settings'))
        
        # Update user details
        user.username = username
        user.email = email
        if role:
            user.role = role
        if employment_type:
            user.employment_type = employment_type
        if specialty:
            user.specialty = specialty
        if phone:
            user.phone = phone
        if profile_image_url:
            user.profile_image_url = profile_image_url
            
        # Only update password if provided
        if password and password.strip():
            user.set_password(password)
            
        db.session.commit()
        flash(f'User {username} updated successfully', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating user: {str(e)}', 'error')
        
    return redirect(url_for('settings'))

# Staff Management Routes
@app.route('/manage-staff', methods=['GET'])
def manage_staff():
    # Get all users
    users = User.query.all()
    return render_template('staff_management.html', users=users, current_user=current_user)

@app.route('/update-user/<int:user_id>', methods=['POST'])
@login_required
def update_staff_user(user_id):
    try:
        # Get the user to update
        user = User.query.get_or_404(user_id)
        
        # Verify admin permissions or self-update
        if current_user.role != 'Admin' and current_user.id != user.id:
            flash('You do not have permission to update this user', 'error')
            return redirect(url_for('manage_staff'))
        
        # Get form data
        username = request.form.get('username')
        email = request.form.get('email')
        role = request.form.get('role')
        employment_type = request.form.get('employment_type')
        specialty = request.form.get('specialty')
        phone = request.form.get('phone')
        profile_image_url = request.form.get('profile_image_url')
        password = request.form.get('password')
        
        # Validate required fields
        if not username or not email:
            flash('Username and email are required', 'error')
            return redirect(url_for('manage_staff'))
            
        # Check if username or email already exists for different user
        existing_user = User.query.filter(
            ((User.username == username) | (User.email == email)) & 
            (User.id != user_id)
        ).first()
        
        if existing_user:
            flash('Another user with this username or email already exists', 'error')
            return redirect(url_for('manage_staff'))
        
        # Update user details
        user.username = username
        user.email = email
        if role:
            user.role = role
        if employment_type:
            user.employment_type = employment_type
        if specialty:
            user.specialty = specialty
        if phone:
            user.phone = phone
        if profile_image_url:
            user.profile_image_url = profile_image_url
            
        # Only update password if provided
        if password and password.strip():
            user.set_password(password)
            
        db.session.commit()
        flash(f'User {username} updated successfully', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating user: {str(e)}', 'error')
        
    return redirect(url_for('manage_staff'))

@app.route('/add-user', methods=['POST'])
@login_required
def add_staff_user():
    try:
        # Verify admin permissions
        if current_user.role != 'Admin':
            flash('You do not have permission to add users', 'error')
            return redirect(url_for('manage_staff'))
            
        # Get form data
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')
        employment_type = request.form.get('employment_type', 'staff')
        specialty = request.form.get('specialty')
        phone = request.form.get('phone')
        profile_image_url = request.form.get('profile_image_url')
        
        # Validate input
        if not username or not email or not password:
            flash('Username, email, and password are required', 'error')
            return redirect(url_for('manage_staff'))
            
        # Check if user already exists
        existing_user = User.query.filter((User.username == username) | (User.email == email)).first()
        if existing_user:
            flash('A user with this username or email already exists', 'error')
            return redirect(url_for('manage_staff'))
        
        user = User(
            username=username, 
            email=email, 
            role=role,
            employment_type=employment_type,
            specialty=specialty,
            phone=phone,
            profile_image_url=profile_image_url
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        flash(f'User {username} created successfully', 'success')
        return redirect(url_for('manage_staff'))
    except Exception as e:
        db.session.rollback()
        flash(f'Error creating user: {str(e)}', 'error')
        return redirect(url_for('manage_staff'))
        
@app.route('/delete-user/<int:user_id>', methods=['GET'])
@login_required
def delete_staff_user(user_id):
    try:
        # Verify admin permissions
        if current_user.role != 'Admin':
            flash('You do not have permission to delete users', 'error')
            return redirect(url_for('manage_staff'))
            
        # Don't allow deleting yourself
        if current_user.id == user_id:
            flash('You cannot delete your own account', 'error')
            return redirect(url_for('manage_staff'))
            
        # Get the user to delete
        user = User.query.get_or_404(user_id)
        
        # Delete the user
        db.session.delete(user)
        db.session.commit()
        
        flash(f'User {user.username} deleted successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting user: {str(e)}', 'error')
        
    return redirect(url_for('manage_staff'))

@app.route('/update-schedule', methods=['POST'])
@login_required
def update_schedule():
    try:
        # Get schedule data from the form
        schedule_data = request.form.get('schedule_data')
        
        if not schedule_data:
            flash('No schedule data provided', 'error')
            return redirect(url_for('manage_staff'))
            
        # Parse JSON data
        import json
        schedule = json.loads(schedule_data)
        
        # Update the schedules for each user
        for item in schedule:
            # Find the user by name
            user_name = item.get('staff')
            user = User.query.filter_by(username=user_name).first()
            
            if user:
                # Get existing schedule or create new
                user_schedule = user.schedule or {}
                
                # Add or update shift
                day = item.get('day')
                shift = item.get('shift').lower().split(' ')[0]  # Extract "morning", "afternoon", "evening"
                
                if 'days' not in user_schedule:
                    user_schedule['days'] = {}
                
                if day not in user_schedule['days']:
                    user_schedule['days'][day] = []
                    
                # Avoid duplicates
                if shift not in user_schedule['days'][day]:
                    user_schedule['days'][day].append(shift)
                
                # Save the updated schedule
                user.schedule = user_schedule
        
        db.session.commit()
        flash('Staff schedule updated successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating schedule: {str(e)}', 'error')
        
    return redirect(url_for('manage_staff'))

# This route is now handled by the add_staff_user function above
@app.route('/staff/add', methods=['POST'])
@login_required
def staff_add_direct():
    try:
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')
        
        # Validate input
        if not username or not email or not password:
            flash('Username, email, and password are required', 'error')
            return redirect(url_for('manage_staff'))
            
        # Check if user already exists
        existing_user = User.query.filter((User.username == username) | (User.email == email)).first()
        if existing_user:
            flash('A user with this username or email already exists', 'error')
            return redirect(url_for('manage_staff'))
        
        # Create new user
        user = User(username=username, email=email, role=role)
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        flash(f'User {username} created successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error creating user: {str(e)}', 'error')
        
    return redirect(url_for('manage_staff'))

@app.route('/staff/update/<int:user_id>', methods=['POST'])
@login_required
def update_user(user_id):
    try:
        # Get the user to update
        user = User.query.get_or_404(user_id)
        
        # Get form data
        username = request.form.get('username')
        email = request.form.get('email')
        role = request.form.get('role')
        password = request.form.get('password')
        
        # Get additional fields
        employment_type = request.form.get('employment_type', 'staff')
        specialty = request.form.get('specialty')
        phone = request.form.get('phone')
        profile_image_url = request.form.get('profile_image_url')
        
        # Validate required fields
        if not username or not email:
            flash('Username and email are required', 'error')
            return redirect(url_for('manage_staff'))
            
        # Check if username or email already exists for different user
        existing_user = User.query.filter(
            ((User.username == username) | (User.email == email)) & 
            (User.id != user_id)
        ).first()
        
        if existing_user:
            flash('Another user with this username or email already exists', 'error')
            return redirect(url_for('manage_staff'))
        
        # Update user details
        user.username = username
        user.email = email
        if role:
            user.role = role
        
        # Update additional fields
        if employment_type:
            user.employment_type = employment_type
        if specialty:
            user.specialty = specialty
        if phone:
            user.phone = phone
        if profile_image_url:
            user.profile_image_url = profile_image_url
            
        # Only update password if provided
        if password and password.strip():
            user.set_password(password)
            
        db.session.commit()
        flash(f'User {username} updated successfully', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating user: {str(e)}', 'error')
        
    return redirect(url_for('manage_staff'))

@app.route('/staff/delete/<int:user_id>', methods=['GET'])
@login_required
def delete_user(user_id):
    try:
        # Prevent deleting yourself
        if user_id == current_user.id:
            flash('You cannot delete your own account', 'error')
            return redirect(url_for('manage_staff'))
            
        user = User.query.get_or_404(user_id)
        username = user.username
        
        db.session.delete(user)
        db.session.commit()
        
        flash(f'User {username} deleted successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting user: {str(e)}', 'error')
        
    return redirect(url_for('manage_staff'))

# Calendly webhooks
@app.route('/webhooks/calendly', methods=['POST'])
def calendly_webhook():
    try:
        data = request.json
        event_type = data.get('event')
        
        if event_type == 'invitee.created':
            # Handle new appointment
            payload = data.get('payload', {})
            event = payload.get('event', {})
            invitee = payload.get('invitee', {})
            
            # Extract event details
            try:
                start_time = event.get('start_time')
                end_time = event.get('end_time')
                
                if not start_time or not end_time:
                    return jsonify({'success': False, 'error': 'Missing start or end time in event data'}), 400
                    
                event_start = parser.parse(start_time)
                event_end = parser.parse(end_time)
                
            except Exception as e:
                return jsonify({'success': False, 'error': f'Error parsing event dates: {str(e)}'}), 400
                
            calendly_event_id = event.get('uuid')
            
            # Extract invitee details
            name = invitee.get('name', '').split(' ', 1)
            first_name = name[0]
            last_name = name[1] if len(name) > 1 else ''
            email = invitee.get('email')
            
            # Find or create client
            client = Client.query.filter_by(email=email).first()
            
            if not client:
                client = Client(
                    first_name=first_name,
                    last_name=last_name,
                    email=email
                )
                db.session.add(client)
                db.session.flush()
            
            # Create appointment
            appointment = Appointment(
                client_id=client.id,
                start_time=event_start,
                end_time=event_end,
                calendly_event_id=calendly_event_id,
                status='scheduled'
            )
            
            db.session.add(appointment)
            db.session.commit()
            
            # Create notification safely
            client_name = "Client"
            if client and hasattr(client, 'first_name') and hasattr(client, 'last_name'):
                if client.first_name and client.last_name:
                    client_name = f"{client.first_name} {client.last_name}"
            
            # Format date safely
            appointment_date = "unknown date"
            try:
                appointment_date = event_start.strftime('%Y-%m-%d %H:%M')
            except:
                pass
                
            notification_message = f"New appointment booked via Calendly for {client_name} on {appointment_date}"
            send_notification("appointment", "New Calendly Booking", notification_message, appointment.id)
            
            return jsonify({'success': True})
        
        elif event_type == 'invitee.canceled':
            # Handle cancellation
            payload = data.get('payload', {})
            event = payload.get('event', {})
            calendly_event_id = event.get('uuid')
            
            # Find appointment by Calendly event ID
            appointment = Appointment.query.filter_by(calendly_event_id=calendly_event_id).first()
            
            if appointment:
                appointment.status = 'cancelled'
                db.session.commit()
                
                # Create notification
                client = Client.query.get(appointment.client_id)
                
                # Handle client data safely
                client_name = "Client"
                if client and hasattr(client, 'first_name') and hasattr(client, 'last_name'):
                    if client.first_name and client.last_name:
                        client_name = f"{client.first_name} {client.last_name}"
                
                # Format appointment date safely
                appointment_date = "unknown date"
                if appointment.start_time:
                    try:
                        appointment_date = appointment.start_time.strftime('%Y-%m-%d %H:%M')
                    except:
                        pass
                
                notification_message = f"Appointment canceled via Calendly for {client_name} on {appointment_date}"
                send_notification("appointment", "Calendly Cancellation", notification_message, appointment.id)
            
            return jsonify({'success': True})
        
        return jsonify({'success': True})
    except Exception as e:
        logging.error(f"Error processing Calendly webhook: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

# Appointment API endpoint for detail modal
@app.route('/appointments/<int:appointment_id>/details', methods=['GET'])
@login_required
def get_appointment_details_json(appointment_id):
    """API endpoint to get appointment details in JSON format for the modal popup"""
    appointment = Appointment.query.get_or_404(appointment_id)
    
    # Format services for JSON response
    services = []
    for appt_service in appointment.appointment_services:
        if appt_service.service:
            services.append({
                'name': appt_service.service.name,
                'price': float(appt_service.price if appt_service.price else appt_service.service.price),
                'duration': appt_service.service.duration
            })
    
    # Calculate total price
    total_price = sum(service['price'] for service in services)
    
    # Format client info
    client_name = f"{appointment.client.first_name} {appointment.client.last_name}" if appointment.client else "N/A"
    client_phone = appointment.client.phone if appointment.client else None
    client_email = appointment.client.email if appointment.client else None
    
    # Format appointment data for JSON response
    appointment_data = {
        'id': appointment.id,
        'client_name': client_name,
        'client_phone': client_phone,
        'client_email': client_email,
        'start_date': appointment.start_time.strftime('%A, %B %d, %Y') if appointment.start_time else None,
        'start_time': appointment.start_time.strftime('%I:%M %p') if appointment.start_time else None,
        'end_time': appointment.end_time.strftime('%I:%M %p') if appointment.end_time else None,
        'status': appointment.status,
        'room': appointment.room.name if appointment.room else None,
        'payment_status': appointment.payment_status or 'unpaid',
        'notes': appointment.notes,
        'services': services,
        'total_price': total_price,
        'is_group_booking': appointment.is_group_booking,
        'seats_booked': appointment.seats_booked
    }
    
    return jsonify({
        'success': True,
        'appointment': appointment_data
    })

# API routes for calendar
@app.route('/api/appointments')
@login_required
def api_appointments():
    start = request.args.get('start')
    end = request.args.get('end')
    
    try:
        start_date = parser.parse(start)
        end_date = parser.parse(end)
        
        appointments = Appointment.query.filter(
            Appointment.start_time >= start_date,
            Appointment.start_time <= end_date
        ).all()
        
        events = []
        
        for appointment in appointments:
            client = Client.query.get(appointment.client_id)
            room = Room.query.get(appointment.room_id) if appointment.room_id else None
            
            services = []
            for service in appointment.appointment_services:
                services.append(service.service.name)
            
            # Set color based on status
            color_map = {
                'scheduled': '#4CAF50',  # Green
                'checked-in': '#2196F3',  # Blue
                'completed': '#9E9E9E',  # Grey
                'cancelled': '#F44336'   # Red
            }
            
            events.append({
                'id': appointment.id,
                'title': f"{client.first_name} {client.last_name}",
                'start': appointment.start_time.isoformat(),
                'end': appointment.end_time.isoformat(),
                'resourceId': appointment.room_id if appointment.room_id else None,
                'color': color_map.get(appointment.status, '#4CAF50'),
                'extendedProps': {
                    'client_id': client.id,
                    'client_name': f"{client.first_name} {client.last_name}",
                    'status': appointment.status,
                    'services': services,
                    'room': room.name if room else None
                }
            })
        
        return jsonify(events)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# Initialize database with default data if empty
@app.route('/init-db', methods=['GET'])
def init_db():
    try:
        # Check if we already have users
        if User.query.count() > 0:
            return jsonify({'success': False, 'message': 'Database already initialized'})
        
        # Create admin user
        admin = User(username='admin', email='admin@alohalightcenter.com', role='admin')
        admin.set_password('admin123')
        db.session.add(admin)
        
        # Create demo staff
        staff = User(username='staff', email='staff@alohalightcenter.com', role='staff')
        staff.set_password('staff123')
        db.session.add(staff)
        
        # Create service categories
        categories = [
            ServiceCategory(name='Massage', description='Massage therapy services'),
            ServiceCategory(name='Energy Work', description='Energy healing services'),
            ServiceCategory(name='Animal Services', description='Services for pets and animals')
        ]
        db.session.add_all(categories)
        db.session.flush()
        
        # Create services
        services = [
            Service(name='Swedish Massage', description='Relaxation massage', price=80.00, duration=60, category_id=1),
            Service(name='Deep Tissue Massage', description='Therapeutic massage', price=100.00, duration=60, category_id=1),
            Service(name='Hot Stone Massage', description='Massage with hot stones', price=120.00, duration=90, category_id=1),
            Service(name='Reiki Session', description='Energy healing', price=75.00, duration=60, category_id=2),
            Service(name='Crystal Healing', description='Healing with crystals', price=85.00, duration=60, category_id=2),
            Service(name='Animal Reiki', description='Reiki for animals', price=65.00, duration=45, category_id=3),
            Service(name='Pet Massage', description='Massage for pets', price=55.00, duration=30, category_id=3)
        ]
        db.session.add_all(services)
        
        # Create packages
        packages = [
            Package(name='Relaxation Package', description='3 massage sessions', price=210.00),
            Package(name='Energy Package', description='3 energy healing sessions', price=195.00),
            Package(name='Pet Wellness', description='3 pet therapy sessions', price=150.00)
        ]
        db.session.add_all(packages)
        db.session.flush()
        
        # Add services to packages
        package_services = [
            PackageService(package_id=1, service_id=1, quantity=3),
            PackageService(package_id=2, service_id=4, quantity=3),
            PackageService(package_id=3, service_id=6, quantity=3)
        ]
        db.session.add_all(package_services)
        
        # Create rooms
        rooms = [
            Room(name='Healing Room 1', description='Main treatment room'),
            Room(name='Healing Room 2', description='Secondary treatment room'),
            Room(name='Animal Room', description='Room for animal treatments')
        ]
        db.session.add_all(rooms)
        
        # Create demo clients
        clients = [
            Client(first_name='John', last_name='Doe', email='john@example.com', phone='555-123-4567'),
            Client(first_name='Jane', last_name='Smith', email='jane@example.com', phone='555-765-4321'),
            Client(first_name='Bob', last_name='Johnson', email='bob@example.com', phone='555-987-6543')
        ]
        db.session.add_all(clients)
        db.session.flush()
        
        # Create pets for clients
        pets = [
            Pet(client_id=2, name='Max', species='Dog', breed='Golden Retriever', age=5),
            Pet(client_id=3, name='Whiskers', species='Cat', breed='Siamese', age=3)
        ]
        db.session.add_all(pets)
        
        # Create a grant
        grant = Grant(
            name='Community Healing Project',
            grantor='Local Health Foundation',
            description='Grant for providing healing services to underserved communities',
            amount=5000.00,
            start_date=datetime.now().date(),
            end_date=(datetime.now() + timedelta(days=365)).date(),
            status='active'
        )
        db.session.add(grant)
        db.session.flush()
        
        # Create grant goals
        goals = [
            GrantGoal(grant_id=1, description='Provide healing services to 50 individuals', target=50),
            GrantGoal(grant_id=1, description='Host 5 community workshops', target=5)
        ]
        db.session.add_all(goals)
        
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Database initialized with demo data'})
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error initializing database: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500
        
# Calendly integration routes
@app.route('/calendly/webhook-events', methods=['POST'])
def handle_calendly_webhook():
    """Handle Calendly webhook events"""
    try:
        # Verify webhook signature if available
        payload = request.json
        
        if not payload:
            return jsonify({'success': False, 'error': 'Invalid webhook data'}), 400
        
        # Process the webhook event
        result = calendly_integration.handle_webhook_event(payload)
        
        if result.get('success'):
            return jsonify({'success': True, 'message': result.get('message', 'Webhook processed successfully')})
        else:
            return jsonify({'success': False, 'error': result.get('error', 'Unknown error')}), 500
    
    except Exception as e:
        logging.error(f"Error processing Calendly webhook: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/calendly/test-connection', methods=['POST'])
@login_required
def test_calendly_connection():
    """Test Calendly API connection with provided credentials"""
    try:
        data = request.get_json()
        api_token = data.get('api_key')
        user_uri = data.get('user_uri')
        
        # Store temporarily for testing
        temp_token = os.environ.get('CALENDLY_API_TOKEN')
        temp_user_uri = os.environ.get('CALENDLY_USER_URI')
        
        # Set the provided values temporarily
        if api_token:
            os.environ['CALENDLY_API_TOKEN'] = api_token
        if user_uri:
            os.environ['CALENDLY_USER_URI'] = user_uri
        
        # Test the connection
        is_valid = calendly_integration.verify_calendly_credentials()
        
        # Restore original values
        if temp_token:
            os.environ['CALENDLY_API_TOKEN'] = temp_token
        else:
            os.environ.pop('CALENDLY_API_TOKEN', None)
            
        if temp_user_uri:
            os.environ['CALENDLY_USER_URI'] = temp_user_uri
        elif 'CALENDLY_USER_URI' in os.environ:
            os.environ.pop('CALENDLY_USER_URI', None)
        
        if is_valid:
            return jsonify({'success': True})
        else:
            return jsonify({'success': False, 'error': 'Could not validate Calendly credentials'})
    except Exception as e:
        logging.error(f"Error testing Calendly connection: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/calendly/sync', methods=['POST'])
@login_required
def sync_calendly_events():
    """Manually trigger a sync of Calendly events"""
    try:
        days_back = int(request.form.get('days_back', 7))
        days_forward = int(request.form.get('days_forward', 30))
        
        result = calendly_integration.sync_calendly_events(days_back, days_forward)
        
        if result.get('success'):
            flash(result.get('message', 'Successfully synced events from Calendly'), 'success')
        else:
            flash(f"Failed to sync Calendly events: {result.get('error', 'Unknown error')}", 'error')
            
        return redirect(url_for('settings'))
    
    except Exception as e:
        logging.error(f"Error syncing Calendly events: {str(e)}")
        flash(f"Error syncing Calendly events: {str(e)}", 'error')
        return redirect(url_for('settings'))

@app.route('/settings/calendly', methods=['GET'])
@login_required
def calendly_settings():
    """Calendly integration settings page"""
    calendly_api_token = os.environ.get('CALENDLY_API_TOKEN', '')
    calendly_user_uri = os.environ.get('CALENDLY_USER_URI', '')
    
    # Check if connection is working
    calendly_connected = False
    if calendly_api_token:
        calendly_connected = calendly_integration.verify_calendly_credentials()
    
    return render_template(
        'calendly_settings.html',
        calendly_api_token=calendly_api_token,
        calendly_user_uri=calendly_user_uri,
        calendly_connected=calendly_connected
    )

@app.route('/settings/calendly/save', methods=['POST'])
@login_required
def save_calendly_settings():
    """Save Calendly API settings"""
    try:
        api_token = request.form.get('api_key')
        user_uri = request.form.get('user_uri')
        
        # Save settings to environment variables
        if api_token:
            os.environ['CALENDLY_API_TOKEN'] = api_token
            
        if user_uri:
            os.environ['CALENDLY_USER_URI'] = user_uri
        elif 'CALENDLY_USER_URI' in os.environ:
            # If user cleared the field, remove the variable
            os.environ.pop('CALENDLY_USER_URI', None)
        
        # Verify credentials and set up integration
        if calendly_integration.setup_calendly_integration():
            flash('Calendly integration set up successfully', 'success')
        else:
            flash('Failed to verify Calendly credentials', 'error')
        
        return redirect(url_for('calendly_settings'))
    
    except Exception as e:
        logging.error(f"Error saving Calendly settings: {str(e)}")
        flash(f"Error saving Calendly settings: {str(e)}", 'error')
        return redirect(url_for('calendly_settings'))

# Appointment drag and drop routes
@app.route('/appointments/move', methods=['POST'])
@login_required
def move_appointment():
    """Move an appointment to a new time/room"""
    try:
        data = request.json
        appointment_id = data.get('appointment_id')
        new_start_time = data.get('start_time')
        new_end_time = data.get('end_time')
        new_room_id = data.get('room_id')
        
        if not appointment_id or not new_start_time:
            return jsonify({'success': False, 'error': 'Missing required parameters'}), 400
        
        # Parse the datetime strings
        start_time = parser.parse(new_start_time)
        end_time = parser.parse(new_end_time) if new_end_time else None
        
        # Get the appointment
        appointment = Appointment.query.get_or_404(appointment_id)
        
        # Calculate duration if end_time not provided
        if not end_time:
            duration = appointment.end_time - appointment.start_time
            end_time = start_time + duration
        
        # Check for conflicts if room_id provided
        if new_room_id:
            conflicting_appointment = Appointment.query.filter(
                Appointment.room_id == new_room_id,
                Appointment.id != appointment_id,
                Appointment.status.in_(['scheduled', 'checked-in']),
                db.or_(
                    # Appointment starts during the requested time slot
                    db.and_(
                        Appointment.start_time >= start_time,
                        Appointment.start_time < end_time
                    ),
                    # Appointment ends during the requested time slot
                    db.and_(
                        Appointment.end_time > start_time,
                        Appointment.end_time <= end_time
                    ),
                    # Appointment spans the entire requested time slot
                    db.and_(
                        Appointment.start_time <= start_time,
                        Appointment.end_time >= end_time
                    )
                )
            ).first()
            
            if conflicting_appointment:
                return jsonify({
                    'success': False, 
                    'error': 'Time slot is already booked',
                    'conflict': {
                        'id': conflicting_appointment.id,
                        'client': f"{conflicting_appointment.client.first_name} {conflicting_appointment.client.last_name}",
                        'start_time': conflicting_appointment.start_time.isoformat(),
                        'end_time': conflicting_appointment.end_time.isoformat()
                    }
                }), 409
        
        # Update the appointment
        appointment.start_time = start_time
        appointment.end_time = end_time
        
        if new_room_id:
            appointment.room_id = new_room_id
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'appointment': {
                'id': appointment.id,
                'start_time': appointment.start_time.isoformat(),
                'end_time': appointment.end_time.isoformat(),
                'room_id': appointment.room_id
            }
        })
    
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error moving appointment: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/rooms/status', methods=['GET'])
@login_required
def get_room_status():
    """Get the current status of all rooms"""
    try:
        rooms = Room.query.filter_by(is_active=True).all()
        now = datetime.now()
        
        room_status = []
        for room in rooms:
            # Check if room is currently occupied
            current_appointment = Appointment.query.filter(
                Appointment.room_id == room.id,
                Appointment.start_time <= now,
                Appointment.end_time >= now,
                Appointment.status.in_(['scheduled', 'checked-in'])
            ).first()
            
            # Get upcoming appointments for the day
            today_start = datetime.combine(now.date(), datetime.min.time())
            today_end = datetime.combine(now.date(), datetime.max.time())
            
            upcoming_appointments = Appointment.query.filter(
                Appointment.room_id == room.id,
                Appointment.start_time >= now,
                Appointment.start_time <= today_end,
                Appointment.status.in_(['scheduled', 'checked-in'])
            ).order_by(Appointment.start_time).all()
            
            room_status.append({
                'id': room.id,
                'name': room.name,
                'is_occupied': current_appointment is not None,
                'current_appointment': {
                    'id': current_appointment.id,
                    'client_name': f"{current_appointment.client.first_name} {current_appointment.client.last_name}",
                    'end_time': current_appointment.end_time.isoformat()
                } if current_appointment else None,
                'upcoming_appointments': [{
                    'id': appt.id,
                    'client_name': f"{appt.client.first_name} {appt.client.last_name}",
                    'start_time': appt.start_time.isoformat(),
                    'end_time': appt.end_time.isoformat()
                } for appt in upcoming_appointments[:3]]  # Limit to next 3 appointments
            })
        
        return jsonify({'success': True, 'rooms': room_status})
    
    except Exception as e:
        logging.error(f"Error getting room status: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

# End of room status routes

# Appointment reschedule route for drag-and-drop functionality
@app.route('/appointments/reschedule', methods=['POST'])
@login_required
def reschedule_appointment():
    """API endpoint to reschedule an appointment via drag-and-drop"""
    try:
        appointment_id = request.form.get('appointment_id')
        room_id = request.form.get('room_id')
        start_time_str = request.form.get('start_time')
        
        if not appointment_id or not room_id or not start_time_str:
            return jsonify({'error': 'Missing required parameters'}), 400
        
        # Get the appointment
        appointment = Appointment.query.get(appointment_id)
        if not appointment:
            return jsonify({'error': 'Appointment not found'}), 404
        
        # Get the room
        room = Room.query.get(room_id)
        if not room:
            return jsonify({'error': 'Room not found'}), 404
        
        # Parse the new start time
        start_time = datetime.strptime(start_time_str, '%Y-%m-%d %H:%M')
        
        # Calculate the duration of the original appointment
        original_duration = (appointment.end_time - appointment.start_time).total_seconds() / 60
        
        # Calculate the new end time
        end_time = start_time + timedelta(minutes=original_duration)
        
        # Check if the room is available for the new time slot
        conflicting_appointments = Appointment.query.filter(
            Appointment.room_id == room_id,
            Appointment.id != appointment_id,  # Exclude the current appointment
            Appointment.status != 'cancelled',
            db.or_(
                # Start time falls within another appointment
                db.and_(
                    Appointment.start_time <= start_time,
                    Appointment.end_time > start_time
                ),
                # End time falls within another appointment
                db.and_(
                    Appointment.start_time < end_time,
                    Appointment.end_time >= end_time
                ),
                # Completely encompasses another appointment
                db.and_(
                    Appointment.start_time >= start_time,
                    Appointment.end_time <= end_time
                )
            )
        ).all()
        
        if conflicting_appointments:
            return jsonify({'error': 'The selected time slot conflicts with an existing appointment'}), 400
        
        # For group bookings, check room capacity
        if appointment.is_group_booking and appointment.seats_booked:
            if room.capacity < appointment.seats_booked:
                return jsonify({'error': f'This room only has capacity for {room.capacity} people, but the appointment requires {appointment.seats_booked} seats'}), 400
        
        # Update the appointment
        appointment.room_id = room_id
        appointment.start_time = start_time
        appointment.end_time = end_time
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Appointment rescheduled successfully',
            'appointment': {
                'id': appointment.id,
                'client': f"{appointment.client.first_name} {appointment.client.last_name}" if appointment.client else "No client",
                'start_time': appointment.start_time.strftime('%Y-%m-%d %H:%M'),
                'end_time': appointment.end_time.strftime('%Y-%m-%d %H:%M'),
                'room': room.name
            }
        })
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# Route to add setup/cleanup blocks
@app.route('/appointments/add-setup-cleanup', methods=['POST'])
@login_required
def add_setup_cleanup():
    """Add setup and cleanup blocks for an appointment"""
    try:
        room_id = request.form.get('room_id')
        time_slot_str = request.form.get('time_slot')
        setup_duration = int(request.form.get('setup_duration', 10))
        cleanup_duration = int(request.form.get('cleanup_duration', 10))
        add_setup = request.form.get('add_setup') == 'true'
        add_cleanup = request.form.get('add_cleanup') == 'true'
        hide_from_invoice = request.form.get('hide_from_invoice') == 'true'
        
        if not room_id or not time_slot_str:
            return jsonify({'error': 'Missing required parameters'}), 400
        
        # Parse the appointment time
        appointment_time = datetime.strptime(time_slot_str, '%Y-%m-%d %H:%M')
        
        # Calculate setup and cleanup times
        setup_start_time = appointment_time - timedelta(minutes=setup_duration) if add_setup else None
        cleanup_end_time = appointment_time + timedelta(minutes=30 + cleanup_duration) if add_cleanup else None
        
        # Assume the main appointment is 30 minutes (standard appointment duration)
        main_appointment = Appointment()
        main_appointment.start_time = appointment_time
        main_appointment.end_time = appointment_time + timedelta(minutes=30)
        main_appointment.room_id = room_id
        main_appointment.notes = "Created via scheduler right-click"
        main_appointment.status = "scheduled"
        
        db.session.add(main_appointment)
        
        setup_block = None
        cleanup_block = None
        
        # Add setup block if requested
        if add_setup:
            # Check for conflicts
            conflicts = Appointment.query.filter(
                Appointment.room_id == room_id,
                Appointment.status != 'cancelled',
                Appointment.start_time < appointment_time,
                Appointment.end_time > setup_start_time
            ).all()
            
            if not conflicts:
                setup_block = Appointment()
                setup_block.start_time = setup_start_time
                setup_block.end_time = appointment_time
                setup_block.room_id = room_id
                setup_block.status = "scheduled"
                setup_block.notes = "Room Setup"
                setup_block.is_setup_block = True
                setup_block.exclude_from_invoice = hide_from_invoice
                setup_block.parent_appointment_id = main_appointment.id
                
                db.session.add(setup_block)
        
        # Add cleanup block if requested
        if add_cleanup:
            main_end_time = main_appointment.end_time
            cleanup_start_time = main_end_time
            
            # Check for conflicts
            conflicts = Appointment.query.filter(
                Appointment.room_id == room_id,
                Appointment.status != 'cancelled',
                Appointment.start_time < cleanup_end_time,
                Appointment.end_time > cleanup_start_time
            ).all()
            
            if not conflicts:
                cleanup_block = Appointment()
                cleanup_block.start_time = cleanup_start_time
                cleanup_block.end_time = cleanup_end_time
                cleanup_block.room_id = room_id
                cleanup_block.status = "scheduled"
                cleanup_block.notes = "Room Cleanup"
                cleanup_block.is_cleanup_block = True
                cleanup_block.exclude_from_invoice = hide_from_invoice
                cleanup_block.parent_appointment_id = main_appointment.id
                
                db.session.add(cleanup_block)
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Setup/cleanup blocks added successfully',
            'main_appointment': {
                'id': main_appointment.id,
                'start_time': main_appointment.start_time.strftime('%Y-%m-%d %H:%M'),
                'end_time': main_appointment.end_time.strftime('%Y-%m-%d %H:%M')
            },
            'setup_block': None if not setup_block else {
                'id': setup_block.id,
                'start_time': setup_block.start_time.strftime('%Y-%m-%d %H:%M'),
                'end_time': setup_block.end_time.strftime('%Y-%m-%d %H:%M')
            },
            'cleanup_block': None if not cleanup_block else {
                'id': cleanup_block.id,
                'start_time': cleanup_block.start_time.strftime('%Y-%m-%d %H:%M'),
                'end_time': cleanup_block.end_time.strftime('%Y-%m-%d %H:%M')
            }
        })
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# Route to block time slots via right-click context menu
@app.route('/appointments/block-time', methods=['POST'])
@login_required
def block_time_slot():
    """Create a blocked time slot (appointment without client)"""
    try:
        room_id = request.form.get('room_id')
        start_time_str = request.form.get('start_time')
        duration = int(request.form.get('duration', 30))  # Default to 30 min
        
        if not room_id or not start_time_str:
            return jsonify({'error': 'Missing required parameters'}), 400
        
        # Parse the start time
        start_time = datetime.strptime(start_time_str, '%Y-%m-%d %H:%M')
        end_time = start_time + timedelta(minutes=duration)
        
        # Check if the room is available for the time slot
        conflicts = Appointment.query.filter(
            Appointment.room_id == room_id,
            Appointment.status != 'cancelled',
            db.or_(
                # Start time falls within another appointment
                db.and_(
                    Appointment.start_time <= start_time,
                    Appointment.end_time > start_time
                ),
                # End time falls within another appointment
                db.and_(
                    Appointment.start_time < end_time,
                    Appointment.end_time >= end_time
                ),
                # Completely encompasses another appointment
                db.and_(
                    Appointment.start_time >= start_time,
                    Appointment.end_time <= end_time
                )
            )
        ).all()
        
        if conflicts:
            return jsonify({'error': 'The selected time slot conflicts with an existing appointment'}), 400
        
        # Create a blocked time appointment (no client)
        appointment = Appointment()
        appointment.room_id = room_id
        appointment.start_time = start_time
        appointment.end_time = end_time
        appointment.status = 'blocked'
        appointment.notes = 'Time blocked via scheduler'
        appointment.created_by = current_user.id
        
        db.session.add(appointment)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Time slot blocked successfully',
            'appointment': {
                'id': appointment.id,
                'start_time': appointment.start_time.strftime('%Y-%m-%d %H:%M'),
                'end_time': appointment.end_time.strftime('%Y-%m-%d %H:%M'),
                'room_id': appointment.room_id
            }
        })
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# Appointment reminder routes
@app.route('/appointments/send-reminders', methods=['POST'])
@login_required
def send_reminders_route():
    """Manually trigger sending of appointment reminders"""
    try:
        from appointment_reminders import send_reminders
        
        # Get days ahead from request or use default (1 day)
        data = request.json or {}
        days_ahead = data.get('days_ahead', 1)
        
        # Send reminders and get results
        results = send_reminders(days_ahead=days_ahead)
        
        return jsonify({
            'success': True,
            'message': f"Sent {results['sent']} reminders, {results['failed']} failed.",
            'details': results
        })
    
    except Exception as e:
        app.logger.error(f"Error sending reminders: {str(e)}")
        return jsonify({
            'success': False,
            'error': f"Error sending reminders: {str(e)}"
        }), 500

@app.route('/appointments/reminder-log', methods=['GET'])
@login_required
def get_reminder_log():
    """Get the appointment reminder log"""
    try:
        date_range = request.args.get('date_range', 'week')
        status = request.args.get('status', 'all')
        
        # Calculate date range for query
        today = datetime.now().date()
        end_date = datetime.combine(today, datetime.max.time())
        
        if date_range == 'today':
            start_date = datetime.combine(today, datetime.min.time())
        elif date_range == 'yesterday':
            yesterday = today - timedelta(days=1)
            start_date = datetime.combine(yesterday, datetime.min.time())
            end_date = datetime.combine(yesterday, datetime.max.time())
        elif date_range == 'week':
            start_date = datetime.combine(today - timedelta(days=7), datetime.min.time())
        elif date_range == 'month':
            start_date = datetime.combine(today - timedelta(days=30), datetime.min.time())
        else:  # 'all'
            start_date = datetime(2000, 1, 1)  # Far past date
        
        # Query for reminders
        query = db.session.query(
            Appointment,
            Client,
            Service
        ).join(
            Client, Appointment.client_id == Client.id
        ).outerjoin(
            AppointmentService, Appointment.id == AppointmentService.appointment_id
        ).outerjoin(
            Service, AppointmentService.service_id == Service.id
        ).filter(
            Appointment.reminder_sent == True,
            Appointment.reminder_sent_at.between(start_date, end_date)
        )
        
        # Filter by status if specified
        if status == 'sent':
            query = query.filter(Appointment.reminder_status == 'sent')
        elif status == 'failed':
            query = query.filter(Appointment.reminder_status == 'failed')
        
        results = query.order_by(Appointment.reminder_sent_at.desc()).all()
        
        # Format the results
        reminders = []
        for appointment, client, service in results:
            reminders.append({
                'appointment_id': appointment.id,
                'sent_at': appointment.reminder_sent_at.isoformat() if appointment.reminder_sent_at else None,
                'client_name': f"{client.first_name} {client.last_name}",
                'appointment_date': appointment.start_time.isoformat(),
                'service_name': service.name if service else "General Appointment",
                'status': appointment.reminder_status or 'sent'
            })
        
        return jsonify({
            'success': True,
            'reminders': reminders
        })
    
    except Exception as e:
        app.logger.error(f"Error getting reminder log: {str(e)}")
        return jsonify({
            'success': False,
            'error': f"Error getting reminder log: {str(e)}"
        }), 500

@app.route('/appointments/reminder-log/export', methods=['GET'])
@login_required
def export_reminder_log():
    """Export the appointment reminder log as CSV"""
    try:
        date_range = request.args.get('date_range', 'week')
        status = request.args.get('status', 'all')
        
        # Calculate date range for query (same as get_reminder_log)
        today = datetime.now().date()
        end_date = datetime.combine(today, datetime.max.time())
        
        if date_range == 'today':
            start_date = datetime.combine(today, datetime.min.time())
        elif date_range == 'yesterday':
            yesterday = today - timedelta(days=1)
            start_date = datetime.combine(yesterday, datetime.min.time())
            end_date = datetime.combine(yesterday, datetime.max.time())
        elif date_range == 'week':
            start_date = datetime.combine(today - timedelta(days=7), datetime.min.time())
        elif date_range == 'month':
            start_date = datetime.combine(today - timedelta(days=30), datetime.min.time())
        else:  # 'all'
            start_date = datetime(2000, 1, 1)  # Far past date
        
        # Query for reminders (same as get_reminder_log)
        query = db.session.query(
            Appointment,
            Client,
            Service
        ).join(
            Client, Appointment.client_id == Client.id
        ).outerjoin(
            AppointmentService, Appointment.id == AppointmentService.appointment_id
        ).outerjoin(
            Service, AppointmentService.service_id == Service.id
        ).filter(
            Appointment.reminder_sent == True,
            Appointment.reminder_sent_at.between(start_date, end_date)
        )
        
        # Filter by status if specified
        if status == 'sent':
            query = query.filter(Appointment.reminder_status == 'sent')
        elif status == 'failed':
            query = query.filter(Appointment.reminder_status == 'failed')
        
        results = query.order_by(Appointment.reminder_sent_at.desc()).all()
        
        # Generate CSV data
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow(['Sent Date', 'Client Name', 'Email', 'Appointment Date', 'Service', 'Status'])
        
        # Write data rows
        for appointment, client, service in results:
            writer.writerow([
                appointment.reminder_sent_at.strftime('%Y-%m-%d %H:%M:%S') if appointment.reminder_sent_at else 'N/A',
                f"{client.first_name} {client.last_name}",
                client.email,
                appointment.start_time.strftime('%Y-%m-%d %H:%M:%S'),
                service.name if service else "General Appointment",
                appointment.reminder_status or 'sent'
            ])
        
        # Create response
        response = make_response(output.getvalue())
        response.headers["Content-Disposition"] = f"attachment; filename=reminder_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        response.headers["Content-type"] = "text/csv"
        
        return response
    
    except Exception as e:
        app.logger.error(f"Error exporting reminder log: {str(e)}")
        return jsonify({
            'success': False,
            'error': f"Error exporting reminder log: {str(e)}"
        }), 500

@app.route('/appointments/<int:appointment_id>/resend-reminder', methods=['POST'])
@login_required
def resend_appointment_reminder(appointment_id):
    """Resend a reminder for a specific appointment"""
    try:
        from email_integration import send_appointment_reminder
        
        # Get the appointment
        appointment = Appointment.query.get_or_404(appointment_id)
        client = Client.query.get_or_404(appointment.client_id)
        
        # Get service information
        appointment_service = AppointmentService.query.filter_by(appointment_id=appointment.id).first()
        if not appointment_service:
            service_name = "General Appointment"
        else:
            service = Service.query.get(appointment_service.service_id)
            service_name = service.name if service else "General Appointment"
        
        # Send the reminder
        client_name = f"{client.first_name} {client.last_name}"
        success = send_appointment_reminder(
            to_email=client.email,
            client_name=client_name,
            appointment_date=appointment.start_time,
            service_name=service_name
        )
        
        if success:
            # Update appointment reminder status
            appointment.reminder_sent = True
            appointment.reminder_sent_at = datetime.now()
            appointment.reminder_status = 'sent'
            db.session.commit()
            
            message = f"Reminder successfully sent to {client.email}"
            app.logger.info(f"Resent reminder for appointment {appointment_id} to {client.email}")
        else:
            appointment.reminder_status = 'failed'
            db.session.commit()
            
            message = f"Failed to send reminder to {client.email}"
            app.logger.error(f"Failed to resend reminder for appointment {appointment_id} to {client.email}")
        
        return jsonify({
            'success': success,
            'message': message
        })
    
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error resending reminder: {str(e)}")
        return jsonify({
            'success': False,
            'error': f"Error resending reminder: {str(e)}"
        }), 500

@app.route('/appointments/settings/reminder-days', methods=['POST'])
@login_required
def update_reminder_days_setting():
    """Update the default days ahead for reminders"""
    try:
        data = request.json
        days = data.get('days', 1)
        
        # Validate input
        if not isinstance(days, int) or days < 1 or days > 30:
            return jsonify({
                'success': False,
                'error': 'Invalid days value. Must be between 1 and 30.'
            }), 400
        
        # Get the current user
        user = current_user
        
        # Update user preferences
        preferences = user.get_preferences()
        preferences['reminder_days'] = days
        user.set_preferences(preferences)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Reminder days setting updated to {days} day(s)'
        })
    
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error updating reminder days setting: {str(e)}")
        return jsonify({
            'success': False,
            'error': f"Error updating reminder days setting: {str(e)}"
        }), 500

@app.route('/appointments/settings/auto-reminders', methods=['POST'])
@login_required
def update_auto_reminders_setting():
    """Update the auto-reminders setting"""
    try:
        data = request.json
        enabled = data.get('enabled', True)
        
        # Validate input
        if not isinstance(enabled, bool):
            return jsonify({
                'success': False,
                'error': 'Invalid value. Must be true or false.'
            }), 400
        
        # Get the current user
        user = current_user
        
        # Update user preferences
        preferences = user.get_preferences()
        preferences['auto_reminders'] = enabled
        user.set_preferences(preferences)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Auto-reminders setting updated to {enabled}'
        })
    
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error updating auto-reminders setting: {str(e)}")
        return jsonify({
            'success': False,
            'error': f"Error updating auto-reminders setting: {str(e)}"
        }), 500


@app.route('/businesses')
@login_required
def businesses():
    """Display a list of all businesses"""
    # Get query parameters for searching and filtering
    search = request.args.get('search', '')
    business_type = request.args.get('business_type', 'all')
    sort = request.args.get('sort', 'name')
    
    # Base query
    query = Business.query
    
    # Apply search filter if provided
    if search:
        query = query.filter(
            (Business.name.ilike(f'%{search}%')) |
            (Business.contact_person.ilike(f'%{search}%')) |
            (Business.email.ilike(f'%{search}%')) |
            (Business.phone.ilike(f'%{search}%'))
        )
    
    # Apply business type filter if provided
    if business_type != 'all':
        query = query.filter(Business.business_type == business_type)
    
    # Apply sorting
    if sort == 'name':
        query = query.order_by(Business.name.asc())
    elif sort == 'name_desc':
        query = query.order_by(Business.name.desc())
    elif sort == 'created_at':
        query = query.order_by(Business.created_at.asc())
    elif sort == 'created_at_desc':
        query = query.order_by(Business.created_at.desc())
    
    # Execute query and get businesses
    businesses = query.all()
    
    # Get business counts for statistics
    business_count = Business.query.count()
    corporate_count = Business.query.filter_by(business_type='corporate').count()
    nonprofit_count = Business.query.filter_by(business_type='nonprofit').count()
    other_count = Business.query.filter(
        (Business.business_type.is_(None)) | 
        (Business.business_type == '') |
        (Business.business_type == 'other')
    ).count()
    
    return render_template(
        'businesses.html',
        businesses=businesses,
        business_count=business_count,
        corporate_count=corporate_count,
        nonprofit_count=nonprofit_count,
        other_count=other_count
    )
    
@app.route('/business/<int:business_id>')
@login_required
def business_detail(business_id):
    """Display detailed view of a business"""
    business = Business.query.get_or_404(business_id)
    
    # Get all pets associated with this business
    pets = Pet.query.filter_by(business_id=business_id).all()
    
    # Get appointment history
    appointments = Appointment.query.filter_by(business_id=business_id).order_by(Appointment.start_time.desc()).all()
    
    # Get transaction history if applicable
    transactions = Transaction.query.filter_by(business_id=business_id).order_by(Transaction.created_at.desc()).all()
    
    return render_template(
        'business_detail.html',
        business=business,
        pets=pets,
        appointments=appointments,
        transactions=transactions
    )

@app.route('/business/<int:business_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_business(business_id):
    """Edit a business profile"""
    business = Business.query.get_or_404(business_id)
    
    if request.method == 'POST':
        try:
            # Update business details
            business.name = request.form.get('name')
            business.contact_person = request.form.get('contact_person')
            business.email = request.form.get('email')
            business.phone = request.form.get('phone')
            business.address = request.form.get('address')
            business.city = request.form.get('city')
            business.state = request.form.get('state')
            business.zip_code = request.form.get('zip_code')
            business.business_type = request.form.get('business_type')
            business.notes = request.form.get('notes')
            
            db.session.commit()
            flash('Business profile updated successfully!', 'success')
            return redirect(url_for('business_detail', business_id=business_id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating business profile: {str(e)}', 'error')
    
    return render_template('edit_business.html', business=business)
