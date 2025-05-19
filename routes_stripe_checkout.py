"""
Stripe Checkout Routes for Aloha Light Center

This module provides routes for Stripe Checkout integration to process payments.
"""

import os
import stripe
import logging
from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, request, jsonify, flash, session
from flask_login import login_required, current_user

from app import app, db
from models import Service, Package, Client, Transaction, TransactionItem
import utils

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Stripe
stripe.api_key = os.environ.get('STRIPE_SECRET_KEY')

# Create a blueprint for Stripe checkout routes
stripe_checkout_bp = Blueprint('checkout', __name__, url_prefix='/checkout')

@stripe_checkout_bp.route('/<service_id>', methods=['GET'])
def checkout_service(service_id):
    """
    Create a checkout session for a service
    """
    try:
        # Get the service
        service = Service.query.get_or_404(service_id)
        
        # Get domain for success and cancel URLs
        YOUR_DOMAIN = request.host_url.rstrip('/')
        
        # Create a checkout session with Stripe
        checkout_session = stripe.checkout.Session.create(
            line_items=[{
                'price_data': {
                    'currency': 'usd',
                    'product_data': {
                        'name': service.name,
                        'description': service.description or '',
                    },
                    'unit_amount': int(service.price * 100),  # Convert to cents
                },
                'quantity': 1,
            }],
            mode='payment',
            success_url=YOUR_DOMAIN + url_for('checkout.success') + '?session_id={CHECKOUT_SESSION_ID}',
            cancel_url=YOUR_DOMAIN + url_for('checkout.cancel'),
            metadata={
                'service_id': service_id,
                'service_name': service.name,
                'type': 'service'
            }
        )
        
        # Redirect to Stripe checkout
        return redirect(checkout_session.url)
    except Exception as e:
        logger.error(f"Error creating checkout session: {str(e)}")
        flash(f"Payment processing error: {str(e)}", "error")
        return redirect(url_for('index'))

@stripe_checkout_bp.route('/package/<package_id>', methods=['GET'])
def checkout_package(package_id):
    """
    Create a checkout session for a package
    """
    try:
        # Get the package
        package = Package.query.get_or_404(package_id)
        
        # Get domain for success and cancel URLs
        YOUR_DOMAIN = request.host_url.rstrip('/')
        
        # Create a checkout session with Stripe
        checkout_session = stripe.checkout.Session.create(
            line_items=[{
                'price_data': {
                    'currency': 'usd',
                    'product_data': {
                        'name': package.name,
                        'description': package.description or '',
                    },
                    'unit_amount': int(package.price * 100),  # Convert to cents
                },
                'quantity': 1,
            }],
            mode='payment',
            success_url=YOUR_DOMAIN + url_for('checkout.success') + '?session_id={CHECKOUT_SESSION_ID}',
            cancel_url=YOUR_DOMAIN + url_for('checkout.cancel'),
            metadata={
                'package_id': package_id,
                'package_name': package.name,
                'type': 'package'
            }
        )
        
        # Redirect to Stripe checkout
        return redirect(checkout_session.url)
    except Exception as e:
        logger.error(f"Error creating checkout session: {str(e)}")
        flash(f"Payment processing error: {str(e)}", "error")
        return redirect(url_for('index'))

@stripe_checkout_bp.route('/success', methods=['GET'])
def success():
    """
    Handle successful checkout
    """
    session_id = request.args.get('session_id')
    
    if not session_id:
        flash("No session ID provided", "error")
        return redirect(url_for('index'))
    
    try:
        # Retrieve the checkout session from Stripe
        checkout_session = stripe.checkout.Session.retrieve(session_id)
        
        # Get metadata
        metadata = checkout_session.metadata
        item_type = metadata.get('type') if metadata else None
        
        # Create a transaction record
        if item_type == 'service':
            service_id = metadata.get('service_id')
            service = Service.query.get(service_id)
            
            # Check if service exists
            if not service:
                flash("Service not found", "error")
                return redirect(url_for('index'))
            
            # Create transaction
            transaction = Transaction()
            transaction.amount = service.price
            transaction.tax = utils.calculate_tax(service.price)
            transaction.total = service.price + utils.calculate_tax(service.price)
            transaction.payment_method = 'credit_card'
            transaction.status = 'completed'
            transaction.stripe_payment_intent_id = checkout_session.payment_intent
            transaction.payment_date = datetime.now()
            transaction.client_id = current_user.id if hasattr(current_user, 'id') else None
            
            db.session.add(transaction)
            db.session.flush()
            
            # Create transaction item
            transaction_item = TransactionItem()
            transaction_item.transaction_id = transaction.id
            transaction_item.item_type = 'service'
            transaction_item.item_id = service.id
            transaction_item.name = service.name
            transaction_item.price = service.price
            transaction_item.quantity = 1
            
            db.session.add(transaction_item)
            db.session.commit()
            
            flash(f"Payment for {service.name} completed successfully", "success")
            
        elif item_type == 'package':
            package_id = metadata.get('package_id')
            package = Package.query.get(package_id)
            
            # Check if package exists
            if not package:
                flash("Package not found", "error")
                return redirect(url_for('index'))
            
            # Create transaction
            transaction = Transaction()
            transaction.amount = package.price
            transaction.tax = utils.calculate_tax(package.price)
            transaction.total = package.price + utils.calculate_tax(package.price)
            transaction.payment_method = 'credit_card'
            transaction.status = 'completed'
            transaction.stripe_payment_intent_id = checkout_session.payment_intent
            transaction.payment_date = datetime.now()
            transaction.client_id = current_user.id if hasattr(current_user, 'id') else None
            
            db.session.add(transaction)
            db.session.flush()
            
            # Create transaction item
            transaction_item = TransactionItem()
            transaction_item.transaction_id = transaction.id
            transaction_item.item_type = 'package'
            transaction_item.item_id = package.id
            transaction_item.name = package.name
            transaction_item.price = package.price
            transaction_item.quantity = 1
            
            db.session.add(transaction_item)
            db.session.commit()
            
            flash(f"Payment for {package.name} completed successfully", "success")
        
        return render_template('checkout/success.html', session=checkout_session)
    
    except Exception as e:
        logger.error(f"Error processing successful checkout: {str(e)}")
        flash(f"Error processing payment: {str(e)}", "error")
        return redirect(url_for('index'))

@stripe_checkout_bp.route('/cancel', methods=['GET'])
def cancel():
    """
    Handle cancelled checkout
    """
    flash("Payment cancelled", "warning")
    return render_template('checkout/cancel.html')

@stripe_checkout_bp.route('/webhook', methods=['POST'])
def webhook():
    """
    Handle Stripe webhook events
    """
    payload = request.data
    sig_header = request.headers.get('Stripe-Signature')
    webhook_secret = os.environ.get('STRIPE_WEBHOOK_SECRET')
    
    if not webhook_secret:
        logger.warning("STRIPE_WEBHOOK_SECRET is not set")
        return jsonify({'error': 'Webhook secret not configured'}), 500
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, webhook_secret
        )
    except ValueError as e:
        # Invalid payload
        logger.error(f"Invalid payload: {str(e)}")
        return jsonify({'error': 'Invalid payload'}), 400
    except stripe.error.SignatureVerificationError as e:
        # Invalid signature
        logger.error(f"Invalid signature: {str(e)}")
        return jsonify({'error': 'Invalid signature'}), 400
    
    # Handle different event types
    if event['type'] == 'checkout.session.completed':
        # Payment was successful
        session = event['data']['object']
        handle_completed_checkout(session)
    elif event['type'] == 'payment_intent.succeeded':
        # Payment intent succeeded (backup handler)
        payment_intent = event['data']['object']
        handle_successful_payment(payment_intent)
    
    return jsonify({'status': 'success'})

def handle_completed_checkout(session):
    """
    Handle completed checkout session
    """
    try:
        logger.info(f"Processing completed checkout: {session.id}")
        
        # Check if we've already processed this session
        existing_transaction = Transaction.query.filter_by(
            stripe_payment_intent_id=session.payment_intent
        ).first()
        
        if existing_transaction:
            logger.info(f"Checkout session {session.id} already processed")
            return
        
        # Get metadata
        metadata = session.metadata
        item_type = metadata.get('type') if metadata else None
        
        # Process based on item type
        if item_type == 'service':
            service_id = metadata.get('service_id')
            service = Service.query.get(service_id)
            
            if not service:
                logger.error(f"Service {service_id} not found")
                return
            
            # Find or create client
            customer_email = session.customer_details.email
            client = Client.query.filter_by(email=customer_email).first()
            
            if not client:
                # Create a new client record
                client = Client()
                client.email = customer_email
                client.first_name = session.customer_details.name.split(' ')[0] if session.customer_details.name else ''
                client.last_name = ' '.join(session.customer_details.name.split(' ')[1:]) if session.customer_details.name and len(session.customer_details.name.split(' ')) > 1 else ''
                client.phone = session.customer_details.phone or ''
                client.stripe_customer_id = session.customer
                
                db.session.add(client)
                db.session.flush()
            
            # Create transaction
            transaction = Transaction()
            transaction.amount = service.price
            transaction.tax = utils.calculate_tax(service.price)
            transaction.total = service.price + utils.calculate_tax(service.price)
            transaction.payment_method = 'credit_card'
            transaction.status = 'completed'
            transaction.stripe_payment_intent_id = session.payment_intent
            transaction.payment_date = datetime.now()
            transaction.client_id = client.id
            
            db.session.add(transaction)
            db.session.flush()
            
            # Create transaction item
            transaction_item = TransactionItem()
            transaction_item.transaction_id = transaction.id
            transaction_item.item_type = 'service'
            transaction_item.item_id = service.id
            transaction_item.name = service.name
            transaction_item.price = service.price
            transaction_item.quantity = 1
            
            db.session.add(transaction_item)
            db.session.commit()
            
            logger.info(f"Created transaction {transaction.id} for service {service.name}")
            
        elif item_type == 'package':
            package_id = metadata.get('package_id')
            package = Package.query.get(package_id)
            
            if not package:
                logger.error(f"Package {package_id} not found")
                return
            
            # Find or create client
            customer_email = session.customer_details.email
            client = Client.query.filter_by(email=customer_email).first()
            
            if not client:
                # Create a new client record
                client = Client()
                client.email = customer_email
                client.first_name = session.customer_details.name.split(' ')[0] if session.customer_details.name else ''
                client.last_name = ' '.join(session.customer_details.name.split(' ')[1:]) if session.customer_details.name and len(session.customer_details.name.split(' ')) > 1 else ''
                client.phone = session.customer_details.phone or ''
                client.stripe_customer_id = session.customer
                
                db.session.add(client)
                db.session.flush()
            
            # Create transaction
            transaction = Transaction()
            transaction.amount = package.price
            transaction.tax = utils.calculate_tax(package.price)
            transaction.total = package.price + utils.calculate_tax(package.price)
            transaction.payment_method = 'credit_card'
            transaction.status = 'completed'
            transaction.stripe_payment_intent_id = session.payment_intent
            transaction.payment_date = datetime.now()
            transaction.client_id = client.id
            
            db.session.add(transaction)
            db.session.flush()
            
            # Create transaction item
            transaction_item = TransactionItem()
            transaction_item.transaction_id = transaction.id
            transaction_item.item_type = 'package'
            transaction_item.item_id = package.id
            transaction_item.name = package.name
            transaction_item.price = package.price
            transaction_item.quantity = 1
            
            db.session.add(transaction_item)
            db.session.commit()
            
            logger.info(f"Created transaction {transaction.id} for package {package.name}")
    
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error handling completed checkout: {str(e)}")

def handle_successful_payment(payment_intent):
    """
    Handle successful payment intent
    """
    try:
        logger.info(f"Processing successful payment: {payment_intent.id}")
        
        # Check if we've already processed this payment
        existing_transaction = Transaction.query.filter_by(
            stripe_payment_intent_id=payment_intent.id
        ).first()
        
        if existing_transaction:
            logger.info(f"Payment intent {payment_intent.id} already processed")
            return
        
        # This is a backup handler, so we might not have all the details
        # Log the intent and wait for the checkout.session.completed event
        logger.info(f"Payment intent successful: {payment_intent.id} - Waiting for checkout.session.completed event")
    
    except Exception as e:
        logger.error(f"Error handling successful payment: {str(e)}")

# Register the blueprint (this is also done in main.py)
# app.register_blueprint(stripe_checkout_bp)