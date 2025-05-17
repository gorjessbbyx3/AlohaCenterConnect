"""
Stripe Integration Module

This module provides functions to interact with the Stripe API
for processing payments, managing charges, and handling billing.
"""

import os
import stripe
import logging
from app import app, db
from models import Transaction, TransactionItem, GiftCardTransaction
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Stripe API Configuration
STRIPE_API_KEYS = {
    'nonprofit': os.environ.get('STRIPE_SECRET_KEY'),  # Aloha Healing Center (non-profit)
    'business': os.environ.get('STRIPE_SECRET_KEY_BUSINESS')  # Aloha Center LLC (business)
}

# Publishable keys for different organizations
STRIPE_PUBLISHABLE_KEYS = {
    'nonprofit': 'pk_live_51RDuppBawBytiTLlAivvwNobT983NjlAYNkjfbjc5imY7rutc62FDSVupTsKIfs2OCFp8CXTYZahe3rZZpfWrknM00laxQXsuF',  # Aloha Healing Center (non-profit)
    'business': 'pk_live_51ROc2tPhQqJi10bIk3zBfHvZqBG8K3vzNieOt9OHmwZyKbXhzhPR1XUPfLemvvXIQfdpi2MWyto5f85vqUO7bzVl00esK974DL'   # Aloha Center LLC (business)
}

# Default to non-profit key if not specified
DEFAULT_ORGANIZATION = 'nonprofit'

# Set the default API key for server-side Stripe operations
stripe.api_key = STRIPE_API_KEYS[DEFAULT_ORGANIZATION]

def get_api_key(organization_type=None):
    """
    Get the Stripe API key for the specified organization type.
    
    Args:
        organization_type (str): 'nonprofit' or 'business'
        
    Returns:
        str: Stripe API key
    """
    org_type = organization_type or DEFAULT_ORGANIZATION
    return STRIPE_API_KEYS.get(org_type, STRIPE_API_KEYS[DEFAULT_ORGANIZATION])
    
def get_publishable_key(organization_type=None):
    """
    Get the Stripe publishable key for the specified organization type.
    
    Args:
        organization_type (str): 'nonprofit' or 'business'
        
    Returns:
        str: Stripe publishable key
    """
    org_type = organization_type or DEFAULT_ORGANIZATION
    return STRIPE_PUBLISHABLE_KEYS.get(org_type, STRIPE_PUBLISHABLE_KEYS[DEFAULT_ORGANIZATION])

def verify_stripe_credentials():
    """Verify that the Stripe API credentials are valid."""
    try:
        # Try to retrieve a Stripe resource to verify credentials
        balance = stripe.Balance.retrieve()
        if balance:
            return True
        return False
    except Exception as e:
        logger.error(f"Error verifying Stripe credentials: {str(e)}")
        return False

def create_payment_intent(amount, currency='usd', description=None, metadata=None, organization_type=None):
    """
    Create a payment intent for processing payments.
    
    Args:
        amount (int): Amount in cents
        currency (str): Three-letter ISO currency code (default: 'usd')
        description (str): Description of the payment
        metadata (dict): Additional metadata for the payment
        organization_type (str): 'nonprofit' or 'business' to determine which Stripe account to use
        
    Returns:
        dict: Created payment intent object
    """
    try:
        # Use the appropriate API key based on organization type
        api_key = get_api_key(organization_type)
        
        # Create the payment intent
        intent = stripe.PaymentIntent.create(
            amount=amount,
            currency=currency,
            description="" if description is None else str(description),
            metadata=metadata or {},
            api_key=api_key
        )
        return {'success': True, 'intent': intent}
    except Exception as e:
        logger.error(f"Error creating payment intent: {str(e)}")
        return {'success': False, 'error': str(e)}

def process_charge(amount, source, currency='usd', description=None, metadata=None):
    """
    Process a charge directly (use payment intents instead for most cases).
    
    Args:
        amount (int): Amount in cents
        source (str): Payment source ID (card, etc.)
        currency (str): Three-letter ISO currency code (default: 'usd')
        description (str): Description of the charge
        metadata (dict): Additional metadata for the charge
        
    Returns:
        dict: Processed charge object
    """
    try:
        charge = stripe.Charge.create(
            amount=amount,
            currency=currency,
            source=source,
            description="" if description is None else str(description),
            metadata=metadata or {}
        )
        return {'success': True, 'charge': charge}
    except Exception as e:
        logger.error(f"Error processing charge: {str(e)}")
        return {'success': False, 'error': str(e)}

def retrieve_charge(charge_id):
    """
    Retrieve a charge by ID.
    
    Args:
        charge_id (str): The ID of the charge to retrieve
        
    Returns:
        dict: Retrieved charge object
    """
    try:
        charge = stripe.Charge.retrieve(charge_id)
        return {'success': True, 'charge': charge}
    except Exception as e:
        logger.error(f"Error retrieving charge {charge_id}: {str(e)}")
        return {'success': False, 'error': str(e)}

def capture_charge(charge_id, amount=None):
    """
    Capture a previously authorized charge.
    
    Args:
        charge_id (str): The ID of the charge to capture
        amount (int): Amount to capture (if different from original authorization)
        
    Returns:
        dict: Captured charge object
    """
    try:
        params = {}
        if amount is not None:
            params['amount'] = amount
            
        charge = stripe.Charge.retrieve(charge_id)
        result = charge.capture(**params)
        return {'success': True, 'charge': result}
    except Exception as e:
        logger.error(f"Error capturing charge {charge_id}: {str(e)}")
        return {'success': False, 'error': str(e)}

def refund_charge(charge_id, amount=None, reason=None):
    """
    Refund a charge.
    
    Args:
        charge_id (str): The ID of the charge to refund
        amount (int): Amount to refund (if partial refund)
        reason (str): Reason for the refund (duplicate, fraudulent, requested_by_customer)
        
    Returns:
        dict: Refund object
    """
    try:
        params = {'charge': charge_id}
        if amount is not None:
            params['amount'] = amount
        if reason is not None:
            params['reason'] = reason
            
        refund = stripe.Refund.create(**params)
        return {'success': True, 'refund': refund}
    except Exception as e:
        logger.error(f"Error refunding charge {charge_id}: {str(e)}")
        return {'success': False, 'error': str(e)}

def create_customer(email, name=None, description=None, metadata=None):
    """
    Create a Stripe customer object.
    
    Args:
        email (str): Customer's email address
        name (str): Customer's full name
        description (str): Description of the customer
        metadata (dict): Additional metadata for the customer
        
    Returns:
        dict: Created customer object
    """
    try:
        params = {'email': email}
        if name:
            params['name'] = name
        if description:
            params['description'] = description
        if metadata:
            params['metadata'] = metadata
            
        customer = stripe.Customer.create(**params)
        return {'success': True, 'customer': customer}
    except Exception as e:
        logger.error(f"Error creating customer with email {email}: {str(e)}")
        return {'success': False, 'error': str(e)}

def create_product(name, description=None, type='service', metadata=None):
    """
    Create a Stripe product.
    
    Args:
        name (str): Product name
        description (str): Product description
        type (str): Product type (service, good)
        metadata (dict): Additional metadata for the product
        
    Returns:
        dict: Created product object
    """
    try:
        params = {
            'name': name,
            'type': type
        }
        if description:
            params['description'] = description
        if metadata:
            params['metadata'] = metadata
            
        product = stripe.Product.create(**params)
        return {'success': True, 'product': product}
    except Exception as e:
        logger.error(f"Error creating product {name}: {str(e)}")
        return {'success': False, 'error': str(e)}

def create_price(product_id, unit_amount, currency='usd', recurring=None, metadata=None):
    """
    Create a Stripe price for a product.
    
    Args:
        product_id (str): The ID of the product
        unit_amount (int): Price amount in cents
        currency (str): Three-letter ISO currency code (default: 'usd')
        recurring (dict): Recurring parameters for subscription pricing
        metadata (dict): Additional metadata for the price
        
    Returns:
        dict: Created price object
    """
    try:
        params = {
            'product': product_id,
            'unit_amount': unit_amount,
            'currency': currency
        }
        if recurring:
            params['recurring'] = recurring
        if metadata:
            params['metadata'] = metadata
            
        price = stripe.Price.create(**params)
        return {'success': True, 'price': price}
    except Exception as e:
        logger.error(f"Error creating price for product {product_id}: {str(e)}")
        return {'success': False, 'error': str(e)}

def create_checkout_session(line_items, success_url, cancel_url, mode='payment', metadata=None):
    """
    Create a Stripe Checkout Session.
    
    Args:
        line_items (list): List of items to purchase
        success_url (str): URL to redirect on success
        cancel_url (str): URL to redirect on cancellation
        mode (str): Checkout mode (payment, subscription, setup)
        metadata (dict): Additional metadata for the session
        
    Returns:
        dict: Created session object
    """
    try:
        params = {
            'line_items': line_items,
            'mode': mode,
            'success_url': success_url,
            'cancel_url': cancel_url
        }
        if metadata:
            params['metadata'] = metadata
            
        session = stripe.checkout.Session.create(**params)
        return {'success': True, 'session': session}
    except Exception as e:
        logger.error(f"Error creating checkout session: {str(e)}")
        return {'success': False, 'error': str(e)}

def setup_stripe_integration():
    """
    Set up the Stripe integration by verifying credentials.
    """
    if not get_api_key():
        logger.warning("Stripe API key not set. Integration disabled.")
        return False
    
    # Verify credentials
    if not verify_stripe_credentials():
        logger.error("Invalid Stripe credentials. Integration disabled.")
        return False
    
    logger.info("Stripe integration setup complete")
    return True

def format_amount_for_stripe(amount):
    """
    Convert a dollar amount to cents for Stripe.
    
    Args:
        amount (float): Amount in dollars
        
    Returns:
        int: Amount in cents
    """
    return int(amount * 100)

def format_amount_from_stripe(amount):
    """
    Convert a cents amount from Stripe to dollars.
    
    Args:
        amount (int): Amount in cents
        
    Returns:
        float: Amount in dollars
    """
    return amount / 100.0

# Terminal API integration for card-present transactions
def create_terminal_reader_connection_token():
    """
    Create a connection token for Stripe Terminal readers.
    
    Returns:
        dict: Connection token or error
    """
    try:
        connection_token = stripe.terminal.ConnectionToken.create()
        return {'success': True, 'connection_token': connection_token.secret}
    except Exception as e:
        logger.error(f"Error creating terminal connection token: {str(e)}")
        return {'success': False, 'error': str(e)}

def create_terminal_reader_payment_intent(amount, currency='usd', description=None, metadata=None, organization_type=None):
    """
    Create a payment intent specifically for Stripe Terminal readers.
    
    Args:
        amount (int): Amount in cents
        currency (str): Three-letter ISO currency code (default: 'usd')
        description (str): Description of the payment
        metadata (dict): Additional metadata for the payment
        organization_type (str): 'nonprofit' or 'business' to determine which Stripe account to use
        
    Returns:
        dict: Created payment intent object
    """
    try:
        # Use the appropriate API key based on organization type
        api_key = get_api_key(organization_type)
        
        # Create the payment intent for terminal
        safe_description = ""
        if description is not None:
            safe_description = str(description)
            
        intent = stripe.PaymentIntent.create(
            amount=amount,
            currency=currency,
            description=safe_description,
            metadata=metadata or {},
            payment_method_types=['card_present'],
            capture_method='manual',  # allows for tips to be added before capture
            api_key=api_key
        )
        return {'success': True, 'intent': intent}
    except Exception as e:
        logger.error(f"Error creating terminal payment intent: {str(e)}")
        return {'success': False, 'error': str(e)}

def process_terminal_payment(payment_intent_id, amount_tip=0):
    """
    Process a payment from a Terminal reader, with optional tip amount.
    
    Args:
        payment_intent_id (str): The ID of the payment intent to process
        amount_tip (int): Optional tip amount in cents
        
    Returns:
        dict: Result of the processing
    """
    try:
        # First retrieve the payment intent to get the current amount
        intent = stripe.PaymentIntent.retrieve(payment_intent_id)
        
        # Calculate the new amount including tip
        new_amount = intent.amount
        if amount_tip > 0:
            new_amount += amount_tip
            
            # Update the payment intent with the new amount including tip
            stripe.PaymentIntent.modify(
                payment_intent_id,
                amount=new_amount,
                metadata={'tip_amount': str(amount_tip)}
            )
        
        # Capture the payment (finalize the transaction)
        captured_intent = stripe.PaymentIntent.capture(payment_intent_id)
        
        # Return success with the captured intent
        return {
            'success': True, 
            'intent': captured_intent,
            'amount_total': format_amount_from_stripe(new_amount),
            'amount_tip': format_amount_from_stripe(amount_tip)
        }
    except Exception as e:
        logger.error(f"Error processing terminal payment: {str(e)}")
        return {'success': False, 'error': str(e)}

# Initialize the integration when the module is imported
if app.config.get('ENABLE_STRIPE', True):
    try:
        result = setup_stripe_integration()
        if result:
            logger.info("Stripe integration initialized successfully")
        else:
            logger.warning("Stripe integration initialization failed")
    except Exception as e:
        logger.error(f"Error setting up Stripe integration: {str(e)}")