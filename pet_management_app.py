"""
Standalone Pet Management Application
This creates a simple Flask application for pet management
"""
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, Blueprint
from flask_login import LoginManager, login_required, current_user
import os
import logging
from datetime import datetime, timedelta
from sqlalchemy import func, or_, and_

from app import db
from models import Pet, PetVaccination, Client, Business, Appointment, User

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create a Flask application
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "pet_management_secret_key")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}
db.init_app(app)

# Configure login manager
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route('/')
def index():
    return redirect(url_for('pets_list'))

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
            or_(
                Pet.name.ilike(f'%{search}%'),
                Pet.species.ilike(f'%{search}%'),
                Pet.breed.ilike(f'%{search}%')
            )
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
    
    # Update vaccination status for all pets
    for pet in pets:
        update_vaccination_status(pet)
    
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
    update_vaccination_status(pet)
    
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
            'url': url_for('client_detail', client_id=pet.client_id)
        }
    elif pet.business_id:
        owner = {
            'type': 'business',
            'data': pet.business,
            'name': pet.business.name,
            'url': url_for('business_detail', business_id=pet.business_id)
        }
    
    return render_template(
        'pets/detail.html',
        pet=pet,
        vaccinations=vaccinations,
        appointments=appointments,
        owner=owner,
        now=datetime.now()
    )

@app.route('/pets/new', methods=['GET', 'POST'])
@login_required
def pet_new():
    """Create a new pet record"""
    if request.method == 'POST':
        try:
            # Get form data
            name = request.form.get('name')
            species = request.form.get('species')
            breed = request.form.get('breed')
            age = request.form.get('age')
            weight = request.form.get('weight')
            color = request.form.get('color')
            microchip_id = request.form.get('microchip_id')
            is_spayed_neutered = 'is_spayed_neutered' in request.form
            special_needs = request.form.get('special_needs')
            emergency_contact = request.form.get('emergency_contact')
            notes = request.form.get('notes')
            
            # Get owner information
            owner_type = request.form.get('owner_type')
            client_id = request.form.get('client_id') if owner_type == 'client' else None
            business_id = request.form.get('business_id') if owner_type == 'business' else None
            
            if client_id == '':
                client_id = None
            if business_id == '':
                business_id = None
                
            if client_id:
                client_id = int(client_id)
            if business_id:
                business_id = int(business_id)
            
            # Convert age and weight to correct types
            if age and age.strip():
                age = int(age)
            else:
                age = None
                
            if weight and weight.strip():
                weight = float(weight)
            else:
                weight = None
            
            # Create new pet
            pet = Pet()
            pet.name = name
            pet.species = species
            pet.breed = breed
            pet.age = age
            pet.weight = weight
            pet.color = color
            pet.microchip_id = microchip_id
            pet.is_spayed_neutered = is_spayed_neutered
            pet.special_needs = special_needs
            pet.emergency_contact = emergency_contact
            pet.notes = notes
            pet.client_id = client_id
            pet.business_id = business_id
            pet.vaccination_status = 'unknown'
            
            # Handle photo upload
            photo_file = request.files.get('photo')
            if photo_file and photo_file.filename:
                # Generate a unique filename
                filename = f"pet_{int(datetime.now().timestamp())}_{photo_file.filename}"
                filepath = os.path.join('static/uploads/pets', filename)
                
                # Ensure directory exists
                os.makedirs(os.path.dirname(filepath), exist_ok=True)
                
                # Save the file
                photo_file.save(filepath)
                
                # Save URL to database
                pet.photo_url = '/' + filepath
            
            db.session.add(pet)
            db.session.commit()
            
            flash(f'Pet "{name}" has been added successfully!', 'success')
            return redirect(url_for('pet_detail', pet_id=pet.id))
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error creating pet: {e}")
            flash(f'Error creating pet: {str(e)}', 'danger')
    
    # GET request - show the form
    clients = Client.query.order_by(Client.last_name, Client.first_name).all()
    businesses = Business.query.order_by(Business.name).all()
    
    # Pre-selected client/business from query parameters
    selected_client = request.args.get('client_id')
    selected_business = request.args.get('business_id')
    
    return render_template(
        'pets/new.html',
        clients=clients,
        businesses=businesses,
        selected_client=selected_client,
        selected_business=selected_business
    )

@app.route('/pets/<int:pet_id>/edit', methods=['GET', 'POST'])
@login_required
def pet_edit(pet_id):
    """Edit a pet record"""
    pet = Pet.query.get_or_404(pet_id)
    
    if request.method == 'POST':
        try:
            # Update pet with form data
            pet.name = request.form.get('name')
            pet.species = request.form.get('species')
            pet.breed = request.form.get('breed')
            
            # Handle age
            age = request.form.get('age')
            if age and age.strip():
                pet.age = int(age)
            else:
                pet.age = None
            
            # Handle weight
            weight = request.form.get('weight')
            if weight and weight.strip():
                pet.weight = float(weight)
            else:
                pet.weight = None
            
            pet.color = request.form.get('color')
            pet.microchip_id = request.form.get('microchip_id')
            pet.is_spayed_neutered = 'is_spayed_neutered' in request.form
            pet.special_needs = request.form.get('special_needs')
            pet.emergency_contact = request.form.get('emergency_contact')
            pet.notes = request.form.get('notes')
            
            # Handle owner change
            owner_type = request.form.get('owner_type')
            if owner_type == 'client':
                client_id = request.form.get('client_id')
                if client_id and client_id.strip():
                    pet.client_id = int(client_id)
                    pet.business_id = None
                else:
                    pet.client_id = None
            elif owner_type == 'business':
                business_id = request.form.get('business_id')
                if business_id and business_id.strip():
                    pet.business_id = int(business_id)
                    pet.client_id = None
                else:
                    pet.business_id = None
            
            # Handle photo upload
            photo_file = request.files.get('photo')
            if photo_file and photo_file.filename:
                # Generate a unique filename
                filename = f"pet_{int(datetime.now().timestamp())}_{photo_file.filename}"
                filepath = os.path.join('static/uploads/pets', filename)
                
                # Ensure directory exists
                os.makedirs(os.path.dirname(filepath), exist_ok=True)
                
                # Save the file
                photo_file.save(filepath)
                
                # Save URL to database
                pet.photo_url = '/' + filepath
            
            # Handle light system treatment notes
            light_system_notes = request.form.get('light_system_notes')
            if light_system_notes:
                if pet.light_system_history:
                    pet.light_system_history += f"\n\n[{datetime.now().strftime('%Y-%m-%d %H:%M')}]\n{light_system_notes}"
                else:
                    pet.light_system_history = f"[{datetime.now().strftime('%Y-%m-%d %H:%M')}]\n{light_system_notes}"
                
                # Update last treatment date
                pet.last_treatment_date = datetime.now()
            
            db.session.commit()
            
            flash(f'Pet "{pet.name}" has been updated successfully!', 'success')
            return redirect(url_for('pet_detail', pet_id=pet.id))
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error updating pet: {e}")
            flash(f'Error updating pet: {str(e)}', 'danger')
    
    # GET request - show the form
    clients = Client.query.order_by(Client.last_name, Client.first_name).all()
    businesses = Business.query.order_by(Business.name).all()
    
    # Determine current owner type
    owner_type = 'none'
    if pet.client_id:
        owner_type = 'client'
    elif pet.business_id:
        owner_type = 'business'
    
    return render_template(
        'pets/edit.html',
        pet=pet,
        clients=clients,
        businesses=businesses,
        owner_type=owner_type
    )

@app.route('/pets/<int:pet_id>/delete', methods=['POST'])
@login_required
def pet_delete(pet_id):
    """Delete a pet record"""
    pet = Pet.query.get_or_404(pet_id)
    
    try:
        # Store pet name for flash message
        pet_name = pet.name
        
        # Delete the pet (will cascade delete vaccinations)
        db.session.delete(pet)
        db.session.commit()
        
        flash(f'Pet "{pet_name}" has been deleted.', 'success')
        return redirect(url_for('pets_list'))
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting pet: {e}")
        flash(f'Error deleting pet: {str(e)}', 'danger')
        return redirect(url_for('pet_detail', pet_id=pet_id))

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
            update_vaccination_status(pet)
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

@app.route('/pets/vaccinations/<int:vaccination_id>/edit', methods=['GET', 'POST'])
@login_required
def vaccination_edit(vaccination_id):
    """Edit a vaccination record"""
    vaccination = PetVaccination.query.get_or_404(vaccination_id)
    pet = Pet.query.get(vaccination.pet_id)
    
    if request.method == 'POST':
        try:
            # Update vaccination with form data
            vaccination.type = request.form.get('type')
            vaccination.date_administered = datetime.fromisoformat(request.form.get('date_administered'))
            vaccination.expiry_date = datetime.fromisoformat(request.form.get('expiry_date'))
            vaccination.administered_by = request.form.get('administered_by')
            vaccination.certificate_number = request.form.get('certificate_number')
            vaccination.notes = request.form.get('notes')
            
            db.session.commit()
            
            # Update pet's vaccination status
            update_vaccination_status(pet)
            db.session.commit()
            
            flash('Vaccination record updated successfully!', 'success')
            return redirect(url_for('pet_detail', pet_id=pet.id))
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Error updating vaccination: {e}")
            flash(f'Error updating vaccination: {str(e)}', 'danger')
    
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
        'pets/vaccination_edit.html',
        vaccination=vaccination,
        pet=pet,
        vaccination_types=vaccination_types
    )

@app.route('/pets/vaccinations/<int:vaccination_id>/delete', methods=['POST'])
@login_required
def vaccination_delete(vaccination_id):
    """Delete a vaccination record"""
    vaccination = PetVaccination.query.get_or_404(vaccination_id)
    pet_id = vaccination.pet_id
    pet = Pet.query.get(pet_id)
    
    try:
        # Delete the vaccination
        db.session.delete(vaccination)
        db.session.commit()
        
        # Update pet's vaccination status
        update_vaccination_status(pet)
        db.session.commit()
        
        flash('Vaccination record deleted successfully.', 'success')
        return redirect(url_for('pet_detail', pet_id=pet_id))
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting vaccination: {e}")
        flash(f'Error deleting vaccination: {str(e)}', 'danger')
        return redirect(url_for('pet_detail', pet_id=pet_id))

# Helper routes (simplified versions of the main app routes)
@app.route('/clients/<int:client_id>')
@login_required
def client_detail(client_id):
    client = Client.query.get_or_404(client_id)
    return render_template('client_detail.html', client=client)

@app.route('/businesses/<int:business_id>')
@login_required
def business_detail(business_id):
    business = Business.query.get_or_404(business_id)
    return render_template('business_detail.html', business=business)

# Helper functions
def update_vaccination_status(pet):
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

# For local testing
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)