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
    with app.app_context():
        # Get some existing clients and businesses
        clients = Client.query.all()
        businesses = Business.query.all()
        
        if not clients:
            print("No clients found. Please add some clients first.")
            return
            
        # Create pets for clients
        if clients:
            # Pet 1: Dog with up-to-date vaccinations
            max_pet = Pet(
                name="Max",
                species="Dog",
                breed="Golden Retriever",
                age=5,
                weight=32.4,
                color="Golden",
                microchip_id="98765432198",
                is_spayed_neutered=True,
                special_needs="Allergic to chicken",
                client_id=clients[0].id,
                vaccination_status="unknown",
                emergency_contact="Jane Smith: 555-1234",
                notes="Friendly with other animals"
            )
            db.session.add(max_pet)
            db.session.flush()  # Get ID for the pet
            
            # Add vaccination records for Max
            rabies_vacc = PetVaccination(
                pet_id=max_pet.id,
                type="Rabies",
                date_administered=datetime.now() - timedelta(days=90),
                expiry_date=datetime.now() + timedelta(days=640),
                administered_by="Dr. Johnson, Happy Paws Clinic",
                certificate_number="R-12345-ABC",
                notes="3-year vaccination"
            )
            db.session.add(rabies_vacc)
            
            distemper_vacc = PetVaccination(
                pet_id=max_pet.id,
                type="Distemper",
                date_administered=datetime.now() - timedelta(days=180),
                expiry_date=datetime.now() + timedelta(days=185),
                administered_by="Dr. Johnson, Happy Paws Clinic",
                certificate_number="D-67890-DEF"
            )
            db.session.add(distemper_vacc)
            
            # Pet 2: Cat with expired vaccinations
            bella_pet = Pet(
                name="Bella",
                species="Cat",
                breed="Siamese",
                age=7,
                weight=4.5,
                color="Cream with dark points",
                microchip_id="12345678987",
                is_spayed_neutered=True,
                client_id=clients[1].id if len(clients) > 1 else clients[0].id,
                vaccination_status="unknown",
                notes="Very vocal, especially at feeding time"
            )
            db.session.add(bella_pet)
            db.session.flush()
            
            # Add expired vaccination records for Bella
            rabies_vacc = PetVaccination(
                pet_id=bella_pet.id,
                type="Rabies",
                date_administered=datetime.now() - timedelta(days=400),
                expiry_date=datetime.now() - timedelta(days=35),
                administered_by="Dr. Patel, Feline Friends Clinic",
                certificate_number="RF-55555"
            )
            db.session.add(rabies_vacc)
            
            fvrcp_vacc = PetVaccination(
                pet_id=bella_pet.id,
                type="FVRCP",
                date_administered=datetime.now() - timedelta(days=400),
                expiry_date=datetime.now() - timedelta(days=40),
                administered_by="Dr. Patel, Feline Friends Clinic"
            )
            db.session.add(fvrcp_vacc)
        
        # Create pets for businesses if any exist
        if businesses:
            # Pet 3: Therapy dog for a business
            buddy_pet = Pet(
                name="Buddy",
                species="Dog",
                breed="Labrador",
                age=3,
                weight=29.8,
                color="Black",
                microchip_id="ABC123456789",
                is_spayed_neutered=True,
                special_needs="Certified therapy dog",
                business_id=businesses[0].id,
                vaccination_status="unknown",
                notes="Trained for anxiety relief and emotional support",
                light_system_history=f"[{(datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d %H:%M')}]\nInitial assessment: Responds well to blue light therapy. Used for 15 minutes at low intensity.\n\n[{(datetime.now() - timedelta(days=15)).strftime('%Y-%m-%d %H:%M')}]\nSecond session: Increased to medium intensity for 20 minutes. Very calm during session.",
                last_treatment_date=datetime.now() - timedelta(days=15)
            )
            db.session.add(buddy_pet)
            db.session.flush()
            
            # Add vaccination records for Buddy
            rabies_vacc = PetVaccination(
                pet_id=buddy_pet.id,
                type="Rabies",
                date_administered=datetime.now() - timedelta(days=60),
                expiry_date=datetime.now() + timedelta(days=1035), # 3 years - 60 days
                administered_by="Dr. Wilson, Therapy Pet Clinic",
                certificate_number="TR-987654",
                notes="3-year vaccination required for therapy certification"
            )
            db.session.add(rabies_vacc)
            
            bordetella_vacc = PetVaccination(
                pet_id=buddy_pet.id,
                type="Bordetella",
                date_administered=datetime.now() - timedelta(days=60),
                expiry_date=datetime.now() + timedelta(days=305),
                administered_by="Dr. Wilson, Therapy Pet Clinic",
                certificate_number="TB-123456"
            )
            db.session.add(bordetella_vacc)
            
            # Pet 4: Pet without vaccinations
            oliver_pet = Pet(
                name="Oliver",
                species="Cat",
                breed="Maine Coon",
                age=2,
                weight=6.8,
                color="Brown Tabby",
                is_spayed_neutered=False,
                business_id=businesses[0].id,
                vaccination_status="unknown",
                notes="Recently adopted from shelter, needs vaccination assessment"
            )
            db.session.add(oliver_pet)
        
        # Commit the changes
        db.session.commit()
        
        # Update vaccination status for all pets
        pets = Pet.query.all()
        for pet in pets:
            update_vaccination_status(pet)
        db.session.commit()
        
        print(f"Created {len(pets)} test pets with vaccination records.")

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

if __name__ == "__main__":
    create_test_pets()