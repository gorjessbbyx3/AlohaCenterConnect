"""
Point of Sale Routes

This module contains all routes related to the point of sale system
"""

from datetime import datetime, timedelta
import json
import os
import logging
from flask import render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import login_required, current_user

from app import app, db
from models import (
    User, Client, ServiceCategory, Service, Package, PackageService,
    Transaction, TransactionItem, GiftCard, GiftCardTransaction
)
from utils import calculate_tax, format_currency
import stripe_integration

# POS main view
@app.route('/pos/enhanced', methods=['GET'])
@login_required
def pos_main():
    """Render the main POS view"""
    
    # Get service categories
    categories = ServiceCategory.query.filter_by(is_active=True).all()
    
    # Get services
    services = Service.query.filter_by(is_active=True).all()
    
    # Get packages
    packages = Package.query.filter_by(is_active=True).all()
    
    # Get active fundraising campaigns for donations
    from models import FundraisingCampaign
    active_campaigns = FundraisingCampaign.query.filter_by(is_active=True).all()
    
    # Load the enhanced POS template
    return render_template('pos_enhanced.html',
                          categories=categories,
                          services=services,
                          packages=packages,
                          campaigns=active_campaigns)

# API route to search for clients
@app.route('/api/clients/search', methods=['GET'])
@login_required
def search_clients():
    """Search for clients"""
    term = request.args.get('term', '')
    
    if not term or len(term) < 2:
        return jsonify({'clients': []})
    
    # Search by name, email, or phone
    clients = Client.query.filter(
        (db.func.lower(Client.first_name).contains(term.lower())) |
        (db.func.lower(Client.last_name).contains(term.lower())) |
        (db.func.lower(Client.email).contains(term.lower())) |
        (Client.phone.contains(term))
    ).limit(10).all()
    
    # Format result
    result = []
    for client in clients:
        result.append({
            'id': client.id,
            'first_name': client.first_name,
            'last_name': client.last_name,
            'email': client.email,
            'phone': client.phone,
            'loyalty_points': client.loyalty_points or 0
        })
    
    return jsonify({'clients': result})

# API route to get package details
@app.route('/api/packages/<int:package_id>', methods=['GET'])
@login_required
def get_package_details(package_id):
    """Get package details including services"""
    package = Package.query.get_or_404(package_id)
    
    # Get services in the package
    package_services = PackageService.query.filter_by(package_id=package_id).all()
    
    # Format services
    services = []
    for ps in package_services:
        service = ps.service
        services.append({
            'id': service.id,
            'name': service.name,
            'duration': service.duration,
            'quantity': ps.quantity
        })
    
    # Format result
    result = {
        'id': package.id,
        'name': package.name,
        'description': package.description,
        'price': package.price,
        'services': services
    }
    
    return jsonify(result)

# API route to create a new client via POS
@app.route('/api/pos/clients', methods=['POST'])
@login_required
def pos_create_client():
    """Create a new client from POS"""
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['first_name', 'last_name', 'phone']
    for field in required_fields:
        if field not in data or not data[field]:
            return jsonify({'success': False, 'error': f'Missing required field: {field}'}), 400
    
    # Check if email already exists (if provided)
    if data.get('email'):
        existing_client = Client.query.filter_by(email=data['email']).first()
        if existing_client:
            return jsonify({'success': False, 'error': 'Email already exists'}), 400
    
    # Create new client
    client = Client()
    client.first_name = data['first_name']
    client.last_name = data['last_name']
    client.email = data.get('email', '')
    client.phone = data['phone']
    client.address = data.get('address', '')
    client.city = data.get('city', '')
    client.state = data.get('state', '')
    client.zip_code = data.get('zip', '')
    client.notes = data.get('notes', '')
    client.loyalty_points = 0
    client.created_at = datetime.utcnow()
    
    # Save to database
    db.session.add(client)
    db.session.commit()
    
    # Return new client with all fields needed by the frontend
    return jsonify({
        'success': True,
        'client': {
            'id': client.id,
            'first_name': client.first_name,
            'last_name': client.last_name,
            'email': client.email,
            'phone': client.phone,
            'loyalty_points': client.loyalty_points
        }
    })

# API route to get client details
@app.route('/api/clients/<int:client_id>', methods=['GET'])
@login_required
def get_client_details(client_id):
    """Get client details"""
    client = Client.query.get_or_404(client_id)
    
    return jsonify({
        'id': client.id,
        'first_name': client.first_name,
        'last_name': client.last_name,
        'email': client.email,
        'phone': client.phone,
        'loyalty_points': client.loyalty_points or 0
    })

# API route to process a donation
@app.route('/api/pos/donation', methods=['POST'])
@login_required
def process_donation():
    """Process a donation and add to donor database"""
    data = request.get_json()
    
    # Validate required fields
    if 'amount' not in data or float(data['amount']) <= 0:
        return jsonify({'success': False, 'error': 'Invalid donation amount'}), 400
    
    # Get client if any
    client_id = data.get('client_id')
    client = None
    if client_id:
        client = Client.query.get(client_id)
    
    # Check if we need to add to donor database
    add_to_donor_db = data.get('add_to_donor_db', False)
    if add_to_donor_db and client:
        # Import donor model
        from models import Donor
        
        # Check if client is already a donor
        existing_donor = Donor.query.filter_by(client_id=client.id).first()
        if not existing_donor:
            # Add to donor database
            donor = Donor()
            donor.client_id = client.id
            donor.created_at = datetime.utcnow()
            db.session.add(donor)
            db.session.commit()
    
    # Add donation to a campaign if specified
    campaign_id = data.get('campaign_id')
    if campaign_id:
        # Import donation model
        from models import FundraisingCampaign, FundraisingDonation
        
        # Check if campaign exists
        campaign = FundraisingCampaign.query.get(campaign_id)
        if campaign:
            # Create donation
            donation = FundraisingDonation()
            donation.campaign_id = campaign_id
            donation.client_id = client_id
            donation.staff_id = current_user.id
            donation.amount = float(data['amount'])
            donation.is_anonymous = data.get('is_anonymous', False)
            donation.donation_date = datetime.utcnow()
            
            db.session.add(donation)
            db.session.commit()
    
    return jsonify({
        'success': True,
        'donation': {
            'amount': float(data['amount']),
            'campaign_id': campaign_id,
            'client_id': client_id,
            'is_anonymous': data.get('is_anonymous', False)
        }
    })

# API route to process transaction with full features
@app.route('/api/pos/transaction', methods=['POST'])
@login_required
def process_transaction():
    """Process a complete transaction with all POS features"""
    data = request.get_json()
    
    # Validate required fields
    if 'items' not in data or not data['items']:
        return jsonify({'success': False, 'error': 'No items in cart'}), 400
    
    # Get client if any
    client_id = data.get('client_id')
    client = None
    if client_id:
        client = Client.query.get(client_id)
    
    # Calculate subtotal
    items = data['items']
    subtotal = sum(item['price'] * item['quantity'] for item in items)
    
    # Add discount if any
    discount = float(data.get('discount', 0))
    
    # Add donation if any
    donation = float(data.get('donation', 0))
    
    # Add loyalty discount if any
    loyalty_discount = float(data.get('loyalty_discount', 0))
    
    # Calculate tax (only on taxable items)
    tax_rate = 0.04  # 4% tax rate
    taxable_subtotal = sum(
        item['price'] * item['quantity'] 
        for item in items 
        if item.get('taxable', True)
    )
    tax = taxable_subtotal * tax_rate
    
    # Calculate total
    total = subtotal + tax + donation - discount - loyalty_discount
    
    # Create transaction
    transaction = Transaction()
    transaction.client_id = client_id
    transaction.staff_id = current_user.id
    transaction.transaction_date = datetime.utcnow()
    transaction.subtotal = subtotal
    transaction.tax = tax
    transaction.discount = discount
    transaction.donation = donation
    transaction.loyalty_discount = loyalty_discount
    transaction.total = total
    transaction.payment_method = data.get('payment_method', 'card')
    transaction.payment_status = 'completed'
    transaction.organization = data.get('organization', 'llc')
    transaction.notes = data.get('notes', '')
    
    # Save transaction to get ID
    db.session.add(transaction)
    db.session.flush()
    
    # Add transaction items
    for item in items:
        transaction_item = TransactionItem()
        transaction_item.transaction_id = transaction.id
        transaction_item.item_type = item['type']
        transaction_item.item_id = item.get('id', None)
        transaction_item.name = item['name']
        transaction_item.quantity = item['quantity']
        transaction_item.price = item['price']
        transaction_item.total = item['price'] * item['quantity']
        transaction_item.taxable = item.get('taxable', True)
        
        db.session.add(transaction_item)
    
    # Handle gift cards
    for item in items:
        if item['type'] == 'gift-card':
            # Create gift card
            gift_card = GiftCard()
            gift_card.code = 'GC-' + datetime.now().strftime('%Y%m%d') + '-' + str(transaction.id)
            gift_card.initial_balance = item['price']
            gift_card.current_balance = item['price']
            gift_card.expiration_date = datetime.now() + timedelta(days=365)  # 1 year expiration
            gift_card.is_active = True
            gift_card.created_at = datetime.utcnow()
            
            db.session.add(gift_card)
            db.session.flush()
            
            # Create gift card transaction
            gift_card_transaction = GiftCardTransaction()
            gift_card_transaction.gift_card_id = gift_card.id
            gift_card_transaction.transaction_id = transaction.id
            gift_card_transaction.amount = item['price']
            gift_card_transaction.transaction_type = 'purchase'
            gift_card_transaction.created_at = datetime.utcnow()
            
            db.session.add(gift_card_transaction)
    
    # Add loyalty points if enabled
    apply_loyalty = data.get('apply_loyalty', True)
    if apply_loyalty and client:
        # Get only services that earn loyalty points
        loyalty_amount = sum(
            item['price'] * item['quantity']
            for item in items
            if item['type'] in ['service', 'package']
        )
        
        # Calculate points (1 point per dollar spent, rounded down)
        points_earned = int(loyalty_amount)
        
        # Update client loyalty points
        if points_earned > 0:
            client.loyalty_points = (client.loyalty_points or 0) + points_earned
    
    # Save all changes
    db.session.commit()
    
    return jsonify({
        'success': True,
        'transaction': {
            'id': transaction.id,
            'subtotal': subtotal,
            'tax': tax,
            'discount': discount,
            'donation': donation,
            'loyalty_discount': loyalty_discount,
            'total': total,
            'points_earned': points_earned if apply_loyalty and client else 0
        }
    })

# API route to process checkout with organization selection
@app.route('/pos/checkout_with_org', methods=['POST'])
@login_required
def pos_checkout_with_org():
    """Process checkout from POS with organization selection"""
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['clientId', 'items', 'orgType']
    for field in required_fields:
        if field not in data:
            return jsonify({'success': False, 'error': f'Missing required field: {field}'}), 400
    
    client_id = data['clientId']
    items = data['items']
    org_type = data['orgType']
    
    if not items:
        return jsonify({'success': False, 'error': 'No items in cart'}), 400
    
    # Calculate subtotal
    subtotal = sum(item['price'] * item['quantity'] for item in items)
    
    # Calculate tax
    tax_rate = 0.04  # 4% tax rate
    tax = subtotal * tax_rate
    
    # Calculate total
    total = subtotal + tax
    
    # Create transaction
    transaction = Transaction()
    transaction.client_id = client_id
    transaction.staff_id = current_user.id
    transaction.transaction_date = datetime.utcnow()
    transaction.subtotal = subtotal
    transaction.tax = tax
    transaction.total = total
    transaction.payment_method = data.get('paymentMethod', 'pending')
    transaction.payment_status = 'pending'
    transaction.notes = data.get('notes', '')
    
    # Save transaction to get ID
    db.session.add(transaction)
    db.session.flush()
    
    # Add transaction items
    for item in items:
        transaction_item = TransactionItem()
        transaction_item.transaction_id = transaction.id
        transaction_item.item_type = item['type']
        transaction_item.item_id = item['id']
        transaction_item.name = item['name']
        transaction_item.quantity = item['quantity']
        transaction_item.price = item['price']
        transaction_item.total = item['price'] * item['quantity']
        
        db.session.add(transaction_item)
    
    # Commit to database
    db.session.commit()
    
    # Redirect to checkout page
    checkout_url = url_for('client_checkout', client_id=client_id, org_type=org_type)
    checkout_url += f'?transaction_id={transaction.id}'
    
    return jsonify({
        'success': True,
        'redirectUrl': checkout_url
    })