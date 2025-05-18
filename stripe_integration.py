"""
Stripe Integration Module for Aloha Light Center

This module provides functions to interact with the Stripe API
for payment processing and subscription management.
"""

import os
import logging
import stripe
from datetime import datetime

# Initialize Stripe with the API key from environment variables
stripe.api_key = os.environ.get('STRIPE_SECRET_KEY')

def get_publishable_key():
    """
    Get the Stripe publishable key from environment variables.
    
    Returns:
        str: Stripe publishable key
    """
    return os.environ.get('STRIPE_PUBLISHABLE_KEY')

def create_checkout_session(items, success_url, cancel_url, client=None, metadata=None, tax_rates=None):
    """
    Create a Stripe Checkout Session for one-time payments.
    
    Args:
        items (list): List of items to be purchased
            Each item should have: name, price, quantity, description (optional)
        success_url (str): URL to redirect after successful payment
        cancel_url (str): URL to redirect if checkout is cancelled
        client (dict, optional): Client information (email, name)
        metadata (dict, optional): Additional metadata for the session
        tax_rates (list, optional): List of tax rate IDs to apply
        
    Returns:
        dict: Stripe Checkout Session object
    """
    if not stripe.api_key:
        raise ValueError("Stripe API key is missing. Please set STRIPE_SECRET_KEY environment variable.")
    
    # Prepare line items for Stripe Checkout
    line_items = []
    for item in items:
        line_item = {
            'price_data': {
                'currency': 'usd',
                'product_data': {
                    'name': item.get('name'),
                },
                'unit_amount': int(float(item.get('price')) * 100),  # Convert to cents
            },
            'quantity': item.get('quantity', 1),
        }
        
        # Add description if available
        if item.get('description'):
            line_item['price_data']['product_data']['description'] = item.get('description')
            
        # Add tax rates if available
        if tax_rates:
            line_item['tax_rates'] = tax_rates
            
        line_items.append(line_item)
    
    # Prepare session parameters
    session_params = {
        'payment_method_types': ['card'],
        'line_items': line_items,
        'mode': 'payment',
        'success_url': success_url,
        'cancel_url': cancel_url,
    }
    
    # Add customer email if available
    if client and client.get('email'):
        session_params['customer_email'] = client.get('email')
    
    # Add metadata if available
    if metadata:
        session_params['metadata'] = metadata
        
    # Create Stripe Checkout Session
    try:
        checkout_session = stripe.checkout.Session.create(**session_params)
        return checkout_session
    except Exception as e:
        logging.error(f"Error creating Stripe Checkout Session: {str(e)}")
        raise
        
def create_payment_intent(amount, currency='usd', customer=None, payment_method=None, metadata=None):
    """
    Create a Stripe Payment Intent for custom payment flows.
    
    Args:
        amount (float): Amount to charge (in dollars)
        currency (str): Currency code (default: 'usd')
        customer (str, optional): Stripe Customer ID
        payment_method (str, optional): Payment method ID
        metadata (dict, optional): Additional metadata
        
    Returns:
        dict: Stripe Payment Intent object
    """
    if not stripe.api_key:
        raise ValueError("Stripe API key is missing. Please set STRIPE_SECRET_KEY environment variable.")
    
    # Convert amount to cents (Stripe uses smallest currency unit)
    amount_in_cents = int(amount * 100)
    
    # Prepare payment intent parameters
    intent_params = {
        'amount': amount_in_cents,
        'currency': currency,
    }
    
    if customer:
        intent_params['customer'] = customer
        
    if payment_method:
        intent_params['payment_method'] = payment_method
        intent_params['confirm'] = True
        intent_params['confirmation_method'] = 'manual'
        
    if metadata:
        intent_params['metadata'] = metadata
    
    # Create the payment intent
    try:
        payment_intent = stripe.PaymentIntent.create(**intent_params)
        return payment_intent
    except Exception as e:
        logging.error(f"Error creating Stripe Payment Intent: {str(e)}")
        raise

def retrieve_checkout_session(session_id):
    """
    Retrieve a Stripe Checkout Session by ID.
    
    Args:
        session_id (str): Stripe Checkout Session ID
        
    Returns:
        dict: Stripe Checkout Session object
    """
    if not stripe.api_key:
        raise ValueError("Stripe API key is missing. Please set STRIPE_SECRET_KEY environment variable.")
    
    try:
        session = stripe.checkout.Session.retrieve(session_id)
        return session
    except Exception as e:
        logging.error(f"Error retrieving Stripe Checkout Session: {str(e)}")
        raise

def retrieve_payment_intent(intent_id):
    """
    Retrieve a Stripe Payment Intent by ID.
    
    Args:
        intent_id (str): Stripe Payment Intent ID
        
    Returns:
        dict: Stripe Payment Intent object
    """
    if not stripe.api_key:
        raise ValueError("Stripe API key is missing. Please set STRIPE_SECRET_KEY environment variable.")
    
    try:
        intent = stripe.PaymentIntent.retrieve(intent_id)
        return intent
    except Exception as e:
        logging.error(f"Error retrieving Stripe Payment Intent: {str(e)}")
        raise

def create_customer(email, name=None, phone=None, metadata=None):
    """
    Create a Stripe Customer.
    
    Args:
        email (str): Customer email
        name (str, optional): Customer name
        phone (str, optional): Customer phone
        metadata (dict, optional): Additional metadata
        
    Returns:
        dict: Stripe Customer object
    """
    if not stripe.api_key:
        raise ValueError("Stripe API key is missing. Please set STRIPE_SECRET_KEY environment variable.")
    
    # Prepare customer parameters
    customer_params = {
        'email': email,
    }
    
    if name:
        customer_params['name'] = name
        
    if phone:
        customer_params['phone'] = phone
        
    if metadata:
        customer_params['metadata'] = metadata
    
    # Create the customer
    try:
        customer = stripe.Customer.create(**customer_params)
        return customer
    except Exception as e:
        logging.error(f"Error creating Stripe Customer: {str(e)}")
        raise

def construct_event_from_webhook(payload, sig_header, webhook_secret):
    """
    Construct a Stripe Event from webhook payload.
    
    Args:
        payload (str): Request body payload
        sig_header (str): Stripe signature header
        webhook_secret (str): Stripe webhook secret
        
    Returns:
        stripe.Event: Stripe Event object
    """
    if not stripe.api_key:
        raise ValueError("Stripe API key is missing. Please set STRIPE_SECRET_KEY environment variable.")
    
    try:
        event = stripe.Webhook.construct_event(
            payload,
            sig_header,
            webhook_secret
        )
        return event
    except stripe.error.SignatureVerificationError as e:
        logging.error(f"Invalid Stripe webhook signature: {str(e)}")
        raise
    except Exception as e:
        logging.error(f"Error constructing Stripe Event from webhook: {str(e)}")
        raise

def format_stripe_timestamp(timestamp):
    """
    Format a Stripe timestamp (Unix timestamp) to a readable datetime.
    
    Args:
        timestamp (int): Stripe timestamp in seconds
        
    Returns:
        str: Formatted datetime string
    """
    dt = datetime.fromtimestamp(timestamp)
    return dt.strftime('%Y-%m-%d %H:%M:%S')