"""
API Routes for Aloha Light Center

This module provides API endpoints for interacting with the application
including payment processing, transactions, client search, and other data operations.
"""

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