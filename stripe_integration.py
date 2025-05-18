"""
Stripe Integration for Aloha Light Center

This module provides utility functions for interacting with the Stripe API
for payment processing, subscription management, and more.
"""

import os
import logging
import stripe
from flask import current_app

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Stripe API configuration
STRIPE_SECRET_KEY = os.environ.get('STRIPE_SECRET_KEY')
STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET')
STRIPE_PUBLISHABLE_KEY = os.environ.get('STRIPE_PUBLISHABLE_KEY')

# TODO: Add separate keys for different organization types if needed
# STRIPE_NONPROFIT_KEY = os.environ.get('STRIPE_NONPROFIT_KEY') or STRIPE_SECRET_KEY
# STRIPE_FORPROFIT_KEY = os.environ.get('STRIPE_FORPROFIT_KEY') or STRIPE_SECRET_KEY

def get_api_key(org_type='nonprofit'):
    """
    Get the appropriate Stripe API key based on organization type.
    
    Args:
        org_type (str): Organization type ('nonprofit', 'forprofit', etc.)
        
    Returns:
        str: Stripe API key
    """
    # Currently using the same key for all org types
    # This can be expanded in the future if different accounts are needed
    return STRIPE_SECRET_KEY

def get_publishable_key(org_type='nonprofit'):
    """
    Get the appropriate Stripe publishable key based on organization type.
    
    Args:
        org_type (str): Organization type ('nonprofit', 'forprofit', etc.)
        
    Returns:
        str: Stripe publishable key
    """
    # Currently using the same key for all org types
    # This can be expanded in the future if different accounts are needed
    return STRIPE_PUBLISHABLE_KEY

def format_amount_for_stripe(amount):
    """
    Format an amount for Stripe (converts dollars to cents).
    
    Args:
        amount (float): Amount in dollars
        
    Returns:
        int: Amount in cents (Stripe's required format)
    """
    return int(float(amount) * 100)

def format_amount_from_stripe(amount):
    """
    Format an amount from Stripe (converts cents to dollars).
    
    Args:
        amount (int): Amount in cents
        
    Returns:
        float: Amount in dollars
    """
    return float(amount) / 100

def create_customer(client):
    """
    Create a Stripe customer for a client.
    
    Args:
        client (Client): Client model with name and email
        
    Returns:
        str: Stripe customer ID
    """
    try:
        stripe.api_key = get_api_key()
        
        customer = stripe.Customer.create(
            name=f"{client.first_name} {client.last_name}",
            email=client.email,
            metadata={
                'client_id': client.id,
                'source': 'aloha_light_center'
            }
        )
        
        return customer.id
    except Exception as e:
        logger.error(f"Error creating Stripe customer: {str(e)}")
        raise

def create_payment_intent(amount, client_id=None, appointment_id=None, metadata=None):
    """
    Create a Stripe Payment Intent.
    
    Args:
        amount (float): Amount in dollars
        client_id (int, optional): Client ID
        appointment_id (int, optional): Appointment ID
        metadata (dict, optional): Additional metadata
        
    Returns:
        dict: Payment Intent object
    """
    try:
        stripe.api_key = get_api_key()
        
        # Prepare metadata
        meta = {
            'client_id': client_id,
            'source': 'aloha_light_center'
        }
        
        if appointment_id:
            meta['appointment_id'] = appointment_id
            
        if metadata:
            meta.update(metadata)
            
        # Create the payment intent
        intent = stripe.PaymentIntent.create(
            amount=format_amount_for_stripe(amount),
            currency='usd',
            metadata=meta,
            description="Aloha Light Center Services"
        )
        
        return intent
    except Exception as e:
        logger.error(f"Error creating payment intent: {str(e)}")
        raise

def create_subscription(customer_id, price_id, metadata=None):
    """
    Create a Stripe Subscription.
    
    Args:
        customer_id (str): Stripe customer ID
        price_id (str): Stripe price ID
        metadata (dict, optional): Additional metadata
        
    Returns:
        dict: Subscription object
    """
    try:
        stripe.api_key = get_api_key()
        
        # Prepare metadata
        meta = {
            'source': 'aloha_light_center'
        }
        
        if metadata:
            meta.update(metadata)
            
        # Create the subscription
        subscription = stripe.Subscription.create(
            customer=customer_id,
            items=[
                {
                    "price": price_id,
                },
            ],
            metadata=meta
        )
        
        return subscription
    except Exception as e:
        logger.error(f"Error creating subscription: {str(e)}")
        raise

def retrieve_subscription(subscription_id):
    """
    Retrieve a Stripe Subscription.
    
    Args:
        subscription_id (str): Stripe subscription ID
        
    Returns:
        dict: Subscription object
    """
    try:
        stripe.api_key = get_api_key()
        return stripe.Subscription.retrieve(subscription_id)
    except Exception as e:
        logger.error(f"Error retrieving subscription: {str(e)}")
        raise

def cancel_subscription(subscription_id):
    """
    Cancel a Stripe Subscription.
    
    Args:
        subscription_id (str): Stripe subscription ID
        
    Returns:
        dict: Canceled subscription object
    """
    try:
        stripe.api_key = get_api_key()
        return stripe.Subscription.delete(subscription_id)
    except Exception as e:
        logger.error(f"Error canceling subscription: {str(e)}")
        raise

def create_checkout_session(line_items, client_email=None, success_url=None, cancel_url=None, metadata=None):
    """
    Create a Stripe Checkout Session.
    
    Args:
        line_items (list): List of items to purchase
        client_email (str, optional): Client email
        success_url (str, optional): URL to redirect after successful payment
        cancel_url (str, optional): URL to redirect after canceled payment
        metadata (dict, optional): Additional metadata
        
    Returns:
        dict: Checkout Session object
    """
    try:
        stripe.api_key = get_api_key()
        
        # Prepare metadata
        meta = {
            'source': 'aloha_light_center'
        }
        
        if metadata:
            meta.update(metadata)
            
        # Create session parameters
        params = {
            'line_items': line_items,
            'mode': 'payment',
            'success_url': success_url,
            'cancel_url': cancel_url,
            'metadata': meta
        }
        
        # Add client email if provided
        if client_email:
            params['customer_email'] = client_email
            
        session = stripe.checkout.Session.create(**params)
        return session
    except Exception as e:
        logger.error(f"Error creating checkout session: {str(e)}")
        raise

def verify_webhook_signature(payload, sig_header, secret=None):
    """
    Verify the signature of a Stripe webhook.
    
    Args:
        payload (bytes): Raw request payload
        sig_header (str): Stripe signature header
        secret (str, optional): Webhook secret
        
    Returns:
        dict: Verified event
    """
    try:
        stripe.api_key = get_api_key()
        webhook_secret = secret or STRIPE_WEBHOOK_SECRET
        
        if not webhook_secret:
            logger.warning("No webhook secret found. Skipping signature verification.")
            return stripe.Webhook.construct_event(
                payload, sig_header, ""
            )
            
        return stripe.Webhook.construct_event(
            payload, sig_header, webhook_secret
        )
    except stripe.error.SignatureVerificationError as e:
        logger.error(f"Invalid signature: {str(e)}")
        raise
    except Exception as e:
        logger.error(f"Error verifying webhook: {str(e)}")
        raise