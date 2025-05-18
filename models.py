from datetime import datetime
from app import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.orm import relationship

# User model for authentication
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='staff')  # admin, staff
    preferences_json = db.Column(db.Text, default='{}')  # For user preferences including sticky notes
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    @property
    def preferences(self):
        if not self.preferences_json:
            return {}
        try:
            import json
            return json.loads(self.preferences_json)
        except:
            return {}
            
    @preferences.setter
    def preferences(self, value):
        if value is None:
            self.preferences_json = '{}'
        else:
            import json
            self.preferences_json = json.dumps(value)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# Client model for storing client information
class Client(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(64), nullable=False)
    last_name = db.Column(db.String(64), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    address = db.Column(db.String(200))
    city = db.Column(db.String(64))
    state = db.Column(db.String(20))
    zip_code = db.Column(db.String(20))
    notes = db.Column(db.Text)
    loyalty_points = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    appointments = db.relationship('Appointment', backref='client', lazy=True)
    pets = db.relationship('Pet', backref='client', lazy=True)
    transactions = db.relationship('Transaction', backref='client', lazy=True)
    intake_forms = db.relationship('IntakeForm', backref='client', lazy=True)

# Pet model for client's pets information
class Pet(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    name = db.Column(db.String(64), nullable=False)
    species = db.Column(db.String(64))
    breed = db.Column(db.String(64))
    age = db.Column(db.Integer)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Service category model
class ServiceCategory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    services = db.relationship('Service', backref='category', lazy=True)

# Service model for services offered
class Service(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    duration = db.Column(db.Integer, nullable=False)  # in minutes
    category_id = db.Column(db.Integer, db.ForeignKey('service_category.id'))
    is_active = db.Column(db.Boolean, default=True)
    calendly_event_type_id = db.Column(db.String(128))  # Store Calendly event type ID
    calendly_synced = db.Column(db.Boolean, default=False)  # Track sync status
    calendly_last_sync = db.Column(db.DateTime)  # Last sync timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    appointment_services = db.relationship('AppointmentService', backref='service', lazy=True)
    package_services = db.relationship('PackageService', backref='service', lazy=True)

# Package model for service packages
class Package(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    calendly_event_type_id = db.Column(db.String(128))  # Store Calendly event type ID
    calendly_synced = db.Column(db.Boolean, default=False)  # Track sync status
    calendly_last_sync = db.Column(db.DateTime)  # Last sync timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    package_services = db.relationship('PackageService', backref='package', lazy=True)

# PackageService junction table for many-to-many relationship
class PackageService(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    package_id = db.Column(db.Integer, db.ForeignKey('package.id'), nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey('service.id'), nullable=False)
    quantity = db.Column(db.Integer, default=1)

# Room model for tracking treatment rooms
class Room(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)
    description = db.Column(db.Text)
    capacity = db.Column(db.Integer, default=1)  # Default capacity of 1 person
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    appointments = db.relationship('Appointment', backref='room', lazy=True)

# Appointment model for scheduling
class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    room_id = db.Column(db.Integer, db.ForeignKey('room.id'))
    staff_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='scheduled')  # scheduled, checked-in, completed, cancelled
    notes = db.Column(db.Text)
    calendly_event_id = db.Column(db.String(128))
    reminder_sent = db.Column(db.Boolean, default=False)  # Track if reminder email was sent
    reminder_sent_at = db.Column(db.DateTime)  # When the reminder was sent
    reminder_status = db.Column(db.String(20))  # Status of reminder (sent, failed)
    seats_booked = db.Column(db.Integer, default=1)  # Number of seats booked in a group room
    is_group_booking = db.Column(db.Boolean, default=False)  # Whether this is a booking for a group room
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    appointment_services = db.relationship('AppointmentService', backref='appointment', lazy=True, cascade='all, delete-orphan')

# AppointmentService junction table for services in an appointment
class AppointmentService(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointment.id'), nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey('service.id'), nullable=False)
    price = db.Column(db.Float, nullable=False)  # Price at time of booking
    is_addon = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Transaction model for POS system
class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    staff_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointment.id'))
    transaction_date = db.Column(db.DateTime, default=datetime.utcnow)
    subtotal = db.Column(db.Float, nullable=False)
    tax = db.Column(db.Float, nullable=False)
    tip = db.Column(db.Float, default=0.0)
    discount = db.Column(db.Float, default=0.0)
    total = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(20), nullable=False)  # cash, credit, gift_card, split
    payment_status = db.Column(db.String(20), default='completed')  # pending, completed, refunded
    payment_details = db.Column(db.Text)  # Stores payment details as JSON string
    notes = db.Column(db.Text)
    organization_type = db.Column(db.String(20), default='nonprofit')  # nonprofit, business
    is_split = db.Column(db.Boolean, default=False)  # Whether payment was split
    loyalty_points_earned = db.Column(db.Integer, default=0)  # Points earned from this transaction
    loyalty_points_redeemed = db.Column(db.Integer, default=0)  # Points redeemed in this transaction
    receipt_sent = db.Column(db.Boolean, default=False)  # Whether receipt was sent
    receipt_email = db.Column(db.String(120))  # Email where receipt was sent
    
    # Relationships
    transaction_items = db.relationship('TransactionItem', backref='transaction', lazy=True, cascade='all, delete-orphan')

# TransactionItem model for line items in a transaction
class TransactionItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transaction.id'), nullable=False)
    item_type = db.Column(db.String(20), nullable=False)  # service, package, product, gift_card
    item_id = db.Column(db.Integer, nullable=False)
    name = db.Column(db.String(64), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    price = db.Column(db.Float, nullable=False)
    discount = db.Column(db.Float, default=0.0)
    total = db.Column(db.Float, nullable=False)

# GiftCard model
class GiftCard(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    initial_value = db.Column(db.Float, nullable=False)
    current_balance = db.Column(db.Float, nullable=False)
    is_digital = db.Column(db.Boolean, default=True)
    recipient_name = db.Column(db.String(128))
    recipient_email = db.Column(db.String(120))
    purchased_by = db.Column(db.Integer, db.ForeignKey('client.id'))
    purchase_date = db.Column(db.DateTime, default=datetime.utcnow)
    expiry_date = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    transactions = db.relationship('GiftCardTransaction', backref='gift_card', lazy=True)

# GiftCardTransaction model for tracking gift card usage
class GiftCardTransaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    gift_card_id = db.Column(db.Integer, db.ForeignKey('gift_card.id'), nullable=False)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transaction.id'))
    amount = db.Column(db.Float, nullable=False)
    balance_before = db.Column(db.Float, nullable=False)
    balance_after = db.Column(db.Float, nullable=False)
    transaction_type = db.Column(db.String(20), nullable=False)  # purchase, redeem, reload
    transaction_date = db.Column(db.DateTime, default=datetime.utcnow)
    
# SplitPayment model for handling split payments
class SplitPayment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transaction.id'), nullable=False)
    payment_method = db.Column(db.String(20), nullable=False)  # cash, credit, gift_card
    amount = db.Column(db.Float, nullable=False)
    payment_status = db.Column(db.String(20), default='completed')  # pending, completed, refunded
    payment_details = db.Column(db.Text)  # Stores payment details as JSON string
    payment_date = db.Column(db.DateTime, default=datetime.utcnow)
    stripe_payment_intent_id = db.Column(db.String(100))
    
    # Back reference to transaction
    transaction = db.relationship('Transaction', backref=db.backref('split_payments', lazy=True))

# DigitalReceipt model for tracking emailed/SMS receipts
class DigitalReceipt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transaction.id'), nullable=False)
    receipt_type = db.Column(db.String(20), nullable=False)  # email, sms, etc.
    recipient = db.Column(db.String(120), nullable=False)  # email or phone
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    delivery_status = db.Column(db.String(20), default='sent')  # sent, delivered, failed
    template_used = db.Column(db.String(50))
    content = db.Column(db.Text)  # Full content of the receipt
    
    # Back reference to transaction
    transaction = db.relationship('Transaction', backref=db.backref('digital_receipts', lazy=True))
    
# GroupRoomBooking model for tracking individual seats in group rooms
class GroupRoomBooking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    parent_appointment_id = db.Column(db.Integer, db.ForeignKey('appointment.id'), nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    seat_number = db.Column(db.Integer)  # Optional seat number within room
    status = db.Column(db.String(20), default='confirmed')  # confirmed, cancelled, checked-in
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Back reference to client
    client = db.relationship('Client', backref=db.backref('group_bookings', lazy=True))
    
# Add relationship to Appointment model after GroupRoomBooking is defined
Appointment.group_bookings = db.relationship('GroupRoomBooking', backref='parent_appointment', lazy=True, cascade='all, delete-orphan')
    
# POSFavorite model for quick access to common items
class POSFavorite(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    staff_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(64), nullable=False)
    item_type = db.Column(db.String(20), nullable=False)  # service, package, product
    item_id = db.Column(db.Integer, nullable=False)
    position = db.Column(db.Integer, default=0)  # For ordering favorites
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Grant model for non-profit tracking
class Grant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    grantor = db.Column(db.String(128), nullable=False)
    description = db.Column(db.Text)
    amount = db.Column(db.Float, nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), default='active')  # pending, active, completed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    goals = db.relationship('GrantGoal', backref='grant', lazy=True)
    accomplishments = db.relationship('GrantAccomplishment', backref='grant', lazy=True)
    testimonials = db.relationship('GrantTestimonial', backref='grant', lazy=True)

# GrantGoal model for tracking grant goals
class GrantGoal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    grant_id = db.Column(db.Integer, db.ForeignKey('grant.id'), nullable=False)
    description = db.Column(db.Text, nullable=False)
    target = db.Column(db.Float)
    current_progress = db.Column(db.Float, default=0)
    is_completed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# GrantAccomplishment model for tracking grant accomplishments
class GrantAccomplishment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    grant_id = db.Column(db.Integer, db.ForeignKey('grant.id'), nullable=False)
    description = db.Column(db.Text, nullable=False)
    date_achieved = db.Column(db.Date, nullable=False)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# GrantTestimonial model for tracking grant testimonials
class GrantTestimonial(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    grant_id = db.Column(db.Integer, db.ForeignKey('grant.id'), nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'))
    testimonial = db.Column(db.Text, nullable=False)
    testimonial_date = db.Column(db.Date, nullable=False)
    is_anonymous = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# IntakeForm model for client intake forms
class IntakeForm(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    form_type = db.Column(db.String(64), nullable=False)
    form_data = db.Column(db.JSON)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# Notification model for system notifications
class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    title = db.Column(db.String(128), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(20), nullable=False)  # appointment, system, client
    related_id = db.Column(db.Integer)  # ID of related entity (appointment, client, etc.)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# Calendly sync log for tracking synchronization activities
class CalendlySyncLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    level = db.Column(db.String(20), nullable=False)  # info, success, error, warning
    message = db.Column(db.Text, nullable=False)
    details = db.Column(db.Text)  # Additional JSON details if needed
    
# Fundraising campaign model
class FundraisingCampaign(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    description = db.Column(db.Text)
    target_amount = db.Column(db.Float, nullable=False)
    current_amount = db.Column(db.Float, default=0.0)
    start_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    end_date = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    is_featured = db.Column(db.Boolean, default=False)
    image_url = db.Column(db.String(255))
    category = db.Column(db.String(64))  # General, Community, Medical, etc.
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Campaign donors relationship
    donations = db.relationship('FundraisingDonation', backref='campaign', lazy=True, cascade="all, delete-orphan")
    
# Fundraising donation model
class FundraisingDonation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey('fundraising_campaign.id'), nullable=False)
    donor_name = db.Column(db.String(128))
    donor_email = db.Column(db.String(128))
    amount = db.Column(db.Float, nullable=False)
    transaction_id = db.Column(db.String(128))  # Optional external transaction ID (Stripe, etc.)
    is_anonymous = db.Column(db.Boolean, default=False)
    message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
