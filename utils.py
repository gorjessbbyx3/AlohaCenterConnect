import random
import string
import logging
from datetime import datetime
from app import app, db
from models import Notification, User
from flask_login import current_user

def calculate_tax(amount, rate=0.0825):
    """Calculate tax amount based on the given rate."""
    return round(amount * rate, 2)

def format_currency(amount):
    """Format a number as currency."""
    if amount is None:
        return "$0.00"
    
    return "${:,.2f}".format(amount)

def generate_gift_card_code(length=8):
    """Generate a unique alphanumeric code for gift cards."""
    from models import GiftCard
    
    while True:
        # Generate a random code
        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))
        
        # Check if the code already exists
        existing = GiftCard.query.filter_by(code=code).first()
        
        if not existing:
            return code

def send_notification(notification_type, title, message, related_id=None):
    """Create and send a notification to all users with spiritually-aligned language."""
    from models import User
    
    # Transform notification language to align with TLS spiritual principles
    spiritual_title = title
    spiritual_message = message
    
    # Apply spiritual language transformations based on notification type
    if notification_type == "appointment":
        spiritual_title = title.replace("Appointment", "Sacred Session")
        spiritual_title = spiritual_title.replace("booked", "aligned")
        spiritual_title = spiritual_title.replace("scheduled", "harmonized")
        spiritual_title = spiritual_title.replace("canceled", "realigned")
        
        spiritual_message = message.replace("appointment", "energy alignment session")
        spiritual_message = spiritual_message.replace("booked", "energetically scheduled")
        spiritual_message = spiritual_message.replace("scheduled", "cosmically aligned")
    
    elif notification_type == "client":
        spiritual_title = title.replace("Client", "Energy Seeker")
        spiritual_title = spiritual_title.replace("added", "welcomed to our spiritual community")
        spiritual_title = spiritual_title.replace("updated", "energetically refreshed")
        
        spiritual_message = message.replace("client", "light seeker")
        spiritual_message = message.replace("added", "joined our spiritual community")
        spiritual_message = message.replace("updated", "had their energy profile refreshed")
    
    elif notification_type == "payment":
        spiritual_title = title.replace("Payment", "Energy Exchange")
        spiritual_title = spiritual_title.replace("received", "balanced")
        
        spiritual_message = message.replace("paid", "exchanged energy valued at")
        spiritual_message = spiritual_message.replace("payment", "energetic exchange")
    
    # Get all users
    users = User.query.all()
    
    for user in users:
        notification = Notification(
            user_id=user.id,
            title=spiritual_title,
            message=spiritual_message,
            notification_type=notification_type,
            related_id=related_id
        )
        
        db.session.add(notification)
    
    try:
        db.session.commit()
        app.logger.info(f"Spiritual notification sent: {spiritual_title}")
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error creating spiritual notification: {str(e)}")

def get_unread_notifications_count():
    """Get the count of unread notifications for the current user."""
    if current_user.is_authenticated:
        return Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return 0

def get_recent_notifications(limit=5):
    """Get recent notifications for the current user."""
    if current_user.is_authenticated:
        return Notification.query.filter_by(user_id=current_user.id).order_by(
            Notification.created_at.desc()).limit(limit).all()
    return []

def create_admin_user(username, email, password):
    """Create an admin user if one doesn't exist."""
    # Check if user already exists
    user = User.query.filter_by(username=username).first()
    if not user:
        user = User(
            username=username,
            email=email,
            role='admin'
        )
        user.set_password(password)
        db.session.add(user)
        try:
            db.session.commit()
            logging.info(f"Admin user {username} created successfully.")
            return True
        except Exception as e:
            db.session.rollback()
            logging.error(f"Error creating admin user: {str(e)}")
    
    return False

# Custom Jinja2 filters
@app.template_filter('nl2br')
def nl2br_filter(text):
    """Convert newlines to HTML line breaks."""
    if text is None:
        return ""
    return text.replace('\n', '<br>')

# Make utility functions available to templates
@app.context_processor
def utility_processor():
    return {
        'calculate_tax': calculate_tax,
        'format_currency': format_currency,
        'get_unread_notifications_count': get_unread_notifications_count,
        'get_recent_notifications': get_recent_notifications,
        'now': datetime.now,
        'current_year': datetime.now().year
    }
