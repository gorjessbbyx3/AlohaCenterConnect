"""
API Routes for Aloha Light Center

This module provides API endpoints for interacting with the application
including payment processing, transactions, client search, and other data operations.
"""

from datetime import datetime, timedelta
from flask import Blueprint, jsonify, request, session, url_for
from app import app, db
from models import Appointment, Room, Client, Service, AppointmentService, Transaction

api_blueprint = Blueprint('api', __name__)

@api_blueprint.route('/appointments/<int:appointment_id>/details', methods=['GET'])
def get_appointment_details(appointment_id):
    """Get detailed information about an appointment for the tooltip"""
    try:
        appointment = Appointment.query.get(appointment_id)
        if not appointment:
            return jsonify({'error': 'Appointment not found'}), 404
            
        services = AppointmentService.query.filter_by(appointment_id=appointment_id).all()
        
        # Build response data
        response = {
            'id': appointment.id,
            'start_time': appointment.start_time.isoformat(),
            'end_time': appointment.end_time.isoformat(),
            'status': appointment.status,
            'is_paid': appointment.is_paid,
            'client': {
                'id': appointment.client_id,
                'first_name': appointment.client.first_name,
                'last_name': appointment.client.last_name,
                'email': appointment.client.email
            },
            'room': {
                'id': appointment.room_id,
                'name': appointment.room.name
            },
            'practitioner': {
                'id': appointment.user_id,
                'first_name': appointment.user.first_name,
                'last_name': appointment.user.last_name
            },
            'services': []
        }
        
        # Add services
        for app_service in services:
            service = Service.query.get(app_service.service_id)
            if service:
                response['services'].append({
                    'id': app_service.id,
                    'service': {
                        'id': service.id,
                        'name': service.name,
                        'price': service.price,
                        'duration': service.duration
                    }
                })
        
        return jsonify(response)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_blueprint.route('/appointments/move', methods=['POST'])
def move_appointment():
    """Move an appointment to a new time slot and/or room"""
    data = request.json
    
    appointment_id = data.get('appointment_id')
    room_id = data.get('room_id')
    start_time_str = data.get('start_time')
    
    if not appointment_id or not room_id or not start_time_str:
        return jsonify({'success': False, 'message': 'Missing required parameters'}), 400
    
    # Parse the new start time
    try:
        # Format is expected to be HH:MM for time slot
        hour, minute = map(int, start_time_str.split(':'))
        
        # Get the appointment to update
        appointment = Appointment.query.get(appointment_id)
        if not appointment:
            return jsonify({'success': False, 'message': 'Appointment not found'}), 404
            
        # Get the current date from the appointment
        current_date = appointment.start_time.date()
        
        # Construct the new start time
        new_start_time = datetime.combine(current_date, datetime.min.time())
        new_start_time = new_start_time.replace(hour=hour, minute=minute)
        
        # Calculate the new end time based on the appointment duration
        duration = (appointment.end_time - appointment.start_time).total_seconds() // 60
        new_end_time = new_start_time + timedelta(minutes=duration)
        
        # Check if the new time slot is available
        room = Room.query.get(room_id)
        if not room:
            return jsonify({'success': False, 'message': 'Room not found'}), 404
            
        # Check for conflicts with other appointments
        conflicts = Appointment.query.filter(
            Appointment.id != appointment_id,
            Appointment.room_id == room_id,
            Appointment.start_time < new_end_time,
            Appointment.end_time > new_start_time
        ).all()
        
        if conflicts:
            return jsonify({'success': False, 'message': 'Time slot is already booked'}), 400
        
        # Update the appointment
        appointment.room_id = room_id
        appointment.start_time = new_start_time
        appointment.end_time = new_end_time
        
        # If appointment has setup/cleanup blocks, move those too
        setup_blocks = Appointment.query.filter_by(parent_appointment_id=appointment_id, is_setup_block=True).all()
        cleanup_blocks = Appointment.query.filter_by(parent_appointment_id=appointment_id, is_cleanup_block=True).all()
        
        for block in setup_blocks:
            block_duration = (block.end_time - block.start_time).total_seconds() // 60
            block.end_time = new_start_time
            block.start_time = block.end_time - timedelta(minutes=block_duration)
            block.room_id = room_id
            
        for block in cleanup_blocks:
            block_duration = (block.end_time - block.start_time).total_seconds() // 60
            block.start_time = new_end_time
            block.end_time = block.start_time + timedelta(minutes=block_duration)
            block.room_id = room_id
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Appointment moved successfully',
            'appointment': {
                'id': appointment.id,
                'start_time': appointment.start_time.strftime('%Y-%m-%d %H:%M'),
                'end_time': appointment.end_time.strftime('%Y-%m-%d %H:%M'),
                'room_id': appointment.room_id
            }
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
        
@api_blueprint.route('/appointments/modify-length', methods=['POST'])
def modify_appointment_length():
    """Modify the length/duration of an appointment"""
    data = request.json
    
    appointment_id = data.get('appointment_id')
    new_duration = data.get('duration')  # in minutes
    
    if not appointment_id or not new_duration:
        return jsonify({'success': False, 'message': 'Missing required parameters'}), 400
    
    try:
        new_duration = int(new_duration)
        if new_duration <= 0:
            return jsonify({'success': False, 'message': 'Invalid duration'}), 400
            
        # Get the appointment to update
        appointment = Appointment.query.get(appointment_id)
        if not appointment:
            return jsonify({'success': False, 'message': 'Appointment not found'}), 404
            
        # Calculate the new end time based on the start time and new duration
        new_end_time = appointment.start_time + timedelta(minutes=new_duration)
        
        # Check for conflicts with other appointments
        conflicts = Appointment.query.filter(
            Appointment.id != appointment_id,
            Appointment.room_id == appointment.room_id,
            Appointment.start_time < new_end_time,
            Appointment.end_time > appointment.start_time
        ).all()
        
        if conflicts:
            return jsonify({'success': False, 'message': 'New duration conflicts with other appointments'}), 400
        
        # Update the appointment
        appointment.end_time = new_end_time
        
        # If appointment has cleanup blocks, move those too
        cleanup_blocks = Appointment.query.filter_by(parent_appointment_id=appointment_id, is_cleanup_block=True).all()
        
        for block in cleanup_blocks:
            block_duration = (block.end_time - block.start_time).total_seconds() // 60
            block.start_time = new_end_time
            block.end_time = block.start_time + timedelta(minutes=block_duration)
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Appointment duration modified successfully',
            'appointment': {
                'id': appointment.id,
                'start_time': appointment.start_time.strftime('%Y-%m-%d %H:%M'),
                'end_time': appointment.end_time.strftime('%Y-%m-%d %H:%M'),
                'duration': new_duration
            }
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
        
@api_blueprint.route('/appointments/check-in', methods=['POST'])
def check_in_appointment():
    """Check in a client for an appointment"""
    data = request.json
    
    appointment_id = data.get('appointment_id')
    
    if not appointment_id:
        return jsonify({'success': False, 'message': 'Missing appointment ID'}), 400
    
    try:
        # Get the appointment to update
        appointment = Appointment.query.get(appointment_id)
        if not appointment:
            return jsonify({'success': False, 'message': 'Appointment not found'}), 404
            
        # Update the appointment status
        appointment.status = 'checked-in'
        appointment.check_in_time = datetime.now()
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Client checked in successfully',
            'appointment': {
                'id': appointment.id,
                'status': appointment.status,
                'check_in_time': appointment.check_in_time.strftime('%Y-%m-%d %H:%M:%S') if appointment.check_in_time else None
            }
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
        
@api_blueprint.route('/appointments/check-out', methods=['POST'])
def check_out_appointment():
    """Check out a client after an appointment"""
    data = request.json
    
    appointment_id = data.get('appointment_id')
    
    if not appointment_id:
        return jsonify({'success': False, 'message': 'Missing appointment ID'}), 400
    
    try:
        # Get the appointment to update
        appointment = Appointment.query.get(appointment_id)
        if not appointment:
            return jsonify({'success': False, 'message': 'Appointment not found'}), 404
            
        # Update the appointment status
        appointment.status = 'completed'
        appointment.check_out_time = datetime.now()
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Client checked out successfully',
            'appointment': {
                'id': appointment.id,
                'status': appointment.status,
                'check_out_time': appointment.check_out_time.strftime('%Y-%m-%d %H:%M:%S') if appointment.check_out_time else None
            }
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

@api_blueprint.route('/appointments/add-to-pos', methods=['POST'])
def add_appointment_to_pos():
    """Add appointment services to the POS cart for checkout"""
    data = request.json
    
    appointment_id = data.get('appointment_id')
    
    if not appointment_id:
        return jsonify({'success': False, 'message': 'Missing appointment ID'}), 400
    
    try:
        # Get the appointment and its services
        appointment = Appointment.query.get(appointment_id)
        if not appointment:
            return jsonify({'success': False, 'message': 'Appointment not found'}), 404
            
        # Get the services associated with this appointment
        appointment_services = AppointmentService.query.filter_by(appointment_id=appointment_id).all()
        
        if not appointment_services:
            return jsonify({'success': False, 'message': 'No services found for this appointment'}), 404
            
        # Create a cart session or get existing one
        cart_id = request.cookies.get('cart_id')
        if not cart_id:
            # Generate a new cart ID
            import uuid
            cart_id = str(uuid.uuid4())
            
        # Add services to the cart
        cart_items = []
        for app_service in appointment_services:
            service = Service.query.get(app_service.service_id)
            if service:
                cart_items.append({
                    'service_id': service.id,
                    'name': service.name,
                    'price': service.price,
                    'quantity': 1,
                    'appointment_id': appointment_id
                })
        
        # Store the cart in the session
        session_key = f'cart_{cart_id}'
        session[session_key] = cart_items
        
        # Mark the appointment as pending payment
        appointment.payment_status = 'pending'
        db.session.commit()
        
        # Redirect to the POS page with this client and cart
        pos_url = url_for('pos', client_id=appointment.client_id, cart_id=cart_id)
        
        return jsonify({
            'success': True,
            'message': 'Services added to cart',
            'redirect_url': pos_url,
            'cart_id': cart_id,
            'cart_items': cart_items
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

import os
import stripe
import json
import logging
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from app import db
from models import (
    Transaction, TransactionItem, Service, Package, GiftCard, 
    GiftCardTransaction, Client, User, Appointment
)
from utils import calculate_tax, format_currency

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Set up Stripe API key
stripe.api_key = os.environ.get('STRIPE_SECRET_KEY')

# Create blueprint
api = Blueprint('api', __name__, url_prefix='/api')

@api.route('/clients/search', methods=['GET'])
def search_clients():
    """API endpoint to search for clients by name"""
    term = request.args.get('term', '')
    
    if len(term) < 2:
        return jsonify({
            'clients': []
        })
    
    # Search for clients by first or last name
    clients = Client.query.filter(
        db.or_(
            Client.first_name.ilike(f'%{term}%'),
            Client.last_name.ilike(f'%{term}%')
        )
    ).order_by(Client.last_name, Client.first_name).limit(10).all()
    
    # Format the results
    results = [{
        'id': client.id,
        'first_name': client.first_name,
        'last_name': client.last_name,
        'email': client.email
    } for client in clients]
    
    return jsonify({
        'clients': results
    })

@api.route('/payment-intents', methods=['POST'])
def create_payment_intent():
    """Create a Stripe Payment Intent for processing card payments"""
    try:
        data = request.get_json()
        
        if not data or 'amount' not in data:
            return jsonify({'error': 'Amount is required'}), 400
        
        # Get parameters
        amount = data.get('amount')
        currency = data.get('currency', 'usd')
        payment_method_types = data.get('payment_method_types', ['card'])
        receipt_email = data.get('receipt_email')
        customer_id = data.get('customer_id')
        save_payment_method = data.get('save_payment_method', False)
        description = data.get('description')
        metadata = data.get('metadata', {})
        
        # Set up parameters for payment intent
        intent_params = {
            'amount': amount,
            'currency': currency,
            'payment_method_types': payment_method_types,
            'metadata': metadata
        }
        
        # Add optional parameters if provided
        if receipt_email:
            intent_params['receipt_email'] = receipt_email
        
        if customer_id:
            intent_params['customer'] = customer_id
            
        if save_payment_method:
            intent_params['setup_future_usage'] = 'off_session'
            
        if description:
            intent_params['description'] = description
        
        # Create the payment intent
        intent = stripe.PaymentIntent.create(**intent_params)
        
        return jsonify({
            'success': True,
            'client_secret': intent.client_secret,
            'id': intent.id
        })
        
    except stripe.error.StripeError as e:
        logger.error(f"Stripe error: {str(e)}")
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        logger.error(f"Error creating payment intent: {str(e)}")
        return jsonify({'error': 'An unexpected error occurred'}), 500

@api.route('/transactions', methods=['POST'])
def create_transaction():
    """Create a new transaction record"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Required fields
        client_id = data.get('client_id')
        payment_method = data.get('payment_method')
        subtotal = data.get('subtotal')
        tax = data.get('tax')
        
        if not all([client_id, payment_method, subtotal is not None, tax is not None]):
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Create transaction record
        transaction = Transaction()
        transaction.client_id = client_id
        # Assume current user is the staff for now
        # In a real app, get this from the login session
        staff_id = 1  # Default to first staff member for demo
        transaction.staff_id = staff_id
        
        # If this transaction is for an appointment, link it
        appointment_id = data.get('appointment_id')
        if appointment_id:
            transaction.appointment_id = appointment_id
        
        # Financial data
        transaction.transaction_date = datetime.utcnow()
        transaction.subtotal = subtotal
        transaction.tax = tax
        transaction.tip = data.get('tip', 0.0)
        transaction.discount = data.get('discount', 0.0) + data.get('loyalty_discount', 0.0)
        transaction.total = data.get('total')
        transaction.payment_method = payment_method
        transaction.payment_status = 'completed'
        transaction.notes = data.get('notes', '')
        
        # Store payment details as JSON
        payment_details = data.get('payment_details', {})
        if payment_details:
            transaction.payment_details = json.dumps(payment_details)
        
        # Save transaction to get ID
        db.session.add(transaction)
        db.session.flush()
        
        # Create transaction items
        items = data.get('items', [])
        for item in items:
            transaction_item = TransactionItem()
            transaction_item.transaction_id = transaction.id
            transaction_item.item_type = item.get('item_type')
            transaction_item.item_id = item.get('item_id')
            transaction_item.name = item.get('name')
            transaction_item.quantity = item.get('quantity', 1)
            transaction_item.price = item.get('price')
            transaction_item.discount = item.get('discount', 0.0)
            transaction_item.total = item.get('total')
            db.session.add(transaction_item)
        
        # Handle gift card transactions if applicable
        if payment_method == 'gift_card':
            if 'gift_card_code' in payment_details:
                # Look up gift card
                gift_card = GiftCard.query.filter_by(code=payment_details['gift_card_code']).first()
                
                if gift_card:
                    # Create gift card transaction
                    gc_transaction = GiftCardTransaction()
                    gc_transaction.gift_card_id = gift_card.id
                    gc_transaction.transaction_id = transaction.id
                    gc_transaction.amount = transaction.total
                    gc_transaction.balance_before = payment_details.get('gift_card_balance_before', 0)
                    gc_transaction.balance_after = payment_details.get('gift_card_balance_after', 0)
                    gc_transaction.transaction_type = 'redeem'
                    db.session.add(gc_transaction)
                    
                    # Update gift card balance
                    gift_card.current_balance = payment_details.get('gift_card_balance_after', 0)
        
        # Handle loyalty points if applicable
        client = Client.query.get(client_id)
        if client:
            # Deduct used points
            loyalty_points_used = data.get('loyalty_points_used', 0)
            if loyalty_points_used > 0:
                client.loyalty_points -= loyalty_points_used
            
            # Add earned points
            loyalty_points_earned = data.get('loyalty_points_earned', 0)
            if loyalty_points_earned > 0:
                client.loyalty_points += loyalty_points_earned
        
        # Commit all changes
        db.session.commit()
        
        # Return success with transaction data
        return jsonify({
            'success': True,
            'transaction': {
                'id': transaction.id,
                'timestamp': transaction.transaction_date.isoformat(),
                'subtotal': transaction.subtotal,
                'tax': transaction.tax,
                'tip': transaction.tip,
                'discount': transaction.discount,
                'total': transaction.total,
                'payment_method': transaction.payment_method,
                'payment_details': payment_details,
                'items': items,
                'loyalty_points_used': data.get('loyalty_points_used', 0),
                'loyalty_points_earned': data.get('loyalty_points_earned', 0)
            }
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating transaction: {str(e)}")
        return jsonify({'error': str(e)}), 500

@api.route('/gift-cards/verify/<code>', methods=['GET'])
def verify_gift_card(code):
    """Verify a gift card and return its balance"""
    try:
        gift_card = GiftCard.query.filter_by(code=code).first()
        
        if not gift_card:
            return jsonify({'valid': False, 'error': 'Gift card not found'}), 404
        
        if not gift_card.is_active:
            return jsonify({'valid': False, 'error': 'Gift card is inactive'}), 400
        
        if gift_card.expiry_date and gift_card.expiry_date < datetime.utcnow().date():
            return jsonify({'valid': False, 'error': 'Gift card is expired'}), 400
        
        if gift_card.current_balance <= 0:
            return jsonify({'valid': False, 'error': 'Gift card has zero balance'}), 400
        
        return jsonify({
            'valid': True,
            'code': gift_card.code,
            'balance': gift_card.current_balance,
            'initial_value': gift_card.initial_value,
            'is_digital': gift_card.is_digital,
            'expiry_date': gift_card.expiry_date.isoformat() if gift_card.expiry_date else None
        })
        
    except Exception as e:
        logger.error(f"Error verifying gift card: {str(e)}")
        return jsonify({'valid': False, 'error': 'An unexpected error occurred'}), 500

@api.route('/webhook', methods=['POST'])
def stripe_webhook():
    """Handle Stripe webhook events"""
    try:
        payload = request.data
        sig_header = request.headers.get('Stripe-Signature')
        endpoint_secret = os.environ.get('STRIPE_WEBHOOK_SECRET')
        
        if endpoint_secret and sig_header:
            # Verify webhook signature
            event = stripe.Webhook.construct_event(
                payload, sig_header, endpoint_secret
            )
        else:
            # Webhook signature verification is not enabled
            event = json.loads(payload)
        
        # Handle specific event types
        if event['type'] == 'payment_intent.succeeded':
            payment_intent = event['data']['object']
            # Handle successful payment
            logger.info(f"Payment succeeded: {payment_intent['id']}")
            
            # You might want to update transaction status here
            
        elif event['type'] == 'payment_intent.payment_failed':
            payment_intent = event['data']['object']
            # Handle failed payment
            logger.warning(f"Payment failed: {payment_intent['id']}")
            
            # You might want to update transaction status here
        
        # Return success response
        return jsonify({'status': 'success'})
        
    except stripe.error.SignatureVerificationError as e:
        logger.error(f"Invalid webhook signature: {str(e)}")
        return jsonify({'error': 'Invalid signature'}), 400
    except Exception as e:
        logger.error(f"Webhook error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@api.route('/clients/<int:client_id>/payment-methods', methods=['GET'])
def get_client_payment_methods(client_id):
    """API endpoint to get a client's saved payment methods"""
    try:
        # Get the client
        client = Client.query.get_or_404(client_id)
        
        # Check if the client has a Stripe customer ID
        if not client.stripe_customer_id:
            return jsonify({'payment_methods': []})
        
        # Get saved payment methods from Stripe
        payment_methods = stripe.PaymentMethod.list(
            customer=client.stripe_customer_id,
            type='card'
        )
        
        # Format payment methods for frontend
        formatted_methods = []
        for method in payment_methods.data:
            formatted_methods.append({
                'id': method.id,
                'card_brand': method.card.brand.title(),
                'last4': method.card.last4,
                'exp_month': method.card.exp_month,
                'exp_year': method.card.exp_year
            })
        
        return jsonify({
            'payment_methods': formatted_methods
        })
        
    except Exception as e:
        logger.error(f"Error getting payment methods: {str(e)}")
        return jsonify({'error': str(e)}), 500

# Register the blueprint in main routes.py using:
# from api_routes import api
# app.register_blueprint(api)