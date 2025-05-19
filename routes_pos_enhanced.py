"""
Enhanced Point of Sale Routes

This module contains additional routes for the enhanced POS system including:
- Split payments
- Tipping functionality
- Digital receipts
- Loyalty points
- POS favorites
"""

import json
import logging
from datetime import datetime
from flask import render_template, request, jsonify, session, url_for
from flask_login import login_required, current_user
import stripe

from app import app, db
from models import (
    Client, Transaction, TransactionItem, SplitPayment, 
    DigitalReceipt, POSFavorite, Service, Package
)
from email_integration import send_email
import stripe_integration

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# API route to process split payments
@app.route('/api/pos/split-payment', methods=['POST'])
@login_required
def process_split_payment():
    """Process a split payment for a transaction"""
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['transactionId', 'payments']
    for field in required_fields:
        if field not in data:
            return jsonify({'success': False, 'error': f'Missing required field: {field}'}), 400
    
    transaction_id = data['transactionId']
    payments = data['payments']
    
    # Get the transaction
    transaction = Transaction.query.get(transaction_id)
    if not transaction:
        return jsonify({'success': False, 'error': 'Transaction not found'}), 404
    
    # Validate payments sum to transaction total
    total_payments = sum(payment['amount'] for payment in payments)
    if abs(total_payments - transaction.total) > 0.01:  # Allow for small floating point differences
        return jsonify({
            'success': False, 
            'error': f'Payment amounts ({total_payments}) do not match transaction total ({transaction.total})'
        }), 400
    
    # Update transaction to indicate it's split
    transaction.is_split = True
    transaction.payment_method = 'split'
    
    # Process each payment
    for payment in payments:
        split_payment = SplitPayment()
        split_payment.transaction_id = transaction_id
        split_payment.payment_method = payment['method']
        split_payment.amount = payment['amount']
        
        # Process by payment method
        if payment['method'] == 'credit':
            try:
                # Format amount for Stripe (convert to cents)
                stripe_amount = stripe_integration.format_amount_for_stripe(payment['amount'])
                
                # Create a payment intent
                org_type = transaction.organization_type
                payment_intent_result = stripe_integration.create_payment_intent(
                    amount=stripe_amount,
                    description=f"Split payment for transaction #{transaction_id}",
                    metadata={
                        'transaction_id': str(transaction_id),
                        'split_payment': 'true'
                    },
                    organization_type=org_type
                )
                
                if not payment_intent_result['success']:
                    return jsonify({
                        'success': False, 
                        'error': f"Error creating payment intent: {payment_intent_result['error']}"
                    }), 500
                
                # Store payment intent ID
                payment_intent = payment_intent_result['intent']
                split_payment.stripe_payment_intent_id = payment_intent.id
                split_payment.payment_details = json.dumps({
                    'client_secret': payment_intent.client_secret,
                    'payment_intent_id': payment_intent.id
                })
                
            except Exception as e:
                logger.error(f"Error processing credit card split payment: {str(e)}")
                return jsonify({'success': False, 'error': str(e)}), 500
                
        elif payment['method'] == 'gift_card':
            # Gift card processing logic would go here
            split_payment.payment_details = json.dumps({
                'gift_card_id': payment.get('giftCardId')
            })
            
        # Add other payment methods as needed (cash, etc.)
        
        db.session.add(split_payment)
    
    # Set transaction payment status
    transaction.payment_status = 'completed'
    
    # Add loyalty points if applicable
    if 'loyalty_points_earned' in data:
        transaction.loyalty_points_earned = data['loyalty_points_earned']
        
        # Update client loyalty points
        client = Client.query.get(transaction.client_id)
        if client:
            client.loyalty_points += transaction.loyalty_points_earned
    
    # Commit changes
    try:
        db.session.commit()
        return jsonify({
            'success': True,
            'transaction': {
                'id': transaction.id,
                'total': transaction.total,
                'paymentStatus': transaction.payment_status,
                'loyaltyPointsEarned': transaction.loyalty_points_earned
            }
        })
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error committing split payment: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


# Add FundraisingCampaign and FundraisingDonation to imports
from models import (
    Client, Transaction, TransactionItem, SplitPayment, 
    DigitalReceipt, POSFavorite, Service, Package, FundraisingCampaign, FundraisingDonation
)

# API route to process a donation (formerly tip)
@app.route('/api/pos/add-tip', methods=['POST'])
@login_required
def add_transaction_tip():
    """Add a donation to a transaction and optionally to a fundraising campaign"""
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['transactionId', 'tipAmount']
    for field in required_fields:
        if field not in data:
            return jsonify({'success': False, 'error': f'Missing required field: {field}'}), 400
    
    transaction_id = data['transactionId']
    tip_amount = float(data['tipAmount'])
    campaign_id = data.get('campaignId')  # Optional campaign ID
    is_anonymous = data.get('isAnonymous', False)
    donation_message = data.get('message', '')
    
    # Get the transaction
    transaction = Transaction.query.get(transaction_id)
    if not transaction:
        return jsonify({'success': False, 'error': 'Transaction not found'}), 404
    
    # Add donation amount to transaction (still using tip field for compatibility)
    transaction.tip = tip_amount
    transaction.total = transaction.subtotal + transaction.tax + tip_amount - transaction.discount
    
    # If there's a donation amount, create a fundraising donation record
    if tip_amount > 0:
        # Get the client for donor information
        client = Client.query.get(transaction.client_id)
        donor_name = f"{client.first_name} {client.last_name}" if client else "Anonymous"
        donor_email = client.email if client else None
        
        # Determine which campaign to add the donation to
        target_campaign = None
        if campaign_id and campaign_id != 'general':
            # Add to specific campaign
            target_campaign = FundraisingCampaign.query.get(campaign_id)
        else:
            # Add to first active featured campaign as general donation
            target_campaign = FundraisingCampaign.query.filter_by(
                is_active=True, is_featured=True
            ).first()
        
        # Create donation if we have a valid campaign
        if target_campaign:
            donation = FundraisingDonation(
                campaign_id=target_campaign.id,
                donor_name=donor_name,
                donor_email=donor_email,
                amount=tip_amount,
                transaction_id=str(transaction.id),
                is_anonymous=is_anonymous,
                message=donation_message,
                created_at=datetime.utcnow()
            )
            db.session.add(donation)
            
            # Update campaign total
            target_campaign.current_amount += tip_amount
    
    # If this transaction has a Stripe payment intent, update it
    if transaction.payment_method == 'credit' and transaction.payment_details:
        try:
            payment_details = json.loads(transaction.payment_details)
            if 'payment_intent_id' in payment_details:
                # Format amount for Stripe (convert to cents)
                stripe_amount = stripe_integration.format_amount_for_stripe(transaction.total)
                
                # Update the payment intent
                stripe.PaymentIntent.modify(
                    payment_details['payment_intent_id'],
                    amount=stripe_amount,
                    metadata={'donation_amount': str(tip_amount)}
                )
        except Exception as e:
            logger.error(f"Error updating payment intent with donation: {str(e)}")
            return jsonify({'success': False, 'error': str(e)}), 500
    
    # Commit changes
    try:
        db.session.commit()
        return jsonify({
            'success': True,
            'transaction': {
                'id': transaction.id,
                'tip': transaction.tip,
                'total': transaction.total
            }
        })
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error adding donation: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


# API route to send digital receipt
@app.route('/api/pos/send-receipt', methods=['POST'])
@login_required
def send_digital_receipt():
    """Send a digital receipt via email or SMS"""
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['transactionId', 'receiptType', 'recipient']
    for field in required_fields:
        if field not in data:
            return jsonify({'success': False, 'error': f'Missing required field: {field}'}), 400
    
    transaction_id = data['transactionId']
    receipt_type = data['receiptType']
    recipient = data['recipient']
    
    # Get the transaction
    transaction = Transaction.query.get(transaction_id)
    if not transaction:
        return jsonify({'success': False, 'error': 'Transaction not found'}), 404
    
    # Get transaction items
    transaction_items = TransactionItem.query.filter_by(transaction_id=transaction_id).all()
    
    # Get client info
    client = Client.query.get(transaction.client_id)
    if not client:
        return jsonify({'success': False, 'error': 'Client not found'}), 404
    
    # Generate receipt content
    receipt_content = generate_receipt_html(transaction, transaction_items, client)
    
    # Create digital receipt record
    digital_receipt = DigitalReceipt()
    digital_receipt.transaction_id = transaction_id
    digital_receipt.receipt_type = receipt_type
    digital_receipt.recipient = recipient
    digital_receipt.template_used = 'standard'
    digital_receipt.content = receipt_content
    
    # Send receipt based on type
    success = False
    if receipt_type == 'email':
        # Send email receipt
        subject = f"Aloha Light Center - Receipt #{transaction.id}"
        success = send_email(
            to_email=recipient,
            subject=subject,
            html_content=receipt_content
        )
    elif receipt_type == 'sms':
        # SMS receipt would be implemented here
        # Using Twilio or similar service
        logger.warning("SMS receipts not yet implemented")
        digital_receipt.delivery_status = 'failed'
        success = False
    
    # Update delivery status based on success
    if success:
        digital_receipt.delivery_status = 'sent'
        transaction.receipt_sent = True
        transaction.receipt_email = recipient if receipt_type == 'email' else None
    else:
        digital_receipt.delivery_status = 'failed'
    
    # Save to database
    db.session.add(digital_receipt)
    
    try:
        db.session.commit()
        return jsonify({
            'success': success,
            'receipt': {
                'id': digital_receipt.id,
                'type': digital_receipt.receipt_type,
                'status': digital_receipt.delivery_status
            }
        })
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error sending receipt: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


# API routes for POS favorites
@app.route('/api/pos/favorites', methods=['GET'])
@login_required
def get_pos_favorites():
    """Get POS favorites for the current user"""
    favorites = POSFavorite.query.filter_by(staff_id=current_user.id).order_by(POSFavorite.position).all()
    
    result = []
    for favorite in favorites:
        item = {
            'id': favorite.id,
            'name': favorite.name,
            'itemType': favorite.item_type,
            'itemId': favorite.item_id,
            'position': favorite.position
        }
        
        # Add additional item details based on type
        if favorite.item_type == 'service':
            service = Service.query.get(favorite.item_id)
            if service:
                item['price'] = service.price
                item['duration'] = service.duration
                
        elif favorite.item_type == 'package':
            package = Package.query.get(favorite.item_id)
            if package:
                item['price'] = package.price
                
        result.append(item)
    
    return jsonify(result)


@app.route('/api/pos/favorites', methods=['POST'])
@login_required
def add_pos_favorite():
    """Add a new POS favorite for the current user"""
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['itemType', 'itemId', 'name']
    for field in required_fields:
        if field not in data:
            return jsonify({'success': False, 'error': f'Missing required field: {field}'}), 400
    
    # Check if already exists
    existing = POSFavorite.query.filter_by(
        staff_id=current_user.id,
        item_type=data['itemType'],
        item_id=data['itemId']
    ).first()
    
    if existing:
        return jsonify({'success': False, 'error': 'Item is already in favorites'}), 400
    
    # Get max position
    max_position = db.session.query(db.func.max(POSFavorite.position)).filter_by(
        staff_id=current_user.id
    ).scalar() or 0
    
    # Create new favorite
    favorite = POSFavorite()
    favorite.staff_id = current_user.id
    favorite.name = data['name']
    favorite.item_type = data['itemType']
    favorite.item_id = data['itemId']
    favorite.position = max_position + 1
    
    db.session.add(favorite)
    
    try:
        db.session.commit()
        return jsonify({
            'success': True,
            'favorite': {
                'id': favorite.id,
                'name': favorite.name,
                'itemType': favorite.item_type,
                'itemId': favorite.item_id,
                'position': favorite.position
            }
        })
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error adding favorite: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/pos/favorites/<int:favorite_id>', methods=['DELETE'])
@login_required
def delete_pos_favorite(favorite_id):
    """Delete a POS favorite"""
    favorite = POSFavorite.query.get(favorite_id)
    
    if not favorite:
        return jsonify({'success': False, 'error': 'Favorite not found'}), 404
    
    # Verify ownership
    if favorite.staff_id != current_user.id:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 403
    
    db.session.delete(favorite)
    
    try:
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error deleting favorite: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/pos/favorites/reorder', methods=['POST'])
@login_required
def reorder_pos_favorites():
    """Reorder POS favorites"""
    data = request.get_json()
    
    if 'favorites' not in data or not isinstance(data['favorites'], list):
        return jsonify({'success': False, 'error': 'Invalid favorites data'}), 400
    
    favorites = data['favorites']
    
    try:
        for idx, favorite_data in enumerate(favorites):
            if 'id' not in favorite_data:
                continue
                
            favorite = POSFavorite.query.get(favorite_data['id'])
            if favorite and favorite.staff_id == current_user.id:
                favorite.position = idx
        
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error reordering favorites: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


# API route for transferring cart items between clients
@app.route('/api/pos/transfer-cart', methods=['POST'])
@login_required
def transfer_cart():
    """Transfer cart items from one client to another"""
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['source_client_id', 'destination_client_id', 'cart_items']
    for field in required_fields:
        if field not in data:
            return jsonify({'success': False, 'error': f'Missing required field: {field}'}), 400
    
    source_client_id = data['source_client_id']
    destination_client_id = data['destination_client_id']
    cart_items = data['cart_items']
    
    # Verify clients exist
    source_client = Client.query.get(source_client_id)
    destination_client = Client.query.get(destination_client_id)
    
    if not source_client:
        return jsonify({'success': False, 'error': 'Source client not found'}), 404
    if not destination_client:
        return jsonify({'success': False, 'error': 'Destination client not found'}), 404
    
    # Create a cart session key for the destination client if one doesn't exist
    dest_cart_key = f"cart_{destination_client_id}"
    
    # Get destination client's current cart
    destination_cart = session.get(dest_cart_key, [])
    
    # Add items to destination cart
    for item in cart_items:
        # For each item in source cart, create a new item in destination cart
        new_item = {
            'id': item['item_id'],
            'type': item['item_type'],
            'quantity': item['quantity'],
            'price': item['price']
        }
        
        # Add additional details based on item type
        if item['item_type'] == 'service':
            service = Service.query.get(item['item_id'])
            if service:
                new_item['name'] = service.name
                new_item['duration'] = service.duration
                new_item['category_id'] = service.category_id
        
        elif item['item_type'] == 'package':
            package = Package.query.get(item['item_id'])
            if package:
                new_item['name'] = package.name
                new_item['category'] = 'packages'
        
        # Add item to destination cart
        destination_cart.append(new_item)
    
    # Save updated destination cart
    session[dest_cart_key] = destination_cart
    
    # Create a log entry of the transfer
    logger.info(f"Cart transferred from client {source_client_id} to client {destination_client_id}: {len(cart_items)} items")
    
    return jsonify({
        'success': True,
        'destination_client': {
            'id': destination_client.id,
            'name': f"{destination_client.first_name} {destination_client.last_name}",
            'cart_items': len(destination_cart)
        }
    })

# API route to redeem loyalty points
@app.route('/api/pos/redeem-points', methods=['POST'])
@login_required
def redeem_loyalty_points():
    """Redeem loyalty points for a discount"""
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['clientId', 'transactionId', 'pointsToRedeem']
    for field in required_fields:
        if field not in data:
            return jsonify({'success': False, 'error': f'Missing required field: {field}'}), 400
    
    client_id = data['clientId']
    transaction_id = data['transactionId']
    points_to_redeem = int(data['pointsToRedeem'])
    
    # Get client
    client = Client.query.get(client_id)
    if not client:
        return jsonify({'success': False, 'error': 'Client not found'}), 404
    
    # Check if client has enough points
    if client.loyalty_points < points_to_redeem:
        return jsonify({'success': False, 'error': 'Not enough loyalty points'}), 400
    
    # Get transaction
    transaction = Transaction.query.get(transaction_id)
    if not transaction:
        return jsonify({'success': False, 'error': 'Transaction not found'}), 404
    
    # Calculate discount (1 point = $0.10 discount)
    discount_amount = points_to_redeem * 0.10
    
    # Limit discount to transaction total
    if discount_amount > transaction.total:
        discount_amount = transaction.total
        points_to_redeem = int(transaction.total / 0.10)
    
    # Update transaction
    transaction.loyalty_points_redeemed = points_to_redeem
    transaction.discount += discount_amount
    transaction.total = transaction.subtotal + transaction.tax + transaction.tip - transaction.discount
    
    # Update client points
    client.loyalty_points -= points_to_redeem
    
    try:
        db.session.commit()
        return jsonify({
            'success': True,
            'pointsRedeemed': points_to_redeem,
            'discountAmount': discount_amount,
            'newTotal': transaction.total,
            'remainingPoints': client.loyalty_points
        })
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error redeeming points: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


# Helper function to generate receipt HTML
def generate_receipt_html(transaction, items, client):
    """Generate HTML receipt for a transaction"""
    receipt_html = f"""
    <html>
    <head>
        <style>
            body {{
                font-family: Arial, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 800px;
                margin: 0 auto;
                padding: 20px;
            }}
            .header {{
                text-align: center;
                margin-bottom: 20px;
            }}
            .logo {{
                max-width: 200px;
                margin-bottom: 10px;
            }}
            .receipt-info {{
                margin-bottom: 20px;
                border-bottom: 1px solid #ddd;
                padding-bottom: 10px;
            }}
            .receipt-info p {{
                margin: 5px 0;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-bottom: 20px;
            }}
            th, td {{
                padding: 10px;
                text-align: left;
                border-bottom: 1px solid #ddd;
            }}
            th {{
                background-color: #f8f8f8;
            }}
            .totals {{
                margin-left: auto;
                width: 40%;
            }}
            .totals td {{
                padding: 5px;
            }}
            .totals tr:last-child {{
                font-weight: bold;
                font-size: 1.1em;
            }}
            .footer {{
                text-align: center;
                font-size: 0.9em;
                color: #666;
                margin-top: 30px;
                border-top: 1px solid #ddd;
                padding-top: 20px;
            }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>Aloha Light Center</h1>
            <p>123 Healing Path, Honolulu, HI 96814</p>
            <p>alohalightcenter.org</p>
        </div>
        
        <div class="receipt-info">
            <h2>Receipt #{transaction.id}</h2>
            <p><strong>Date:</strong> {transaction.transaction_date.strftime('%B %d, %Y %I:%M %p')}</p>
            <p><strong>Client:</strong> {client.first_name} {client.last_name}</p>
            <p><strong>Email:</strong> {client.email}</p>
            <p><strong>Payment Method:</strong> {transaction.payment_method.title()}</p>
        </div>
        
        <table>
            <thead>
                <tr>
                    <th>Item</th>
                    <th>Quantity</th>
                    <th>Price</th>
                    <th>Total</th>
                </tr>
            </thead>
            <tbody>
    """
    
    # Add items
    for item in items:
        receipt_html += f"""
                <tr>
                    <td>{item.name}</td>
                    <td>{item.quantity}</td>
                    <td>${item.price:.2f}</td>
                    <td>${item.total:.2f}</td>
                </tr>
        """
    
    # Add totals
    receipt_html += f"""
            </tbody>
        </table>
        
        <table class="totals">
            <tr>
                <td>Subtotal:</td>
                <td>${transaction.subtotal:.2f}</td>
            </tr>
            <tr>
                <td>Tax:</td>
                <td>${transaction.tax:.2f}</td>
            </tr>
    """
    
    # Add tip if applicable
    if transaction.tip > 0:
        receipt_html += f"""
            <tr>
                <td>Tip:</td>
                <td>${transaction.tip:.2f}</td>
            </tr>
        """
    
    # Add discount if applicable
    if transaction.discount > 0:
        receipt_html += f"""
            <tr>
                <td>Discount:</td>
                <td>-${transaction.discount:.2f}</td>
            </tr>
        """
    
    # Add loyalty points if applicable
    if transaction.loyalty_points_earned > 0:
        receipt_html += f"""
            <tr>
                <td>Loyalty Points Earned:</td>
                <td>{transaction.loyalty_points_earned}</td>
            </tr>
        """
    
    if transaction.loyalty_points_redeemed > 0:
        receipt_html += f"""
            <tr>
                <td>Loyalty Points Redeemed:</td>
                <td>{transaction.loyalty_points_redeemed}</td>
            </tr>
        """
    
    # Add total
    receipt_html += f"""
            <tr>
                <td>Total:</td>
                <td>${transaction.total:.2f}</td>
            </tr>
        </table>
        
        <div class="footer">
            <p>Thank you for visiting Aloha Light Center!</p>
            <p>For appointments and inquiries: (808) 555-1234</p>
            <p>This receipt was sent electronically to help our environment.</p>
        </div>
    </body>
    </html>
    """
    
    return receipt_html