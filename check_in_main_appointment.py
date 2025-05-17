"""
Script to check in Jessica's main appointment
"""

from app import app, db
from models import Client, Appointment
from datetime import datetime

def check_in_main_appointment():
    """Check in Jessica's main appointment (not the setup/cleanup blocks)"""
    print("Checking in Jessica's main appointment...")
    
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
    
    # Check in the main appointment
    if main_appointment.status == "scheduled":
        main_appointment.status = "checked-in"
        db.session.commit()
        print(f"✓ Checked in Jessica's main appointment (ID: {main_appointment.id})")
        print(f"✓ Now you can access the POS at /pos?client_id={jessica.id}")
    else:
        print(f"Note: Jessica's appointment is already in '{main_appointment.status}' status")
        print(f"✓ You can access the POS at /pos?client_id={jessica.id}")

if __name__ == "__main__":
    with app.app_context():
        check_in_main_appointment()