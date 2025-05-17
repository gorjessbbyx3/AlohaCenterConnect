"""
Script to check in Jessica's appointment and prepare POS cart without setup/cleanup blocks
"""

from app import app, db
from models import Client, Appointment, AppointmentService, Service, Transaction, TransactionItem
from datetime import datetime

def check_in_jessica_appointment():
    """Check in Jessica's main appointment and prepare POS cart without setup/cleanup blocks"""
    print("Checking in Jessica's appointment and preparing POS cart...")
    
    # Find Jessica's client record
    jessica = Client.query.filter_by(email="jhoutz@aloha-center.org").first()
    if not jessica:
        print("Error: Jessica Houtz not found as a client.")
        return
    
    # Get the current year
    current_date = datetime.now()
    year = current_date.year
    month = 5  # May
    
    # The main appointment time (May 20th at 12pm for 2 hours)
    main_appointment_time = datetime(year, month, 20, 12, 0, 0)
    
    # Find Jessica's main appointment (not setup or cleanup blocks)
    main_appointment = Appointment.query.filter_by(
        client_id=jessica.id,
        start_time=main_appointment_time
    ).first()
    
    if not main_appointment:
        print("Error: Main appointment for Jessica not found.")
        return
    
    # Get the setup and cleanup blocks
    setup_time = main_appointment_time.replace(hour=11, minute=50)
    cleanup_time = main_appointment_time.replace(hour=14, minute=0)
    
    setup_block = Appointment.query.filter_by(
        client_id=jessica.id,
        start_time=setup_time
    ).first()
    
    cleanup_block = Appointment.query.filter_by(
        client_id=jessica.id,
        start_time=cleanup_time
    ).first()
    
    # Check in the main appointment
    if main_appointment.status == "scheduled":
        main_appointment.status = "checked-in"
        db.session.commit()
        print(f"✓ Checked in Jessica's main appointment (ID: {main_appointment.id})")
    else:
        print(f"Note: Jessica's appointment is already in '{main_appointment.status}' status")
    
    # Create a transaction (cart) for the main appointment only
    # First check if a transaction already exists
    existing_transaction = Transaction.query.filter_by(
        client_id=jessica.id,
        appointment_id=main_appointment.id,
        status="open"
    ).first()
    
    if existing_transaction:
        print(f"Note: Transaction already exists for this appointment (ID: {existing_transaction.id})")
        
        # Clear any setup or cleanup items from the transaction
        if setup_block or cleanup_block:
            setup_service = Service.query.filter_by(name="Room Setup").first()
            cleanup_service = Service.query.filter_by(name="Room Cleanup").first()
            
            for item in existing_transaction.items:
                if (setup_service and item.service_id == setup_service.id) or \
                   (cleanup_service and item.service_id == cleanup_service.id):
                    db.session.delete(item)
            
            db.session.commit()
            print("✓ Removed setup and cleanup blocks from existing transaction")
    else:
        # Create a new transaction (cart)
        transaction = Transaction(
            client_id=jessica.id,
            appointment_id=main_appointment.id,
            status="open",
            payment_method=None,  # Will be set at checkout
            total_amount=0,  # Will be calculated based on items
            notes="Light System session with pet companion. Client will pay with cash."
        )
        db.session.add(transaction)
        db.session.flush()
        
        # Add only the main service to the transaction (cart)
        for appt_service in main_appointment.appointment_services:
            # Skip setup and cleanup services
            service = Service.query.get(appt_service.service_id)
            if service and service.name not in ["Room Setup", "Room Cleanup"]:
                transaction_item = TransactionItem(
                    transaction_id=transaction.id,
                    service_id=appt_service.service_id,
                    quantity=1,
                    price=appt_service.price,
                    discount=0,
                    item_total=appt_service.price
                )
                db.session.add(transaction_item)
                transaction.total_amount += transaction_item.item_total
        
        db.session.commit()
        print(f"✓ Created new transaction (ID: {transaction.id}) for Jessica's appointment")
    
    print(f"✓ Transaction ready for checkout, please open POS to complete payment")
    print(f"   URL: /pos?client_id={jessica.id}")

if __name__ == "__main__":
    with app.app_context():
        check_in_jessica_appointment()