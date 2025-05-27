"""
Calendly Service Synchronization Module

This module provides functions to sync services and packages between the local system
and Calendly, including coordinating email templates between Calendly and SendGrid.
"""

import os
import logging
import requests
import json
import re
from datetime import datetime, timedelta
from app import app, db
from models import Service, Package, ServiceCategory, CalendlySyncLog
from email_integration import send_appointment_reminder, send_payment_confirmation

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Calendly API Configuration
CALENDLY_API_BASE = 'https://api.calendly.com'
CALENDLY_API_TOKEN = os.environ.get('CALENDLY_API_TOKEN')
CALENDLY_USER_URI = os.environ.get('CALENDLY_USER_URI')

def get_headers():
    """Get the authorization headers for Calendly API v2 requests with Personal Access Token."""
    if not CALENDLY_API_TOKEN:
        logger.error("Calendly API token not set. Please set CALENDLY_API_TOKEN environment variable.")
        return None
    
    return {
        'Authorization': f'Bearer {CALENDLY_API_TOKEN}',
        'Content-Type': 'application/json'
    }

def get_calendly_event_types(max_retries=3, delay_seconds=1):
    import time
    """
    Get all event types from Calendly with retries.
    
    Args:
        max_retries (int): Maximum number of retry attempts
        
    Returns:
        list: List of event type objects from Calendly
    """
    headers = get_headers()
    if not headers:
        return []
        
    for attempt in range(max_retries):
        try:
            # Try to fetch event types
            response = requests.get(
                f"{CALENDLY_API_BASE}/event_types",
                headers=headers,
                params={"user": CALENDLY_USER_URI} if CALENDLY_USER_URI else {}
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get('collection', [])
            elif response.status_code == 429:  # Rate limit
                logger.warning(f"Rate limited by Calendly API. Attempt {attempt+1} of {max_retries}")
                if attempt < max_retries - 1:
                    continue
            else:
                logger.error(f"Failed to get event types: {response.status_code} {response.text}")
                
        except Exception as e:
            logger.error(f"Error on attempt {attempt+1}: {str(e)}")
            if attempt < max_retries - 1:
                time.sleep(delay_seconds)
                continue
    
    # If we get here, all attempts failed or we need to fall back to user/me flow
    try:
        # Get the current user's URI if not already set
        user_uri = CALENDLY_USER_URI
        if not user_uri:
            response = requests.get(
                f"{CALENDLY_API_BASE}/users/me",
                headers=headers
            )
            
            if response.status_code == 200:
                user_data = response.json()
                user_uri = user_data.get('resource', {}).get('uri')
                if not user_uri:
                    logger.error("Failed to get user URI from Calendly")
                    return []
            else:
                logger.error(f"Failed to get user info from Calendly: {response.status_code} {response.text}")
                return []
        
        # Get event types for the user
        params = {
            'user': user_uri
        }
        
        response = requests.get(
            f"{CALENDLY_API_BASE}/event_types",
            headers=headers,
            params=params
        )
        
        if response.status_code != 200:
            logger.error(f"Failed to get event types from Calendly: {response.status_code} {response.text}")
            return []
        
        data = response.json()
        return data.get('collection', [])
    
    except Exception as e:
        logger.error(f"Error getting Calendly event types: {str(e)}")
        return []

def update_calendly_event_type(event_type_id, name, description, duration, color=None):
    """
    Update an existing event type in Calendly.
    
    Args:
        event_type_id (str): The ID of the event type to update
        name (str): New name for the event type
        description (str): New description
        duration (int): Duration in minutes
        color (str, optional): Color code for the event
        
    Returns:
        bool: True if update was successful, False otherwise
    """
    headers = get_headers()
    if not headers:
        return False
    
    try:
        # The API uses the UUID format without any prefixes
        # If event_type_id contains URI format (https://api.calendly.com/event_types/xxx)
        # we need to extract just the UUID part
        if '/' in event_type_id:
            event_type_id = event_type_id.split('/')[-1]
            
        # Prepare the payload for the update
        payload = {
            "name": name,
            "description": description,
            "duration": duration,
        }
        
        if color:
            payload["color"] = color
        
        # Make the API request to update the event type
        api_url = f"{CALENDLY_API_BASE}/event_types/{event_type_id}"
        logger.info(f"Updating event type at: {api_url}")
        
        response = requests.patch(
            api_url,
            headers=headers,
            json=payload
        )
        
        if response.status_code in [200, 201, 204]:
            logger.info(f"Successfully updated Calendly event type: {name}")
            return True
        elif response.status_code == 404:
            logger.warning(f"Event type not found (404). Attempting to create new event type instead.")
            # If the event type doesn't exist, try to create it
            new_event_type = create_calendly_event_type(name, description, duration, color)
            return new_event_type is not None
        else:
            logger.error(f"Failed to update Calendly event type: {response.status_code} {response.text}")
            return False
    
    except Exception as e:
        logger.error(f"Error updating Calendly event type: {str(e)}")
        return False

def create_calendly_event_type(name, description, duration, color=None):
    """
    Create a new event type in Calendly.
    
    Args:
        name (str): Name for the new event type
        description (str): Description
        duration (int): Duration in minutes
        color (str, optional): Color code for the event
        
    Returns:
        dict: The created event type data or None if failed
    """
    headers = get_headers()
    if not headers:
        return None
    
    try:
        # Get the user's profile to get organization URI
        response = requests.get(
            f"{CALENDLY_API_BASE}/users/me",
            headers=headers
        )
        
        if response.status_code != 200:
            logger.error(f"Failed to get user profile: {response.status_code} {response.text}")
            return None
        
        user_data = response.json().get('resource', {})
        user_uri = user_data.get('uri')
        
        if not user_uri:
            logger.error("Failed to get user URI")
            return None
        
        # Prepare the payload for creating event type
        payload = {
            "name": name,
            "description": description,
            "duration": duration,
            "kind": "solo",
            "slug": None,  # Allow Calendly to auto-generate a slug
            "color": color if color else "#0069ff",
            "active": True,
            "secret": False,
            "profile": {
                "type": "user",
                "name": user_data.get('name', 'Aloha Light Center'),
                "owner": user_uri
            }
        }
        
        # Make the API request to create the event type
        response = requests.post(
            f"{CALENDLY_API_BASE}/event_types",
            headers=headers,
            json=payload
        )
        
        if response.status_code in [200, 201]:
            event_type = response.json().get('resource')
            logger.info(f"Successfully created Calendly event type: {name}")
            return event_type
        else:
            logger.error(f"Failed to create Calendly event type: {response.status_code} {response.text}")
            return None
    
    except Exception as e:
        logger.error(f"Error creating Calendly event type: {str(e)}")
        return None

def update_calendly_email_notifications(event_type_id, appointment_template, cancellation_template=None):
    """
    Update the email notification templates for a specific event type.
    
    Args:
        event_type_id (str): ID of the Calendly event type
        appointment_template (str): HTML template for appointment confirmations
        cancellation_template (str, optional): HTML template for cancellations
        
    Returns:
        bool: True if update was successful, False otherwise
    """
    headers = get_headers()
    if not headers:
        return False
    
    try:
        # Fetch current notification settings
        response = requests.get(
            f"{CALENDLY_API_BASE}/event_types/{event_type_id}/notification_settings",
            headers=headers
        )
        
        if response.status_code != 200:
            logger.error(f"Failed to get notification settings: {response.status_code} {response.text}")
            return False
        
        # Prepare the update payload
        notification_settings = response.json().get('resource', {})
        
        # Update the templates
        if 'confirmation_template' in notification_settings:
            notification_settings['confirmation_template'] = appointment_template
        
        if cancellation_template and 'cancellation_template' in notification_settings:
            notification_settings['cancellation_template'] = cancellation_template
        
        # Send the update request
        response = requests.patch(
            f"{CALENDLY_API_BASE}/event_types/{event_type_id}/notification_settings",
            headers=headers,
            json=notification_settings
        )
        
        if response.status_code in [200, 201, 204]:
            logger.info(f"Successfully updated notification templates for event type: {event_type_id}")
            return True
        else:
            logger.error(f"Failed to update notification templates: {response.status_code} {response.text}")
            return False
    
    except Exception as e:
        logger.error(f"Error updating notification templates: {str(e)}")
        return False

def get_clean_uuid(uri_or_id):
    """
    Extract a clean UUID from a URI or ID string.
    
    Args:
        uri_or_id (str): URI or ID string that might contain a UUID
        
    Returns:
        str: Clean UUID or original string if no UUID pattern found
    """
    # If it's a full URI, extract the last part
    if '/' in uri_or_id:
        uri_or_id = uri_or_id.split('/')[-1]
        
    return uri_or_id

def sync_service_to_calendly(service):
    """
    Sync a local service to Calendly by creating or updating an event type.
    
    Args:
        service (Service): The service to sync
        
    Returns:
        bool: True if sync was successful, False otherwise
    """
    try:
        # Get all event types from Calendly
        event_types = get_calendly_event_types()
        
        # Log for debugging
        logger.info(f"Syncing service '{service.name}' to Calendly")
        logger.info(f"Found {len(event_types)} event types in Calendly")
        
        # Check if this service already exists in Calendly
        matching_event_types = []
        for et in event_types:
            et_name = et.get('name', '')
            if et_name.lower() == service.name.lower():
                matching_event_types.append(et)
                logger.info(f"Found matching event type: '{et_name}'")
                
        # Generate description
        description = f"{service.description or ''}\n\nPrice: ${service.price:.2f}"
        
        # Determine color based on category if available
        color = None
        if service.category_id:
            category = ServiceCategory.query.get(service.category_id)
            if category:
                if "light" in category.name.lower():
                    color = "#00549e"  # Blue for light therapies
                elif "massage" in category.name.lower():
                    color = "#f26b21"  # Orange for massage
                elif "hawaiian" in category.name.lower():
                    color = "#0ab169"  # Green for Hawaiian treatments
        
        # Create or update
        if matching_event_types:
            # Update existing event type
            event_type = matching_event_types[0]
            event_uri = event_type.get('uri', '')
            event_type_id = get_clean_uuid(event_uri)
            
            logger.info(f"Updating existing event type with ID: {event_type_id}")
            
            result = update_calendly_event_type(
                event_type_id=event_type_id,
                name=service.name,
                description=description,
                duration=service.duration,
                color=color
            )
            
            if result:
                # Update email templates
                email_template = generate_email_template_for_service(service)
                update_calendly_email_notifications(event_type_id, email_template)
                logger.info(f"Successfully updated service '{service.name}' in Calendly")
            else:
                logger.warning(f"Failed to update service '{service.name}' in Calendly, trying to create it instead")
                # If update failed, try to create it
                event_type = create_calendly_event_type(
                    name=service.name,
                    description=description,
                    duration=service.duration,
                    color=color
                )
                
                if event_type:
                    # Update email templates
                    event_type_id = get_clean_uuid(event_type.get('uri', ''))
                    email_template = generate_email_template_for_service(service)
                    update_calendly_email_notifications(event_type_id, email_template)
                    logger.info(f"Successfully created service '{service.name}' in Calendly after update failed")
                    return True
            
            return result
        else:
            logger.info(f"Creating new event type for service '{service.name}'")
            # Create new event type
            event_type = create_calendly_event_type(
                name=service.name,
                description=description,
                duration=service.duration,
                color=color
            )
            
            if event_type:
                # Update email templates
                event_type_id = get_clean_uuid(event_type.get('uri', ''))
                email_template = generate_email_template_for_service(service)
                update_calendly_email_notifications(event_type_id, email_template)
                logger.info(f"Successfully created service '{service.name}' in Calendly")
                return True
            else:
                logger.error(f"Failed to create service '{service.name}' in Calendly")
            
            return False
    
    except Exception as e:
        logger.error(f"Error syncing service to Calendly: {str(e)}", exc_info=True)
        logger.error(f"Failed service details - Name: {service.name}, ID: {service.id}")
        return False

def sync_package_to_calendly(package):
    """
    Sync a package to Calendly by creating or updating corresponding event types.
    
    Args:
        package (Package): The package to sync
        
    Returns:
        bool: True if sync was successful, False otherwise
    """
    try:
        # Get the services in this package
        package_services = package.package_services
        
        if not package_services:
            # If no specific services, create a generic event type for the package
            event_types = get_calendly_event_types()
            
            # Check if this package already exists in Calendly
            matching_event_types = [
                et for et in event_types 
                if et.get('name', '').lower() == package.name.lower()
            ]
            
            # Generate description
            description = f"{package.description or ''}\n\nPackage Price: ${package.price:.2f}"
            
            # Determine a default duration (60 minutes if not specified)
            duration = 60
            
            # Determine color
            color = "#f26b21"  # Default orange for packages
            
            # Create or update
            if matching_event_types:
                # Update existing event type
                event_type = matching_event_types[0]
                event_type_id = event_type.get('uri', '').split('/')[-1]
                
                result = update_calendly_event_type(
                    event_type_id=event_type_id,
                    name=package.name,
                    description=description,
                    duration=duration,
                    color=color
                )
                
                if result:
                    # Update email templates
                    email_template = generate_email_template_for_package(package)
                    update_calendly_email_notifications(event_type_id, email_template)
                
                return result
            else:
                # Create new event type
                event_type = create_calendly_event_type(
                    name=package.name,
                    description=description,
                    duration=duration,
                    color=color
                )
                
                if event_type:
                    # Update email templates
                    event_type_id = event_type.get('uri', '').split('/')[-1]
                    email_template = generate_email_template_for_package(package)
                    update_calendly_email_notifications(event_type_id, email_template)
                    return True
                
                return False
        else:
            # TODO: For packages with multiple services, potentially create
            # multiple event types or a single one representing the package
            # For now, just create a single event type for the entire package
            
            # Implementation is similar to the one above, but could be enhanced
            # to handle the complexity of multiple services within a package
            pass
    
    except Exception as e:
        logger.error(f"Error syncing package to Calendly: {str(e)}")
        return False

def sync_calendly_to_services():
    """
    Sync Calendly event types to local services.
    
    This function checks for event types in Calendly that don't exist in our system
    and creates corresponding services.
    
    Returns:
        int: Number of services created/updated
    """
    try:
        # Get all event types from Calendly
        event_types = get_calendly_event_types()
        
        # Get all local services
        local_services = Service.query.all()
        local_service_names = [s.name.lower() for s in local_services]
        
        count = 0
        
        # Process each event type
        for event_type in event_types:
            name = event_type.get('name', '')
            if not name:
                continue
                
            # Check if this event type exists as a local service
            if name.lower() not in local_service_names:
                # Need to create a new service
                
                # Extract duration in minutes
                duration_str = event_type.get('duration', '60')
                try:
                    duration = int(duration_str)
                except (ValueError, TypeError):
                    duration = 60  # Default to 60 minutes
                
                # Extract description and any price information
                description = event_type.get('description', '')
                price = 0.0
                
                # Try to extract price from description if present
                import re
                price_match = re.search(r'Price: \$(\d+\.\d+)', description)
                if price_match:
                    try:
                        price = float(price_match.group(1))
                    except (ValueError, TypeError):
                        pass
                
                # Clean up description by removing price info
                if price > 0:
                    description = re.sub(r'Price: \$\d+\.\d+', '', description).strip()
                
                # Determine the most appropriate category
                category_id = None
                if "light" in name.lower() or "energy" in name.lower():
                    category = ServiceCategory.query.filter(ServiceCategory.name.ilike('%Light%')).first()
                    if category:
                        category_id = category.id
                elif "massage" in name.lower() or "body" in name.lower():
                    category = ServiceCategory.query.filter(ServiceCategory.name.ilike('%Massage%')).first()
                    if category:
                        category_id = category.id
                elif "hawaiian" in name.lower():
                    category = ServiceCategory.query.filter(ServiceCategory.name.ilike('%Hawaiian%')).first()
                    if category:
                        category_id = category.id
                
                if not category_id:
                    # Use the first category as default
                    category = ServiceCategory.query.first()
                    if category:
                        category_id = category.id
                
                # Create the new service
                new_service = Service(
                    name=name,
                    description=description,
                    price=price,
                    duration=duration,
                    category_id=category_id,
                    is_active=True
                )
                
                db.session.add(new_service)
                db.session.commit()
                
                count += 1
                logger.info(f"Created new service from Calendly event type: {name}")
        
        return count
    
    except Exception as e:
        logger.error(f"Error syncing Calendly to services: {str(e)}")
        return 0

def generate_email_template_for_service(service):
    """
    Generate an HTML email template for appointment confirmation based on a service.
    
    Args:
        service (Service): The service to generate a template for
        
    Returns:
        str: HTML email template
    """
    service_name = service.name
    
    # Customize content based on service type
    if "aloha light system" in service_name.lower():
        extra_content = """
        <p>Our signature therapeutic approach combines traditional Hawaiian healing with modern energy techniques for a transformative experience.</p>
        <p>Please arrive 10 minutes early to complete any necessary paperwork. Wear comfortable clothing and stay hydrated before your session.</p>
        <p>We look forward to guiding your healing journey!</p>
        """
    elif "wellness package" in service_name.lower():
        extra_content = """
        <p>Your comprehensive care session is designed for total harmony and rejuvenation. This appointment is part of your multi-session package.</p>
        <p>Please arrive 10 minutes early and wear comfortable clothing. It's best to avoid heavy meals before your session.</p>
        <p>We're excited to continue your wellness journey!</p>
        """
    elif "hawaiian healing" in service_name.lower():
        extra_content = """
        <p>Your session will incorporate ancient healing practices like Ho'oponopono and Lomi Lomi techniques for deep restoration.</p>
        <p>Please arrive 10 minutes early. We recommend light, comfortable clothing and suggest avoiding caffeine before your appointment.</p>
        <p>We look forward to sharing these traditional healing practices with you!</p>
        """
    else:
        # Default content for other services
        extra_content = """
        <p>Please arrive 10 minutes early to prepare for your session.</p>
        <p>We look forward to seeing you!</p>
        """
    
    # Base HTML template
    template = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Appointment Confirmation</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
            }}
            .header {{
                background-color: #00549e;
                color: white;
                padding: 20px;
                text-align: center;
            }}
            .content {{
                padding: 20px;
                background-color: #f9f9f9;
            }}
            .footer {{
                text-align: center;
                padding: 20px;
                font-size: 12px;
                color: #666;
            }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>Appointment Confirmation</h1>
        </div>
        <div class="content">
            <p>Dear {{{{invitee.name}}}},</p>
            
            <p>Thank you for scheduling your {service_name} appointment with Aloha Light Center.</p>
            
            <h3>Appointment Details:</h3>
            <p>
                <strong>Date:</strong> {{{{event.date}}}}
                {{{{event.day}}}} at {{{{event.time}}}}<br>
                <strong>Service:</strong> {service_name}<br>
                <strong>Duration:</strong> {service.duration} minutes<br>
                <strong>Location:</strong> Aloha Light Center
            </p>
            
            {extra_content}
            
            <p>If you need to reschedule or cancel your appointment, please use the link below:</p>
            <p>{{{{invitee.cancel_url}}}}</p>
        </div>
        <div class="footer">
            <p>Aloha Light Center<br>
            123 Healing Way, Honolulu, HI 96815<br>
            808-555-1234<br>
            info@alohalightcenter.com</p>
        </div>
    </body>
    </html>
    """
    
    return template

def generate_email_template_for_package(package):
    """
    Generate an HTML email template for appointment confirmation based on a package.
    
    Args:
        package (Package): The package to generate a template for
        
    Returns:
        str: HTML email template
    """
    package_name = package.name
    
    # Customize content based on package type
    if "aloha light system" in package_name.lower():
        extra_content = """
        <p>You've scheduled an appointment for our signature Aloha Light System package, which combines traditional Hawaiian healing with modern energy techniques for a transformative experience.</p>
        <p>This package includes multiple sessions to promote deep healing and balance.</p>
        <p>Please arrive 10 minutes early to complete any necessary paperwork. Wear comfortable clothing and stay hydrated before your session.</p>
        <p>We look forward to guiding your healing journey!</p>
        """
    elif "wellness package" in package_name.lower():
        extra_content = """
        <p>You've scheduled an appointment for our Wellness Package, designed for total harmony and rejuvenation.</p>
        <p>This comprehensive multi-session package will address various aspects of your wellbeing.</p>
        <p>Please arrive 10 minutes early and wear comfortable clothing. It's best to avoid heavy meals before your session.</p>
        <p>We're excited to begin your wellness journey!</p>
        """
    elif "hawaiian healing" in package_name.lower():
        extra_content = """
        <p>You've scheduled an appointment for our Hawaiian Healing Traditions package.</p>
        <p>This special package incorporates ancient healing practices like Ho'oponopono and Lomi Lomi techniques for deep restoration.</p>
        <p>Please arrive 10 minutes early. We recommend light, comfortable clothing and suggest avoiding caffeine before your appointment.</p>
        <p>We look forward to sharing these traditional healing practices with you!</p>
        """
    else:
        # Default content for other packages
        extra_content = """
        <p>You've scheduled an appointment for one of our specialized packages.</p>
        <p>This package includes multiple services designed to provide a comprehensive treatment experience.</p>
        <p>Please arrive 10 minutes early to prepare for your session.</p>
        <p>We look forward to seeing you!</p>
        """
    
    # Base HTML template
    template = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Package Appointment Confirmation</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
            }}
            .header {{
                background-color: #f26b21;
                color: white;
                padding: 20px;
                text-align: center;
            }}
            .content {{
                padding: 20px;
                background-color: #f9f9f9;
            }}
            .footer {{
                text-align: center;
                padding: 20px;
                font-size: 12px;
                color: #666;
            }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>Package Appointment Confirmation</h1>
        </div>
        <div class="content">
            <p>Dear {{{{invitee.name}}}},</p>
            
            <p>Thank you for scheduling your {package_name} appointment with Aloha Light Center.</p>
            
            <h3>Appointment Details:</h3>
            <p>
                <strong>Date:</strong> {{{{event.date}}}}
                {{{{event.day}}}} at {{{{event.time}}}}<br>
                <strong>Package:</strong> {package_name}<br>
                <strong>Price:</strong> ${package.price:.2f}<br>
                <strong>Location:</strong> Aloha Light Center
            </p>
            
            {extra_content}
            
            <p>If you need to reschedule or cancel your appointment, please use the link below:</p>
            <p>{{{{invitee.cancel_url}}}}</p>
        </div>
        <div class="footer">
            <p>Aloha Light Center<br>
            123 Healing Way, Honolulu, HI 96815<br>
            808-555-1234<br>
            info@alohalightcenter.com</p>
        </div>
    </body>
    </html>
    """
    
    return template

def perform_full_sync():
    return {"status": "disabled"}  # Temporarily disabled
    """
    Perform a full two-way synchronization between local services/packages and Calendly.
    
    Returns:
        dict: Results of the sync operation
    """
    try:
        # First, sync from Calendly to local services
        calendly_to_local_count = sync_calendly_to_services()
        
        # Then, sync from local to Calendly
        local_to_calendly_count = 0
        
        # Sync services
        services = Service.query.filter_by(is_active=True).all()
        for service in services:
            if sync_service_to_calendly(service):
                local_to_calendly_count += 1
        
        # Sync packages
        packages = Package.query.filter_by(is_active=True).all()
        for package in packages:
            if sync_package_to_calendly(package):
                local_to_calendly_count += 1
        
        return {
            'success': True,
            'calendly_to_local': calendly_to_local_count,
            'local_to_calendly': local_to_calendly_count,
            'total_synced': calendly_to_local_count + local_to_calendly_count
        }
    
    except Exception as e:
        logger.error(f"Error performing full sync: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }

# Initialize function to be called after the app is created
def init_calendly_service_sync():
    return  # Temporarily disabled
    """
    Initialize Calendly service sync module.
    This should be called after the app is fully configured and before requests are processed.
    """
    if app.config.get('ENABLE_CALENDLY', True):
        try:
            with app.app_context():
                logger.info("Initializing Calendly service synchronization...")
                perform_full_sync()
                logger.info("Calendly service sync complete")
        except Exception as e:
            logger.error(f"Error initializing Calendly service sync: {str(e)}")
            
# Don't auto-initialize to avoid working outside app context
# This will be called from main.py after the app is fully set up