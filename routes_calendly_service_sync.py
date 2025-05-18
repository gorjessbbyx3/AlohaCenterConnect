"""
Calendly Service Synchronization Routes

This module provides routes for managing the synchronization of services
between the local system and Calendly.
"""

import os
import logging
from datetime import datetime
from flask import render_template, redirect, url_for, request, flash, jsonify, session
from flask_login import login_required, current_user

from app import app, db
from models import Service, ServiceCategory, CalendlySyncLog
import calendly_service_sync

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.route('/services/calendly-sync')
@login_required
def calendly_sync_page():
    """Render the Calendly service sync page."""
    
    # Check if Calendly API is configured
    calendly_connected = calendly_service_sync.CALENDLY_API_TOKEN is not None and calendly_service_sync.CALENDLY_USER_URI is not None
    
    # Get user info from Calendly
    calendly_user_info = None
    if calendly_connected:
        try:
            headers = calendly_service_sync.get_headers()
            if headers:
                user_info = calendly_service_sync.get_user_info()
                if user_info:
                    calendly_user_info = user_info
        except Exception as e:
            logger.error(f"Error getting Calendly user info: {str(e)}")
            calendly_connected = False
    
    # Get services
    services = Service.query.order_by(Service.name).all()
    
    # Get categories (for service creation)
    categories = ServiceCategory.query.all()
    
    # Get Calendly event types
    calendly_event_types = []
    if calendly_connected:
        event_types = calendly_service_sync.get_calendly_event_types()
        
        for event_type in event_types:
            # Extract relevant info from event type
            event_type_data = {
                'uri': event_type.get('uri'),
                'name': event_type.get('name'),
                'description': event_type.get('description'),
                'duration': event_type.get('duration') // 60,  # Convert seconds to minutes
                'scheduling_url': event_type.get('scheduling_url'),
                'active': event_type.get('active', True)
            }
            
            # Check if this event type is matched to a service
            matched_service = Service.query.filter_by(calendly_event_type_id=event_type.get('uri')).first()
            event_type_data['matched_service'] = matched_service
            
            calendly_event_types.append(event_type_data)
    
    # Get sync logs
    sync_logs = CalendlySyncLog.query.order_by(CalendlySyncLog.timestamp.desc()).limit(100).all()
    
    # Calculate statistics
    local_services_count = len(services)
    calendly_event_types_count = len(calendly_event_types)
    synced_services_count = Service.query.filter(Service.calendly_synced == True).count()
    sync_pending_count = local_services_count - synced_services_count
    
    # Get last sync time
    last_sync = db.session.query(db.func.max(CalendlySyncLog.timestamp)).filter(
        CalendlySyncLog.level == 'success',
        CalendlySyncLog.message.like('Sync completed%')
    ).scalar()
    
    return render_template(
        'calendly_sync.html',
        calendly_connected=calendly_connected,
        calendly_user_info=calendly_user_info,
        services=services,
        categories=categories,
        calendly_event_types=calendly_event_types,
        sync_logs=sync_logs,
        local_services_count=local_services_count,
        calendly_event_types_count=calendly_event_types_count,
        synced_services_count=synced_services_count,
        sync_pending_count=sync_pending_count,
        last_sync=last_sync,
        now=datetime.now()
    )

@app.route('/services/calendly-sync/refresh-event-types')
@login_required
def calendly_refresh_event_types():
    """Refresh Calendly event types."""
    
    # Clear cache and refresh event types
    try:
        # Log the action
        log_entry = CalendlySyncLog(
            level='info',
            message='Manually refreshing Calendly event types'
        )
        db.session.add(log_entry)
        db.session.commit()
        
        flash('Calendly event types refreshed successfully!', 'success')
    except Exception as e:
        logger.error(f"Error refreshing Calendly event types: {str(e)}")
        flash(f'Error refreshing Calendly event types: {str(e)}', 'danger')
    
    return redirect(url_for('calendly_sync_page'))

@app.route('/services/calendly-sync/perform', methods=['POST'])
@login_required
def perform_calendly_sync():
    """Perform a Calendly service sync."""
    
    action = request.form.get('action')
    
    if action == 'verify':
        # Just verify the connection
        verified = calendly_service_sync.verify_calendly_credentials()
        
        if verified:
            flash('Calendly connection verified successfully!', 'success')
        else:
            flash('Calendly connection verification failed. Please check your API credentials.', 'danger')
            
        return redirect(url_for('calendly_sync_page'))
    
    # Get the sync direction
    sync_direction = request.form.get('sync_direction', 'two_way')
    
    # Get selected service ids
    service_ids = request.form.getlist('service_ids[]')
    
    if not service_ids:
        flash('Please select at least one service to sync.', 'warning')
        return redirect(url_for('calendly_sync_page'))
    
    # Log the start of sync
    log_entry = CalendlySyncLog(
        level='info',
        message=f'Starting {sync_direction} sync for {len(service_ids)} services'
    )
    db.session.add(log_entry)
    db.session.commit()
    
    try:
        # Perform the sync based on direction
        if sync_direction == 'two_way':
            result = calendly_service_sync.perform_full_sync(service_ids)
        elif sync_direction == 'to_calendly':
            result = calendly_service_sync.sync_services_to_calendly(service_ids)
        elif sync_direction == 'from_calendly':
            result = calendly_service_sync.sync_calendly_to_services()
        
        # Log the success
        log_entry = CalendlySyncLog(
            level='success',
            message=f'Sync completed successfully: {result}'
        )
        db.session.add(log_entry)
        db.session.commit()
        
        flash('Services synced with Calendly successfully!', 'success')
    except Exception as e:
        logger.error(f"Error during Calendly sync: {str(e)}")
        
        # Log the error
        log_entry = CalendlySyncLog(
            level='error',
            message=f'Sync error: {str(e)}'
        )
        db.session.add(log_entry)
        db.session.commit()
        
        flash(f'Error during Calendly sync: {str(e)}', 'danger')
    
    return redirect(url_for('calendly_sync_page'))

@app.route('/services/calendly-sync/create-service', methods=['POST'])
@login_required
def create_service_from_calendly():
    """Create a new service from a Calendly event type."""
    
    try:
        # Get form data
        name = request.form.get('name')
        description = request.form.get('description', '')
        duration = int(request.form.get('duration', 60))
        price = float(request.form.get('price', 0))
        category_id = int(request.form.get('category_id'))
        event_type_uri = request.form.get('event_type_uri')
        
        # Create the service
        service = Service(
            name=name,
            description=description,
            duration=duration,
            price=price,
            category_id=category_id,
            is_active=True,
            calendly_event_type_id=event_type_uri,
            calendly_synced=True,
            calendly_last_sync=datetime.now()
        )
        
        db.session.add(service)
        db.session.commit()
        
        # Log the creation
        log_entry = CalendlySyncLog(
            level='success',
            message=f'Created new service "{name}" from Calendly event type'
        )
        db.session.add(log_entry)
        db.session.commit()
        
        flash(f'Service "{name}" created successfully from Calendly event type!', 'success')
    except Exception as e:
        logger.error(f"Error creating service from Calendly: {str(e)}")
        db.session.rollback()
        
        # Log the error
        log_entry = CalendlySyncLog(
            level='error',
            message=f'Error creating service from Calendly: {str(e)}'
        )
        db.session.add(log_entry)
        db.session.commit()
        
        flash(f'Error creating service from Calendly: {str(e)}', 'danger')
    
    return redirect(url_for('calendly_sync_page'))

@app.route('/services/calendly-sync/create-mapping', methods=['POST'])
@login_required
def create_calendly_mapping():
    """Create manual mappings between Calendly event types and local services."""
    
    try:
        # Get form data
        event_type_uris = request.form.getlist('event_type_uris[]')
        service_ids = request.form.getlist('service_ids[]')
        
        # Make sure we have the same number of event types and services
        if len(event_type_uris) != len(service_ids):
            flash('Invalid mapping data', 'danger')
            return redirect(url_for('calendly_sync_page'))
        
        # Create mappings
        count = 0
        for i in range(len(event_type_uris)):
            event_type_uri = event_type_uris[i]
            service_id = service_ids[i]
            
            # Skip empty mappings
            if not event_type_uri or not service_id:
                continue
            
            # Get the service
            service = Service.query.get(service_id)
            if service:
                service.calendly_event_type_id = event_type_uri
                service.calendly_synced = True
                service.calendly_last_sync = datetime.now()
                count += 1
        
        db.session.commit()
        
        # Log the creation
        log_entry = CalendlySyncLog(
            level='success',
            message=f'Created {count} manual mappings between services and Calendly event types'
        )
        db.session.add(log_entry)
        db.session.commit()
        
        flash(f'Created {count} service mappings with Calendly event types!', 'success')
    except Exception as e:
        logger.error(f"Error creating Calendly mappings: {str(e)}")
        db.session.rollback()
        
        # Log the error
        log_entry = CalendlySyncLog(
            level='error',
            message=f'Error creating Calendly mappings: {str(e)}'
        )
        db.session.add(log_entry)
        db.session.commit()
        
        flash(f'Error creating Calendly mappings: {str(e)}', 'danger')
    
    return redirect(url_for('calendly_sync_page'))

@app.route('/services/calendly-sync/clear-log', methods=['POST'])
@login_required
def clear_calendly_sync_log():
    """Clear all Calendly sync logs."""
    
    try:
        # Delete all logs
        CalendlySyncLog.query.delete()
        
        # Add a new log entry
        log_entry = CalendlySyncLog(
            level='info',
            message='Calendly sync logs cleared'
        )
        db.session.add(log_entry)
        db.session.commit()
        
        return jsonify({'success': True})
    except Exception as e:
        logger.error(f"Error clearing Calendly sync logs: {str(e)}")
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)})