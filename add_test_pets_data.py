"""
Script to add test pet records to the database
This includes:
1. Pets with various owners (clients and businesses)
2. Different vaccination status records
3. Sample vaccination history
"""
from datetime import datetime, timedelta
from app import app, db
from models import Pet, PetVaccination, Client, Business

def create_test_pets():
    """Create test pets for demonstration purposes"""
    # Make sure we have some clients and businesses
    client1 = Client.query.filter_by(email="jane.smith@example.com").first()
    if not client1:
        client1 = Client(
            first_name="Jane",
            last_name="Smith",
            email="jane.smith@example.com",
            phone="555-123-4567",
            address="123 Main St",
            city="Anytown",
            state="CA",
            zip_code="12345"
        )
        db.session.add(client1)
    
    client2 = Client.query.filter_by(email="john.doe@example.com").first()
    if not client2:
        client2 = Client(
            first_name="John",
            last_name="Doe",
            email="john.doe@example.com",
            phone="555-987-6543",
            address="456 Oak Ave",
            city="Somewhere",
            state="NY",
            zip_code="67890"
        )
        db.session.add(client2)
    
    business1 = Business.query.filter_by(name="Happy Paws Rescue").first()
    if not business1:
        business1 = Business(
            name="Happy Paws Rescue",
            contact_person="Sarah Johnson",
            email="info@happypawsrescue.org",
            phone="555-222-3333",
            business_type="Animal Rescue"
        )
        db.session.add(business1)
    
    db.session.commit()
    
    # Create pets
    # Pet 1 - Client-owned dog with up-to-date vaccinations
    pet1 = Pet.query.filter_by(name="Buddy", client_id=client1.id).first()
    if not pet1:
        pet1 = Pet()
        pet1.name = "Buddy"
        pet1.species = "Dog"
        pet1.breed = "Golden Retriever"
        pet1.age = 3
        pet1.weight = 68.5
        pet1.color = "Golden"
        pet1.microchip_id = "123456789012345"
        pet1.is_spayed_neutered = True
        pet1.client_id = client1.id
        pet1.special_needs = "Allergic to chicken"
        pet1.emergency_contact = "Jane Smith: 555-123-4567"
        pet1.notes = "Loves to fetch. Very friendly with other dogs."
        pet1.vaccination_status = "unknown"  # Will be updated
        
        db.session.add(pet1)
        db.session.commit()
        
        # Add vaccinations
        rabies = PetVaccination()
        rabies.pet_id = pet1.id
        rabies.type = "Rabies"
        rabies.date_administered = datetime.now() - timedelta(days=180)
        rabies.expiry_date = datetime.now() + timedelta(days=185)
        rabies.administered_by = "Anytown Vet Clinic"
        rabies.certificate_number = "RAB-12345"
        db.session.add(rabies)
        
        distemper = PetVaccination()
        distemper.pet_id = pet1.id
        distemper.type = "Distemper"
        distemper.date_administered = datetime.now() - timedelta(days=90)
        distemper.expiry_date = datetime.now() + timedelta(days=275)
        distemper.administered_by = "Anytown Vet Clinic"
        distemper.certificate_number = "DIST-67890"
        db.session.add(distemper)
        
        db.session.commit()
    
    # Pet 2 - Client-owned cat with expired vaccinations
    pet2 = Pet.query.filter_by(name="Whiskers", client_id=client2.id).first()
    if not pet2:
        pet2 = Pet()
        pet2.name = "Whiskers"
        pet2.species = "Cat"
        pet2.breed = "Siamese"
        pet2.age = 6
        pet2.weight = 9.2
        pet2.color = "Seal Point"
        pet2.is_spayed_neutered = True
        pet2.client_id = client2.id
        pet2.notes = "Shy with strangers. Likes to hide under furniture."
        pet2.vaccination_status = "unknown"  # Will be updated
        
        db.session.add(pet2)
        db.session.commit()
        
        # Add vaccinations (expired)
        rabies = PetVaccination()
        rabies.pet_id = pet2.id
        rabies.type = "Rabies"
        rabies.date_administered = datetime.now() - timedelta(days=400)
        rabies.expiry_date = datetime.now() - timedelta(days=35)
        rabies.administered_by = "Somewhere Animal Hospital"
        rabies.certificate_number = "RAB-54321"
        db.session.add(rabies)
        
        fvrcp = PetVaccination()
        fvrcp.pet_id = pet2.id
        fvrcp.type = "FVRCP"
        fvrcp.date_administered = datetime.now() - timedelta(days=400)
        fvrcp.expiry_date = datetime.now() - timedelta(days=35)
        fvrcp.administered_by = "Somewhere Animal Hospital"
        fvrcp.certificate_number = "FVRCP-11223"
        db.session.add(fvrcp)
        
        db.session.commit()
    
    # Pet 3 - Business-owned dog with no vaccinations
    pet3 = Pet.query.filter_by(name="Max", business_id=business1.id).first()
    if not pet3:
        pet3 = Pet()
        pet3.name = "Max"
        pet3.species = "Dog"
        pet3.breed = "Mixed Breed"
        pet3.age = 1
        pet3.weight = 45.0
        pet3.color = "Brown/White"
        pet3.is_spayed_neutered = False
        pet3.business_id = business1.id
        pet3.special_needs = "Recently rescued, needs socialization"
        pet3.notes = "Very energetic. Good with children."
        pet3.vaccination_status = "unknown"  # Will stay unknown as there are no vaccinations
        
        db.session.add(pet3)
        db.session.commit()
    
    # Pet 4 - Business-owned cat with light system treatment history
    pet4 = Pet.query.filter_by(name="Luna", business_id=business1.id).first()
    if not pet4:
        pet4 = Pet()
        pet4.name = "Luna"
        pet4.species = "Cat"
        pet4.breed = "Maine Coon"
        pet4.age = 4
        pet4.weight = 12.5
        pet4.color = "Gray Tabby"
        pet4.is_spayed_neutered = True
        pet4.business_id = business1.id
        pet4.light_system_history = f"[{(datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d %H:%M')}]\nInitial treatment for anxiety. Responded well to blue spectrum therapy.\n\n[{(datetime.now() - timedelta(days=15)).strftime('%Y-%m-%d %H:%M')}]\nFollow-up session. Significant improvement in calm behavior."
        pet4.last_treatment_date = datetime.now() - timedelta(days=15)
        pet4.notes = "Becomes anxious during thunderstorms."
        pet4.vaccination_status = "unknown"
        
        db.session.add(pet4)
        db.session.commit()
    
    # Update vaccination status for all pets
    for pet in [pet1, pet2, pet3, pet4]:
        update_vaccination_status(pet)
    
    db.session.commit()
    
    print(f"Created test pets: Buddy, Whiskers, Max, and Luna")
    return [pet1, pet2, pet3, pet4]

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

# Execute if run directly
if __name__ == "__main__":
    with app.app_context():
        create_test_pets()