"""
Script to add test data to the database for demonstration purposes.
This includes:
1. Test appointments
2. The Harmony Within program under grants
3. Services imported from aloha-center.org
"""

import os
import sys
from datetime import datetime, timedelta
import random
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add the current directory to the path so we can import our models
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import (
    Client, Service, Room, Appointment, AppointmentService,
    Grant, GrantGoal, ServiceCategory, Package, PackageService
)

def create_test_appointments():
    """Create test appointments for the next two weeks"""
    print("Creating test appointments...")
    
    # Get existing clients, services, and rooms
    clients = Client.query.all()
    services = Service.query.filter_by(is_active=True).all()
    rooms = Room.query.filter_by(is_active=True).all()
    
    if not clients:
        print("No clients found. Please add clients first.")
        return
    
    if not services:
        print("No services found. Please add services first.")
        return
    
    if not rooms:
        print("No rooms found. Please add rooms first.")
        return
    
    # Get the Monday of the current week
    today = datetime.now().date()
    monday = today - timedelta(days=today.weekday())
    
    # Status options
    statuses = ['scheduled', 'checked-in', 'completed', 'cancelled']
    
    # Create appointments for the next 2 weeks
    for day_offset in range(14):  # 2 weeks
        current_date = monday + timedelta(days=day_offset)
        
        # Skip if weekend (Saturday or Sunday)
        if current_date.weekday() >= 5:
            continue
        
        # Create 3-5 appointments for each day
        num_appointments = random.randint(3, 5)
        
        for i in range(num_appointments):
            # Random start time between 9 AM and 4 PM
            start_hour = random.randint(9, 16)
            start_minute = random.choice([0, 30])
            
            start_time = datetime.combine(current_date, datetime.min.time().replace(
                hour=start_hour, minute=start_minute))
            
            # Random client and service
            client = random.choice(clients)
            service = random.choice(services)
            room = random.choice(rooms)
            
            # End time based on service duration
            end_time = start_time + timedelta(minutes=service.duration)
            
            # Status - mostly scheduled, but some other statuses for variety
            if day_offset < 3:  # For the current week's days, more variety
                status = random.choices(
                    statuses, 
                    weights=[0.5, 0.2, 0.2, 0.1]  # 50% scheduled, 20% checked-in, 20% completed, 10% cancelled
                )[0]
            else:
                status = 'scheduled'  # Future appointments are all scheduled
            
            # Create appointment
            appointment = Appointment(
                client_id=client.id,
                room_id=room.id,
                start_time=start_time,
                end_time=end_time,
                status=status,
                notes=f"Test appointment for {client.first_name} {client.last_name}"
            )
            
            db.session.add(appointment)
            db.session.flush()  # Get ID without committing
            
            # Add service to appointment
            appointment_service = AppointmentService(
                appointment_id=appointment.id,
                service_id=service.id,
                price=service.price,
                is_addon=False
            )
            
            db.session.add(appointment_service)
            
            # Occasionally add an additional service
            if random.random() < 0.3:  # 30% chance
                # Pick a different service
                other_services = [s for s in services if s.id != service.id]
                if other_services:
                    addon_service = random.choice(other_services)
                    addon = AppointmentService(
                        appointment_id=appointment.id,
                        service_id=addon_service.id,
                        price=addon_service.price,
                        is_addon=True
                    )
                    db.session.add(addon)
    
    db.session.commit()
    print(f"Created test appointments for the next 2 weeks.")

def create_harmony_within_program():
    """Create the Harmony Within program under grants"""
    print("Creating Harmony Within program...")
    
    # Check if the program already exists
    existing_grant = Grant.query.filter_by(name="Harmony Within").first()
    if existing_grant:
        print("Harmony Within program already exists.")
        return
    
    # Create the grant
    harmony_within = Grant(
        name="Harmony Within",
        description="""The Harmony Within program is designed to bring holistic wellness 
        practices to underserved communities. Through a combination of meditation, energy work, 
        and spiritual guidance, participants develop tools for managing stress, enhancing 
        well-being, and fostering inner peace.""",
        grantor="Community Foundation for Holistic Wellness",
        amount=75000.00,
        start_date=datetime.now().date(),
        end_date=datetime.now().date() + timedelta(days=365),
        status="active"
    )
    
    db.session.add(harmony_within)
    db.session.flush()  # Get ID without committing
    
    # Add goals for the program
    goals = [
        GrantGoal(
            grant_id=harmony_within.id,
            description="Reach 500 participants from underserved communities",
            target=500,
            current_progress=125,
            is_completed=False
        ),
        GrantGoal(
            grant_id=harmony_within.id,
            description="Conduct 50 group meditation workshops",
            target=50,
            current_progress=12,
            is_completed=False
        ),
        GrantGoal(
            grant_id=harmony_within.id,
            description="Train 10 community ambassadors in holistic wellness practices",
            target=10,
            current_progress=3,
            is_completed=False
        )
    ]
    
    for goal in goals:
        db.session.add(goal)
    
    db.session.commit()
    print("Harmony Within program created successfully.")

def import_aloha_services():
    """Import services and packages from aloha-center.org"""
    print("Importing services from aloha-center.org...")
    
    # Create categories if they don't exist
    categories = {
        "Energy Work": "Transformative energy healing modalities",
        "Physical Wellness": "Services focused on physical well-being",
        "Spiritual Growth": "Practices for spiritual development and awareness",
        "Mental Health": "Therapeutic approaches for mental and emotional wellness"
    }
    
    category_ids = {}
    
    for name, desc in categories.items():
        existing = ServiceCategory.query.filter_by(name=name).first()
        if existing:
            category_ids[name] = existing.id
        else:
            new_category = ServiceCategory(
                name=name,
                description=desc
            )
            db.session.add(new_category)
            db.session.flush()
            category_ids[name] = new_category.id
    
    # Services from aloha-center.org
    services = [
        {
            "name": "Light System™ Balancing",
            "description": "A comprehensive energy balancing using the Light System™ techniques to harmonize your body's energy centers.",
            "price": 120.00,
            "duration": 60,
            "category": "Energy Work"
        },
        {
            "name": "Spiritual Coherence Session",
            "description": "Work with a spiritual practitioner to align your energy and achieve greater coherence between mind, body, and spirit.",
            "price": 150.00,
            "duration": 75,
            "category": "Spiritual Growth"
        },
        {
            "name": "Quantum Synchronization Session",
            "description": "Advanced energy work using quantum principles to synchronize your vibrational field.",
            "price": 180.00,
            "duration": 90,
            "category": "Energy Work"
        },
        {
            "name": "Intuitive Guidance Reading",
            "description": "A personalized reading to provide clarity and guidance on your spiritual journey.",
            "price": 95.00,
            "duration": 45,
            "category": "Spiritual Growth"
        },
        {
            "name": "Holistic Wellness Consultation",
            "description": "A comprehensive assessment of your physical, mental, and spiritual well-being with personalized recommendations.",
            "price": 135.00,
            "duration": 60,
            "category": "Physical Wellness"
        },
        {
            "name": "4 Hour Session",
            "description": "An extended transformational session combining multiple healing modalities for deep integration.",
            "price": 400.00,
            "duration": 240,
            "category": "Energy Work"
        },
        {
            "name": "Chakra Balancing",
            "description": "Energy work focused on aligning and harmonizing your seven main chakras.",
            "price": 110.00,
            "duration": 60,
            "category": "Energy Work"
        },
        {
            "name": "Inner Child Healing",
            "description": "Gentle therapeutic work to heal wounds from childhood and integrate fragmented aspects of self.",
            "price": 140.00,
            "duration": 75,
            "category": "Mental Health"
        }
    ]
    
    # Add services
    for service_data in services:
        existing = Service.query.filter_by(name=service_data["name"]).first()
        if not existing:
            new_service = Service(
                name=service_data["name"],
                description=service_data["description"],
                price=service_data["price"],
                duration=service_data["duration"],
                category_id=category_ids[service_data["category"]],
                is_active=True
            )
            db.session.add(new_service)
    
    # Packages from aloha-center.org
    packages = [
        {
            "name": "Spiritual Transformation Package",
            "description": "A series of sessions designed to support deep spiritual transformation and awakening.",
            "price": 499.00,
            "services": ["Light System™ Balancing", "Spiritual Coherence Session", "Quantum Synchronization Session"]
        },
        {
            "name": "Wellness Starter Package",
            "description": "The perfect introduction to holistic wellness practices.",
            "price": 299.00,
            "services": ["Holistic Wellness Consultation", "Chakra Balancing", "Intuitive Guidance Reading"]
        },
        {
            "name": "Advanced Healing Intensive",
            "description": "An intensive healing experience combining our most powerful modalities.",
            "price": 799.00,
            "services": ["4 Hour Session", "Quantum Synchronization Session", "Inner Child Healing"]
        }
    ]
    
    # Add packages
    for package_data in packages:
        existing_package = Package.query.filter_by(name=package_data["name"]).first()
        if not existing_package:
            new_package = Package(
                name=package_data["name"],
                description=package_data["description"],
                price=package_data["price"],
                is_active=True
            )
            db.session.add(new_package)
            db.session.flush()
            
            # Add services to package
            for service_name in package_data["services"]:
                service = Service.query.filter_by(name=service_name).first()
                if service:
                    package_service = PackageService(
                        package_id=new_package.id,
                        service_id=service.id
                    )
                    db.session.add(package_service)
    
    db.session.commit()
    print("Services and packages imported successfully.")

def create_test_clients():
    """Create test clients for appointments"""
    print("Creating test clients...")
    
    # Check if we already have clients
    existing_clients = Client.query.all()
    if existing_clients:
        print(f"Already have {len(existing_clients)} clients in the database.")
        return
    
    # Sample test client data
    test_clients = [
        {
            "first_name": "Emma",
            "last_name": "Johnson",
            "email": "emma.johnson@example.com",
            "phone": "808-555-1001",
            "address": "123 Palm Ave",
            "city": "Honolulu",
            "state": "HI",
            "zip_code": "96815",
            "notes": "Prefers morning appointments"
        },
        {
            "first_name": "Liam",
            "last_name": "Nakamura",
            "email": "liam.n@example.com",
            "phone": "808-555-1002",
            "address": "456 Sunset Blvd",
            "city": "Kailua",
            "state": "HI",
            "zip_code": "96734",
            "notes": "Interested in energy work"
        },
        {
            "first_name": "Olivia",
            "last_name": "Wong",
            "email": "owong@example.com",
            "phone": "808-555-1003",
            "address": "789 Ocean View Dr",
            "city": "Honolulu",
            "state": "HI",
            "zip_code": "96825",
            "notes": "Has gift card"
        },
        {
            "first_name": "Noah",
            "last_name": "Chen",
            "email": "noah.chen@example.com",
            "phone": "808-555-1004",
            "address": "321 Mountain Rd",
            "city": "Kailua",
            "state": "HI",
            "zip_code": "96734",
            "notes": "Referred by Emma Johnson"
        },
        {
            "first_name": "Ava",
            "last_name": "Patel",
            "email": "ava.p@example.com",
            "phone": "808-555-1005",
            "address": "555 Banyan St",
            "city": "Honolulu",
            "state": "HI",
            "zip_code": "96815",
            "notes": "Prefers afternoon appointments"
        },
        {
            "first_name": "James",
            "last_name": "Smith",
            "email": "james.smith@example.com",
            "phone": "808-555-1006",
            "address": "777 Coconut Lane",
            "city": "Kailua",
            "state": "HI", 
            "zip_code": "96734",
            "notes": "Looking for pain management"
        }
    ]
    
    # Add clients to database
    for client_data in test_clients:
        client = Client(**client_data)
        db.session.add(client)
    
    db.session.commit()
    print(f"Created {len(test_clients)} test clients.")

if __name__ == "__main__":
    with app.app_context():
        import_aloha_services()
        create_harmony_within_program()
        create_test_clients()
        create_test_appointments()
        print("Test data creation complete!")