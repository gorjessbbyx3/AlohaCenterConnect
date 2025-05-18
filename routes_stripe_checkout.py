"""
Stripe Checkout Routes for Aloha Light Center

This module provides routes for Stripe Checkout integration,
allowing for secure payment processing through Stripe's hosted checkout page.
"""

from flask import Blueprint, request, jsonify, redirect, render_template, url_for, current_app
import os
import json
import logging
from datetime import datetime

from app import app, db
from models import Client, Transaction, TransactionItem, Service, Package
import stripe_integration

# Create a blueprint for Stripe checkout routes
stripe_checkout_bp = Blueprint('stripe_checkout', __name__, url_prefix='/stripe')

@stripe_checkout_bp.route('/create-checkout-session', methods=['POST'])
def create_checkout_session():
    """Create a Stripe Checkout Session and redirect to the payment page"""
    try:
        # Get JSON data from request
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Get required parameters from the request
        client_id = data.get('client_id')
        items = data.get('items', [])
        org_type = data.get('org_type', 'nonprofit')
        
        if not client_id or not items:
            return jsonify({'error': 'Missing required parameters'}), 400
        
        # Get client information
        client = Client.query.get(client_id)
        if not client:
            return jsonify({'error': 'Client not found'}), 404
        
        # Prepare client data for Stripe
        stripe_client = {
            'email': client.email,
            'name': f"{client.first_name} {client.last_name}"
        }
        
        # Set success and cancel URLs
        success_url = url_for('stripe_checkout.success', _external=True)
        cancel_url = url_for('stripe_checkout.cancel', _external=True)
        
        # Prepare metadata for the session
        metadata = {
            'client_id': client_id,
            'org_type': org_type,
            'transaction_type': 'services'
        }
        
        # Create Stripe Checkout Session
        checkout_session = stripe_integration.create_checkout_session(
            items=items,
            success_url=success_url,
            cancel_url=cancel_url,
            client=stripe_client,
            metadata=metadata
        )
        
        # Return the checkout session URL
        return jsonify({'url': checkout_session.url})
    
    except Exception as e:
        logging.error(f"Error creating Stripe Checkout Session: {str(e)}")
        return jsonify({'error': str(e)}), 500

@stripe_checkout_bp.route('/success')
def success():
    """Handle successful payments from Stripe Checkout"""
    # Get the session ID from the URL
    session_id = request.args.get('session_id')
    
    # If no session ID is provided, show a generic success page
    if not session_id:
        return render_template('checkout_success.html')
    
    try:
        # Retrieve the checkout session from Stripe
        session = stripe_integration.retrieve_checkout_session(session_id)
        
        # Get client ID from metadata
        client_id = session.metadata.get('client_id')
        
        # Get client information
        client = Client.query.get(client_id)
        if not client:
            return render_template('checkout_success.html', error='Client not found')
        
        # Create a transaction record for this payment
        transaction = Transaction(
            client_id=client_id,
            total_amount=session.amount_total / 100,  # Convert from cents to dollars
            payment_method='card',
            status='completed',
            payment_id=session.payment_intent,
            notes=f"Stripe Checkout Payment - Session ID: {session_id}",
            transaction_type='services',
            created_at=datetime.now()
        )
        db.session.add(transaction)
        db.session.flush()  # Get the transaction ID
        
        # Create transaction items for the line items
        for item in session.line_items.data:
            # Extract item details from the Stripe line item
            product_data = item.price.product
            name = product_data.name
            price = item.price.unit_amount / 100  # Convert from cents to dollars
            quantity = item.quantity
            
            # Try to find the service or package
            service = Service.query.filter_by(name=name).first()
            package = None if service else Package.query.filter_by(name=name).first()
            
            # Create the transaction item
            transaction_item = TransactionItem(
                transaction_id=transaction.id,
                name=name,
                price=price,
                quantity=quantity,
                service_id=service.id if service else None,
                package_id=package.id if package else None,
                item_type='service' if service else 'package' if package else 'other'
            )
            db.session.add(transaction_item)
        
        # Commit the transaction to the database
        db.session.commit()
        
        # Render the success page with transaction details
        return render_template('checkout_success.html', 
                              transaction=transaction,
                              client=client)
    
    except Exception as e:
        logging.error(f"Error handling Stripe Checkout success: {str(e)}")
        # If there was an error, still show the success page but with an error message
        return render_template('checkout_success.html', error=str(e))

@stripe_checkout_bp.route('/cancel')
def cancel():
    """Handle cancelled payments from Stripe Checkout"""
    return render_template('checkout_cancel.html')

@stripe_checkout_bp.route('/webhook', methods=['POST'])
def webhook_received():
    """Webhook endpoint to receive Stripe events"""
    # Get the webhook payload and signature header
    payload = request.data
    sig_header = request.headers.get('Stripe-Signature')
    webhook_secret = os.environ.get('STRIPE_WEBHOOK_SECRET')
    
    if not sig_header or not webhook_secret:
        return jsonify({'error': 'Missing webhook signature or secret'}), 400
    
    try:
        # Construct the event
        event = stripe_integration.construct_event_from_webhook(
            payload, sig_header, webhook_secret
        )
        
        # Handle the event based on its type
        if event.type == 'checkout.session.completed':
            # Handle checkout session completed
            session = event.data.object
            handle_checkout_session_completed(session)
        # Add more event handlers as needed
        
        return jsonify({'status': 'success'})
    
    except Exception as e:
        logging.error(f"Error handling Stripe webhook: {str(e)}")
        return jsonify({'error': str(e)}), 400

def handle_checkout_session_completed(session_object):
    """Handle a completed checkout session event from Stripe"""
    # Get client ID from metadata
    client_id = session_object.metadata.get('client_id')
    
    # Check if we've already processed this session
    existing_transaction = Transaction.query.filter_by(
        payment_id=session_object.payment_intent
    ).first()
    
    if existing_transaction:
        # We've already processed this session, no need to do it again
        return
    
    # Get client information
    client = Client.query.get(client_id)
    if not client:
        logging.error(f"Client not found for ID: {client_id}")
        return
    
    try:
        # Create a transaction record for this payment
        transaction = Transaction(
            client_id=client_id,
            total_amount=session_object.amount_total / 100,  # Convert from cents to dollars
            payment_method='card',
            status='completed',
            payment_id=session_object.payment_intent,
            notes=f"Stripe Checkout Payment (Webhook) - Session ID: {session_object.id}",
            transaction_type='services',
            created_at=datetime.now()
        )
        db.session.add(transaction)
        db.session.flush()  # Get the transaction ID
        
        # Retrieve the checkout session with line items expanded
        session = stripe_integration.retrieve_checkout_session(session_object.id)
        
        # Create transaction items for the line items
        for item in session.line_items.data:
            # Extract item details from the Stripe line item
            product_data = item.price.product
            name = product_data.name
            price = item.price.unit_amount / 100  # Convert from cents to dollars
            quantity = item.quantity
            
            # Try to find the service or package
            service = Service.query.filter_by(name=name).first()
            package = None if service else Package.query.filter_by(name=name).first()
            
            # Create the transaction item
            transaction_item = TransactionItem(
                transaction_id=transaction.id,
                name=name,
                price=price,
                quantity=quantity,
                service_id=service.id if service else None,
                package_id=package.id if package else None,
                item_type='service' if service else 'package' if package else 'other'
            )
            db.session.add(transaction_item)
        
        # Commit the transaction to the database
        db.session.commit()
        
        logging.info(f"Successfully processed webhook for session ID: {session_object.id}")
    
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error processing webhook: {str(e)}")
        raise