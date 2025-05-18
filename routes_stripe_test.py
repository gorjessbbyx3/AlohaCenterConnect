"""
Stripe Checkout Test Routes for Aloha Light Center

This module provides routes for testing the Stripe Checkout integration.
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
import os
import logging

from app import app, db
import stripe_integration

# Create a blueprint for Stripe test routes
stripe_test_bp = Blueprint('stripe_test', __name__, url_prefix='/stripe-test')

@stripe_test_bp.route('/')
def index():
    """Render the Stripe checkout test page"""
    # Get Stripe publishable key
    stripe_publishable_key = os.environ.get('STRIPE_PUBLISHABLE_KEY')
    return render_template('stripe_checkout_test.html', stripe_publishable_key=stripe_publishable_key)

@stripe_test_bp.route('/create-session', methods=['POST'])
def create_test_session():
    """Create a test checkout session for demonstration purposes"""
    try:
        # Get JSON data from request
        data = request.get_json()
        
        # Set success and cancel URLs
        success_url = url_for('stripe_checkout.success', _external=True)
        cancel_url = url_for('stripe_checkout.cancel', _external=True)
        
        # Create test items for checkout
        test_items = [
            {
                'name': 'Light System™ Balancing',
                'price': 125.00,
                'quantity': 1,
                'description': '90-minute energy healing session'
            }
        ]
        
        # Create a test client
        test_client = {
            'email': 'test@example.com',
            'name': 'Test Client'
        }
        
        # Prepare metadata for the session
        metadata = {
            'test_mode': 'true',
            'transaction_type': 'services'
        }
        
        # Create Stripe Checkout Session
        checkout_session = stripe_integration.create_checkout_session(
            items=test_items,
            success_url=success_url,
            cancel_url=cancel_url,
            client=test_client,
            metadata=metadata
        )
        
        # Return the checkout session URL
        return jsonify({'url': checkout_session.url})
    
    except Exception as e:
        logging.error(f"Error creating test Stripe Checkout Session: {str(e)}")
        return jsonify({'error': str(e)}), 500