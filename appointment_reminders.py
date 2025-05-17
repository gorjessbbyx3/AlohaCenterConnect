"""
Appointment Reminder System

This module provides functionality to automatically send email reminders
to clients about their upcoming appointments.
"""
import os
import logging
from datetime import datetime, timedelta

from app import app, db
from models import Appointment, Client, Service, AppointmentService
from email_integration import send_appointment_reminder

# Configure logging
logger = logging.getLogger(__name__)

def get_appointments_for_reminder(days_ahead=1):
    """
    Get all appointments that should receive a reminder.
    By default, this is appointments scheduled for tomorrow.
    
    Args:
        days_ahead (int): Number of days ahead to look for appointments
        
    Returns:
        list: List of appointments that need reminders
    """
    # Calculate the date range for reminders
    reminder_date = datetime.now().date() + timedelta(days=days_ahead)
    start_of_day = datetime.combine(reminder_date, datetime.min.time())
    end_of_day = datetime.combine(reminder_date, datetime.max.time())
    
    # Query appointments in the date range that haven't been reminded yet
    appointments = Appointment.query.filter(
        Appointment.start_time.between(start_of_day, end_of_day),
        Appointment.status != 'cancelled',
        Appointment.reminder_sent == False  # Only get appointments that haven't been reminded
    ).all()
    
    return appointments

def send_reminders(days_ahead=1):
    """
    Send reminder emails for upcoming appointments.
    
    Args:
        days_ahead (int): Number of days ahead to look for appointments
        
    Returns:
        dict: Summary of reminders sent
    """
    result = {
        'total': 0,
        'sent': 0,
        'failed': 0,
        'errors': []
    }
    
    # Get appointments that need reminders
    try:
        appointments = get_appointments_for_reminder(days_ahead=days_ahead)
        result['total'] = len(appointments)
        
        for appointment in appointments:
            try:
                # Get client information
                client = Client.query.get(appointment.client_id)
                if not client or not client.email:
                    logger.warning(f"Skipping reminder for appointment {appointment.id}: Client has no email")
                    result['failed'] += 1
                    result['errors'].append(f"Client {appointment.client_id} has no email")
                    continue
                
                # Get service information
                appointment_service = AppointmentService.query.filter_by(appointment_id=appointment.id).first()
                if not appointment_service:
                    service_name = "General Appointment"
                else:
                    service = Service.query.get(appointment_service.service_id)
                    service_name = service.name if service else "General Appointment"
                
                # Send the reminder email
                client_name = f"{client.first_name} {client.last_name}"
                success = send_appointment_reminder(
                    to_email=client.email,
                    client_name=client_name,
                    appointment_date=appointment.start_time,
                    service_name=service_name
                )
                
                if success:
                    # Update appointment to mark reminder as sent with timestamp and status
                    appointment.reminder_sent = True
                    appointment.reminder_sent_at = datetime.now()
                    appointment.reminder_status = 'sent'
                    db.session.commit()
                    result['sent'] += 1
                    logger.info(f"Sent reminder for appointment {appointment.id} to {client.email}")
                else:
                    # Mark as failed but still record the attempt
                    appointment.reminder_sent = True
                    appointment.reminder_sent_at = datetime.now()
                    appointment.reminder_status = 'failed'
                    db.session.commit()
                    
                    result['failed'] += 1
                    result['errors'].append(f"Failed to send email to {client.email}")
                    logger.error(f"Failed to send reminder for appointment {appointment.id} to {client.email}")
            
            except Exception as e:
                db.session.rollback()
                result['failed'] += 1
                result['errors'].append(str(e))
                logger.error(f"Error sending reminder for appointment {appointment.id}: {str(e)}")
    
    except Exception as e:
        logger.error(f"Error in reminder process: {str(e)}")
        result['errors'].append(f"Process error: {str(e)}")
    
    return result

def run_reminder_job():
    """
    Main function to run the reminder job.
    This should be called by a scheduler (e.g., cron job).
    
    Returns:
        dict: Summary of reminders sent
    """
    logger.info("Starting appointment reminder job")
    
    with app.app_context():
        result = send_reminders()
    
    logger.info(f"Reminder job completed. Sent: {result['sent']}, Failed: {result['failed']}")
    return result

if __name__ == "__main__":
    # This allows the script to be run directly for testing or manual triggering
    run_reminder_job()