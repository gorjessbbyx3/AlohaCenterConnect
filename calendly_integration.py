"""
Calendly Integration Module

This module provides functions to interact with the Calendly API
and synchronize external bookings with the system's internal appointment calendar.
"""

import os
import logging
import requests
from datetime import datetime, timedelta
from dateutil import parser
from app import app, db
from models import Appointment, Client, Service, AppointmentService, Room

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Calendly API Configuration
CALENDLY_API_BASE = 'https://api.calendly.com'

def get_api_token():
    """Get the Calendly API token from environment variables."""
    return os.environ.get('CALENDLY_API_TOKEN')

def get_user_uri():
    """Get the Calendly user URI from environment variables."""
    return os.environ.get('CALENDLY_USER_URI')

def get_headers():
    """Get the authorization headers for Calendly API v2 requests with Personal Access Token."""
    api_token = get_api_token()
    if not api_token:
        logger.error("Calendly API token not set. Please set CALENDLY_API_TOKEN environment variable.")
        return None
    
    return {
        'Authorization': f'Bearer {api_token}',
        'Content-Type': 'application/json'
    }

def verify_calendly_credentials():
    """Verify that the Calendly API credentials are valid with API v2."""
    headers = get_headers()
    if not headers:
        return False
    
    try:
        # The /users/me endpoint is used to verify token validity
        response = requests.get(f"{CALENDLY_API_BASE}/users/me", headers=headers)
        if response.status_code == 200:
            user_data = response.json()
            # Store the user URI for later use if not already set
            if user_data and user_data.get('resource') and not get_user_uri():
                user_uri = user_data['resource']['uri']
                os.environ['CALENDLY_USER_URI'] = user_uri
                logger.info(f"Calendly user URI set to: {user_uri}")
            return True
        return False
    except Exception as e:
        logger.error(f"Error verifying Calendly credentials: {str(e)}")
        return False

def sync_calendly_events(days_back=7, days_forward=30):
    """
    Synchronize Calendly events with the system's appointment database.
    
    Args:
        days_back (int): Number of days in the past to sync
        days_forward (int): Number of days in the future to sync
    """
    headers = get_headers()
    if not headers:
        return {'success': False, 'error': 'Calendly API token not set'}
    
    try:
        # Calculate date range
        min_time = datetime.now() - timedelta(days=days_back)
        max_time = datetime.now() + timedelta(days=days_forward)
        
        # Format dates for Calendly API
        min_time_str = min_time.strftime('%Y-%m-%dT%H:%M:%S.000Z')
        max_time_str = max_time.strftime('%Y-%m-%dT%H:%M:%S.000Z')
        
        # Get scheduled events from Calendly
        params = {
            'min_start_time': min_time_str,
            'max_start_time': max_time_str,
            'status': 'active'
        }
        
        user_uri = get_user_uri()
        if user_uri:
            params['user'] = user_uri
        
        response = requests.get(
            f"{CALENDLY_API_BASE}/scheduled_events", 
            headers=headers,
            params=params
        )
        
        if response.status_code != 200:
            logger.error(f"Error fetching Calendly events: {response.status_code} {response.text}")
            return {'success': False, 'error': f"Error fetching Calendly events: {response.status_code}"}
        
        events_data = response.json()
        events = events_data.get('collection', [])
        
        # Process each event
        synced_count = 0
        for event in events:
            if process_calendly_event(event):
                synced_count += 1
        
        return {
            'success': True, 
            'message': f"Successfully synced {synced_count} events from Calendly"
        }
        
    except Exception as e:
        logger.error(f"Error syncing Calendly events: {str(e)}")
        return {'success': False, 'error': str(e)}

def process_calendly_event(event):
    """
    Process a single Calendly event and create or update the corresponding appointment.
    
    Args:
        event (dict): Calendly event data
        
    Returns:
        bool: True if the event was processed successfully, False otherwise
    """
    try:
        # Extract event details
        event_uri = event.get('uri')
        event_uuid = event_uri.split('/')[-1] if event_uri else None
        
        if not event_uuid:
            logger.error("Invalid Calendly event URI")
            return False
        
        # Check if this event is already in our system
        existing_appointment = Appointment.query.filter_by(calendly_event_id=event_uuid).first()
        
        # Get invitee details for this event
        invitees = get_event_invitees(event_uuid)
        if not invitees:
            logger.error(f"No invitees found for event {event_uuid}")
            return False
        
        # Use the first invitee
        invitee = invitees[0]
        invitee_data = invitee.get('resource', {})
        
        # Get event details
        start_time = parser.parse(event.get('start_time'))
        end_time = parser.parse(event.get('end_time'))
        name = invitee_data.get('name', '')
        email = invitee_data.get('email', '')
        
        # Get or create client
        client = Client.query.filter_by(email=email).first()
        if not client:
            # Split name into first and last name
            name_parts = name.split(' ', 1)
            first_name = name_parts[0]
            last_name = name_parts[1] if len(name_parts) > 1 else ''
            
            client = Client(
                first_name=first_name,
                last_name=last_name,
                email=email
            )
            db.session.add(client)
            db.session.flush()
        
        # Get event type and associate with a service
        event_type_name = event.get('name', '')
        
        # Check if the event is related to one of our new package names
        if "aloha light system" in event_type_name.lower():
            service = Service.query.filter(Service.name.ilike("%Aloha Light System%")).first()
        elif "wellness package" in event_type_name.lower():
            service = Service.query.filter(Service.name.ilike("%Wellness Package%")).first()
        elif "hawaiian healing" in event_type_name.lower() or "traditional" in event_type_name.lower():
            service = Service.query.filter(Service.name.ilike("%Hawaiian Healing%")).first()
        else:
            # Fall back to general matching
            service = Service.query.filter(Service.name.ilike(f"%{event_type_name}%")).first()
        
        # If no matching service, use a default service
        if not service:
            service = Service.query.first()
        
        # Get available room
        room = find_available_room(start_time, end_time)
        
        if existing_appointment:
            # Update existing appointment
            existing_appointment.start_time = start_time
            existing_appointment.end_time = end_time
            existing_appointment.client_id = client.id
            existing_appointment.room_id = room.id if room else None
            
            # Update or add the service
            if not existing_appointment.appointment_services:
                # Add service
                appointment_service = AppointmentService(
                    appointment_id=existing_appointment.id,
                    service_id=service.id,
                    price=service.price,
                    is_addon=False
                )
                db.session.add(appointment_service)
            
            db.session.commit()
            logger.info(f"Updated appointment from Calendly event {event_uuid}")
            return True
        else:
            # Create new appointment
            new_appointment = Appointment(
                client_id=client.id,
                room_id=room.id if room else None,
                start_time=start_time,
                end_time=end_time,
                status='scheduled',
                calendly_event_id=event_uuid
            )
            
            db.session.add(new_appointment)
            db.session.flush()  # Get the new appointment ID
            
            # Add service to the appointment
            appointment_service = AppointmentService(
                appointment_id=new_appointment.id,
                service_id=service.id,
                price=service.price,
                is_addon=False
            )
            
            db.session.add(appointment_service)
            db.session.commit()
            
            logger.info(f"Created new appointment from Calendly event {event_uuid}")
            return True
    
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error processing Calendly event: {str(e)}")
        return False

def get_event_invitees(event_uuid):
    """Get the invitees for a specific Calendly event."""
    headers = get_headers()
    if not headers:
        return None
    
    try:
        response = requests.get(
            f"{CALENDLY_API_BASE}/scheduled_events/{event_uuid}/invitees",
            headers=headers
        )
        
        if response.status_code != 200:
            logger.error(f"Error fetching Calendly invitees: {response.status_code} {response.text}")
            return None
        
        invitees_data = response.json()
        return invitees_data.get('collection', [])
        
    except Exception as e:
        logger.error(f"Error getting Calendly event invitees: {str(e)}")
        return None

def find_available_room(start_time, end_time):
    """Find an available room for the given time slot."""
    try:
        # Get all rooms
        rooms = Room.query.filter_by(is_active=True).all()
        
        for room in rooms:
            # Check if room is available for this time slot
            conflicting_appointment = Appointment.query.filter(
                Appointment.room_id == room.id,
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
            
            if not conflicting_appointment:
                return room
        
        # No available room found
        return None
    
    except Exception as e:
        logger.error(f"Error finding available room: {str(e)}")
        return None

def create_calendly_webhook(webhook_url):
    """
    Create a webhook for Calendly events.
    
    Args:
        webhook_url (str): The URL to send webhook events to
        
    Returns:
        dict: Response from Calendly API with webhook details
    """
    headers = get_headers()
    if not headers:
        return {'success': False, 'error': 'Calendly API token not set'}
    
    try:
        # Extract organization URI from user URI (if available)
        org_uri = None
        user_uri = get_user_uri()
        if user_uri and '/users/' in user_uri:
            org_uri = user_uri.replace('/users/', '/organizations/')
        
        payload = {
            'url': webhook_url,
            'events': [
                'invitee.created',
                'invitee.canceled'
            ],
            'organization': org_uri,
            'scope': 'organization'
        }
        
        response = requests.post(
            f"{CALENDLY_API_BASE}/webhook_subscriptions",
            headers=headers,
            json=payload
        )
        
        if response.status_code not in [201, 200]:
            logger.error(f"Error creating Calendly webhook: {response.status_code} {response.text}")
            return {'success': False, 'error': f"Error creating webhook: {response.status_code}"}
        
        webhook_data = response.json()
        return {'success': True, 'webhook': webhook_data}
        
    except Exception as e:
        logger.error(f"Error creating Calendly webhook: {str(e)}")
        return {'success': False, 'error': str(e)}

def handle_webhook_event(event_data):
    """
    Handle Calendly webhook events.
    
    Args:
        event_data (dict): Webhook event data from Calendly
        
    Returns:
        dict: Result of processing the event
    """
    try:
        event = event_data.get('event')
        payload = event_data.get('payload')
        
        if not event or not payload:
            return {'success': False, 'error': 'Invalid webhook data'}
        
        # Handle different event types
        if event == 'invitee.created':
            # New booking created
            calendly_event = payload.get('scheduled_event', {})
            event_uuid = calendly_event.get('uri', '').split('/')[-1]
            
            # Get full event details and process it
            headers = get_headers()
            if headers:
                response = requests.get(
                    f"{CALENDLY_API_BASE}/scheduled_events/{event_uuid}",
                    headers=headers
                )
                
                if response.status_code == 200:
                    event_details = response.json()
                    process_calendly_event(event_details.get('resource', {}))
                    return {'success': True, 'message': 'New appointment created from Calendly'}
            
        elif event == 'invitee.canceled':
            # Booking canceled
            calendly_event = payload.get('scheduled_event', {})
            event_uuid = calendly_event.get('uri', '').split('/')[-1]
            
            # Find and update the appointment
            appointment = Appointment.query.filter_by(calendly_event_id=event_uuid).first()
            if appointment:
                appointment.status = 'cancelled'
                db.session.commit()
                return {'success': True, 'message': 'Appointment canceled from Calendly'}
        
        return {'success': False, 'error': f'Unsupported event type: {event}'}
        
    except Exception as e:
        logger.error(f"Error handling Calendly webhook: {str(e)}")
        return {'success': False, 'error': str(e)}

# Setup function to initialize Calendly integration
def setup_calendly_integration():
    return  # Temporarily disabled
    """
    Set up the Calendly integration by verifying credentials and creating webhooks.
    """
    if not get_api_token():
        logger.warning("Calendly API token not set. Integration disabled.")
        return False
    
    # Verify credentials
    if not verify_calendly_credentials():
        logger.error("Invalid Calendly credentials. Integration disabled.")
        return False
    
    # Create webhook for the application
    webhook_url = f"{os.environ.get('APP_URL', 'https://aloha-light-center.replit.app')}/calendly/webhook-events"
    result = create_calendly_webhook(webhook_url)
    
    if not result.get('success'):
        logger.warning(f"Failed to create Calendly webhook: {result.get('error')}")
        # Continue even if webhook creation fails
    
    # Do an initial sync
    sync_result = sync_calendly_events()
    if not sync_result.get('success'):
        logger.warning(f"Initial Calendly sync failed: {sync_result.get('error')}")
    
    logger.info("Calendly integration setup complete")
    return True

# Initialize the integration when the module is imported
if app.config.get('ENABLE_CALENDLY', True):
    try:
        setup_calendly_integration()
    except Exception as e:
        logger.error(f"Error setting up Calendly integration: {str(e)}")