"""
Calendly Synchronization Routes Module

This module provides routes for managing Calendly synchronization with
services and packages in the system.
"""

from flask import Blueprint, jsonify, request, redirect, url_for, flash, render_template
from flask_login import login_required, current_user
from models import Service, Package
from app import db
import calendly_service_sync as css

# Create a Blueprint for Calendly sync routes
calendly_sync_bp = Blueprint('calendly_sync', __name__, url_prefix='/calendly-sync')

@calendly_sync_bp.route('/status', methods=['GET'])
@login_required
def sync_status():
    """Display the current sync status between the system and Calendly."""
    return render_template(
        'calendly_settings.html',
        title='Calendly Sync Status'
    )

@calendly_sync_bp.route('/sync-all', methods=['POST'])
@login_required
def sync_all():
    """Perform a full sync between the system and Calendly."""
    try:
        result = css.perform_full_sync()
        
        if result.get('success'):
            msg = f"Sync completed: {result.get('total_synced')} items synchronized."
            flash(msg, 'success')
        else:
            flash(f"Sync failed: {result.get('error')}", 'danger')
        
        return redirect(url_for('calendly_sync.sync_status'))
    
    except Exception as e:
        flash(f"Error during sync: {str(e)}", 'danger')
        return redirect(url_for('calendly_sync.sync_status'))

@calendly_sync_bp.route('/sync-service/<int:service_id>', methods=['POST'])
@login_required
def sync_service(service_id):
    """Sync a specific service with Calendly."""
    try:
        service = Service.query.get_or_404(service_id)
        
        if css.sync_service_to_calendly(service):
            flash(f"Service '{service.name}' successfully synced to Calendly", 'success')
        else:
            flash(f"Failed to sync service '{service.name}' to Calendly", 'danger')
        
        # Return to the previous page (usually the service edit page)
        return redirect(request.referrer or url_for('dashboard'))
    
    except Exception as e:
        flash(f"Error syncing service: {str(e)}", 'danger')
        return redirect(request.referrer or url_for('dashboard'))

@calendly_sync_bp.route('/sync-package/<int:package_id>', methods=['POST'])
@login_required
def sync_package(package_id):
    """Sync a specific package with Calendly."""
    try:
        package = Package.query.get_or_404(package_id)
        
        if css.sync_package_to_calendly(package):
            flash(f"Package '{package.name}' successfully synced to Calendly", 'success')
        else:
            flash(f"Failed to sync package '{package.name}' to Calendly", 'danger')
        
        # Return to the previous page (usually the package edit page)
        return redirect(request.referrer or url_for('dashboard'))
    
    except Exception as e:
        flash(f"Error syncing package: {str(e)}", 'danger')
        return redirect(request.referrer or url_for('dashboard'))

@calendly_sync_bp.route('/import-from-calendly', methods=['POST'])
@login_required
def import_from_calendly():
    """Import event types from Calendly into the system as services."""
    try:
        count = css.sync_calendly_to_services()
        
        if count > 0:
            flash(f"Successfully imported {count} services from Calendly", 'success')
        else:
            flash("No new services to import from Calendly", 'info')
        
        return redirect(url_for('calendly_sync.sync_status'))
    
    except Exception as e:
        flash(f"Error importing from Calendly: {str(e)}", 'danger')
        return redirect(url_for('calendly_sync.sync_status'))

# API route to handle webhooks from Calendly for real-time updates
@calendly_sync_bp.route('/webhook', methods=['POST'])
def calendly_webhook():
    """Handle webhooks from Calendly for real-time updates."""
    try:
        data = request.json
        
        # Process the webhook event
        # This could update appointments, services, etc. based on Calendly events
        event_type = data.get('event')
        
        # For now, just log the event and return success
        # In a real implementation, you'd handle various event types
        
        return jsonify({'status': 'success', 'message': f'Received {event_type} event'}), 200
    
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500