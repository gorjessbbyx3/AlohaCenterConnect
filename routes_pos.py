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
@app.route('/pos', methods=['GET'])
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
    
    return render_template('pos.html',
                          categories=categories,
                          services=services,
                          packages=packages,
                          active_campaigns=active_campaigns)

# API route to search for clients
@app.route('/api/clients/search', methods=['GET'])
@login_required
def search_clients():
    """Search for clients"""
    query = request.args.get('q', '')
    
    if not query or len(query) < 2:
        return jsonify([])
    
    # Search by name or email
    clients = Client.query.filter(
        (db.func.lower(Client.first_name).contains(query.lower())) |
        (db.func.lower(Client.last_name).contains(query.lower())) |
        (db.func.lower(Client.email).contains(query.lower()))
    ).limit(10).all()
    
    # Format result
    result = []
    for client in clients:
        result.append({
            'id': client.id,
            'firstName': client.first_name,
            'lastName': client.last_name,
            'email': client.email,
            'loyaltyPoints': client.loyalty_points
        })
    
    return jsonify(result)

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
    required_fields = ['firstName', 'lastName', 'email']
    for field in required_fields:
        if field not in data or not data[field]:
            return jsonify({'success': False, 'error': f'Missing required field: {field}'}), 400
    
    # Check if email already exists
    existing_client = Client.query.filter_by(email=data['email']).first()
    if existing_client:
        return jsonify({'success': False, 'error': 'Email already exists'}), 400
    
    # Create new client
    client = Client()
    client.first_name = data['firstName']
    client.last_name = data['lastName']
    client.email = data['email']
    client.phone = data.get('phone', '')
    client.address = data.get('address', '')
    client.city = data.get('city', '')
    client.state = data.get('state', '')
    client.zip_code = data.get('zipCode', '')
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
            'firstName': client.first_name,
            'lastName': client.last_name,
            'email': client.email,
            'phone': client.phone,
            'address': client.address,
            'city': client.city,
            'state': client.state,
            'zipCode': client.zip_code,
            'notes': client.notes,
            'loyaltyPoints': client.loyalty_points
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