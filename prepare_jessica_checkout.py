"""
Script to prepare checkout for Jessica's appointment with $10 tip donation and Aloha Center LLC as payee
"""

from app import app, db
from models import Client, Appointment, AppointmentService, Service
from datetime import datetime

def prepare_checkout_info():
    """Prepare checkout information for Jessica's appointment with specific payment details"""
    print("Preparing checkout information for Jessica's appointment with $10 tip donation...")
    
    # Find Jessica's client record
    jessica = Client.query.filter_by(email="jhoutz@aloha-center.org").first()
    if not jessica:
        print("Error: Jessica Houtz not found as a client.")
        return
    
    # Get the current year
    current_date = datetime.now()
    year = current_date.year
    month = 5  # May
    
    # Get the main appointment time
    main_time = datetime(year, month, 20, 12, 0, 0)
    
    # Find Jessica's main appointment
    main_appointment = Appointment.query.filter_by(client_id=jessica.id, start_time=main_time).first()
    
    if not main_appointment:
        print("Error: Main appointment for Jessica not found.")
        return
    
    # Get the services associated with the main appointment
    main_services = AppointmentService.query.filter_by(appointment_id=main_appointment.id).all()
    
    print(f"\nMain Appointment Services (To Include in Invoice):")
    service_subtotal = 0
    for svc in main_services:
        service = Service.query.get(svc.service_id)
        if service and service.name not in ["Room Setup", "Room Cleanup"]:
            print(f"- ID: {service.id}, Name: {service.name}, Price: ${service.price:.2f}")
            service_subtotal += service.price
    
    # Calculate tax, tip, and total
    tax_rate = 0.04  # 4% tax
    tax_amount = service_subtotal * tax_rate
    tip_amount = 10.00  # $10 tip donation
    total_amount = service_subtotal + tax_amount + tip_amount
    
    print(f"\nCheckout Details:")
    print(f"- Subtotal: ${service_subtotal:.2f}")
    print(f"- Tax (4%): ${tax_amount:.2f}")
    print(f"- Tip Donation: ${tip_amount:.2f}")
    print(f"- Total: ${total_amount:.2f}")
    print(f"- Payment Method: Cash")
    print(f"- Payee: Aloha Center LLC")
    
    print(f"\nInstructions for POS Checkout:")
    print(f"1. Access POS at: /pos?client_id={jessica.id}")
    print(f"2. Add only the main service to the cart (exclude Room Setup and Room Cleanup)")
    print(f"3. At checkout, add a $10.00 tip donation")
    print(f"4. Select payment method: Cash")
    print(f"5. Process the payment under 'Aloha Center LLC'")
    print(f"6. Complete the transaction")

if __name__ == "__main__":
    with app.app_context():
        prepare_checkout_info()