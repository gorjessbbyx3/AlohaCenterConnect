import random
import string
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
    """Create and send a notification to all users."""
    from models import User
    
    # Get all users
    users = User.query.all()
    
    for user in users:
        notification = Notification(
            user_id=user.id,
            title=title,
            message=message,
            notification_type=notification_type,
            related_id=related_id
        )
        
        db.session.add(notification)
    
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error creating notification: {str(e)}")

def get_unread_notifications_count():
    """Get the count of unread notifications for the current user."""
    if current_user.is_authenticated:
        return Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return 0

# Make utility functions available to templates
@app.context_processor
def utility_processor():
    return {
        'calculate_tax': calculate_tax,
        'format_currency': format_currency,
        'get_unread_notifications_count': get_unread_notifications_count,
        'now': datetime.now
    }
