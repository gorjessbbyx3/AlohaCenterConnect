"""
Stripe Checkout Routes for Aloha Light Center

This module provides routes for Stripe Checkout integration,
allowing for secure payment processing through Stripe's hosted checkout page.
"""

import os
import stripe
from flask import Blueprint, jsonify, request, redirect, url_for, session, render_template
from app import app, db
from models import Client, Transaction, TransactionItem
import logging
from datetime import datetime
from stripe_integration import get_api_key, format_amount_for_stripe, format_amount_from_stripe

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create blueprint
stripe_checkout_bp = Blueprint('stripe_checkout', __name__)

# Set your domain with fallback to Replit domain
DOMAIN = os.environ.get('REPLIT_DEV_DOMAIN') if os.environ.get('REPLIT_DEPLOYMENT') != '' else os.environ.get('REPLIT_DOMAINS', 'localhost:5000').split(',')[0]

@stripe_checkout_bp.route('/create-checkout-session', methods=['POST'])
def create_checkout_session():
    """Create a Stripe Checkout Session and redirect to the payment page"""
    try:
        # Get data from the request
        data = request.json
        
        client_id = data.get('client_id')
        items = data.get('items', [])
        org_type = data.get('org_type', 'nonprofit')  # Default to non-profit
        
        # Ensure we have items
        if not items:
            return jsonify({'error': 'No items provided for checkout'}), 400
            
        # Get the client
        client = Client.query.get(client_id)
        if not client:
            return jsonify({'error': 'Client not found'}), 404
            
        # Store checkout info in session for later use after payment
        session['checkout_info'] = {
            'client_id': client_id,
            'items': items,
            'org_type': org_type,
            'appointment_id': data.get('appointment_id'),
            'notes': data.get('notes', '')
        }
        
        # Format line items for Stripe
        line_items = []
        for item in items:
            line_items.append({
                'price_data': {
                    'currency': 'usd',
                    'product_data': {
                        'name': item.get('name', 'Unnamed Item'),
                        'description': item.get('type', 'service').capitalize(),
                    },
                    'unit_amount': format_amount_for_stripe(float(item.get('price', 0))),
                },
                'quantity': item.get('quantity', 1),
            })
        
        # Get the Stripe API key for the selected organization
        stripe.api_key = get_api_key(org_type)
        
        # Create the checkout session
        checkout_session = stripe.checkout.Session.create(
            customer_email=client.email if client.email else None,
            payment_method_types=['card'],
            line_items=line_items,
            mode='payment',
            success_url=f'https://{DOMAIN}{url_for("stripe_checkout.success")}',
            cancel_url=f'https://{DOMAIN}{url_for("stripe_checkout.cancel")}',
            metadata={
                'client_id': client_id,
                'org_type': org_type,
                'appointment_id': data.get('appointment_id', '')
            }
        )
        
        return jsonify({'id': checkout_session.id, 'url': checkout_session.url})
    except Exception as e:
        logger.error(f"Error creating checkout session: {str(e)}")
        return jsonify({'error': str(e)}), 500

@stripe_checkout_bp.route('/checkout-success')
def success():
    """Handle successful payments from Stripe Checkout"""
    checkout_info = session.get('checkout_info', {})
    
    if not checkout_info:
        # Fallback if session data is lost
        return render_template('checkout_success.html', 
                              transaction_id=None,
                              error='Session data missing, but payment was successful.')
    
    try:
        # Create transaction record
        client_id = checkout_info.get('client_id')
        items = checkout_info.get('items', [])
        appointment_id = checkout_info.get('appointment_id')
        notes = checkout_info.get('notes', '')
        org_type = checkout_info.get('org_type', 'nonprofit')
        
        # Calculate totals
        subtotal = sum(float(item.get('price', 0)) * int(item.get('quantity', 1)) for item in items)
        tax = 0  # Tax would be calculated if needed
        total = subtotal + tax
        
        # Create transaction record
        transaction = Transaction(
            client_id=client_id,
            appointment_id=appointment_id,
            subtotal=subtotal,
            tax=tax,
            total=total,
            payment_method='stripe',
            payment_status='paid',
            org_type=org_type,
            notes=notes,
            created_at=datetime.now()
        )
        
        db.session.add(transaction)
        db.session.flush()  # Get the transaction ID without committing
        
        # Add transaction items
        for item in items:
            transaction_item = TransactionItem(
                transaction_id=transaction.id,
                service_id=item.get('id') if item.get('type') == 'service' else None,
                product_id=item.get('id') if item.get('type') == 'product' else None,
                name=item.get('name', 'Unnamed Item'),
                quantity=item.get('quantity', 1),
                price=float(item.get('price', 0)),
                item_type=item.get('type', 'service')
            )
            db.session.add(transaction_item)
        
        db.session.commit()
        
        # Clear checkout info from session
        session.pop('checkout_info', None)
        
        return render_template('checkout_success.html', 
                              transaction_id=transaction.id,
                              client_name=f"{Client.query.get(client_id).first_name} {Client.query.get(client_id).last_name}" if Client.query.get(client_id) else "Customer")
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error processing successful checkout: {str(e)}")
        return render_template('checkout_success.html', 
                              transaction_id=None,
                              error=f'Payment was successful, but there was an error recording the transaction: {str(e)}')

@stripe_checkout_bp.route('/checkout-cancel')
def cancel():
    """Handle cancelled payments from Stripe Checkout"""
    # Clear checkout info from session
    session.pop('checkout_info', None)
    
    return render_template('checkout_cancel.html')

@stripe_checkout_bp.route('/stripe-webhook', methods=['POST'])
def webhook_received():
    """Webhook endpoint to receive Stripe events"""
    # This endpoint would handle asynchronous payment events from Stripe
    # For production, you should verify the webhook signature
    
    webhook_secret = os.environ.get('STRIPE_WEBHOOK_SECRET')
    
    if webhook_secret:
        # Verify webhook signature and extract the event
        try:
            event = None
            payload = request.data
            sig_header = request.headers.get('Stripe-Signature')
            
            try:
                event = stripe.Webhook.construct_event(
                    payload, sig_header, webhook_secret
                )
            except ValueError as e:
                # Invalid payload
                logger.error(f"Invalid Stripe webhook payload: {str(e)}")
                return jsonify({'error': 'Invalid payload'}), 400
            except stripe.error.SignatureVerificationError as e:
                # Invalid signature
                logger.error(f"Invalid Stripe webhook signature: {str(e)}")
                return jsonify({'error': 'Invalid signature'}), 400
                
            # Handle the event
            if event['type'] == 'checkout.session.completed':
                session = event['data']['object']
                handle_checkout_session_completed(session)
            # Add more event handlers as needed
                
            return jsonify({'status': 'success'})
        except Exception as e:
            logger.error(f"Error handling Stripe webhook: {str(e)}")
            return jsonify({'error': str(e)}), 500
    else:
        # Without webhook secret, just acknowledge the webhook
        return jsonify({'status': 'success', 'note': 'Webhook received but not verified without STRIPE_WEBHOOK_SECRET'})

def handle_checkout_session_completed(session_object):
    """Handle a completed checkout session event from Stripe"""
    try:
        # Extract metadata
        metadata = session_object.get('metadata', {})
        client_id = metadata.get('client_id')
        appointment_id = metadata.get('appointment_id')
        org_type = metadata.get('org_type', 'nonprofit')
        
        # Check if we already processed this payment (idempotency)
        # In a production environment, this would check the database
        
        # Log the successful payment
        logger.info(f"Stripe payment completed for client {client_id}, appointment {appointment_id}")
        
        # Here you would typically update appointment status, send confirmation emails, etc.
        
    except Exception as e:
        logger.error(f"Error handling checkout.session.completed: {str(e)}")

# Register the blueprint with the app
app.register_blueprint(stripe_checkout_bp, url_prefix='/stripe')