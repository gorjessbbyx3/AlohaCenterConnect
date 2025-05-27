from app import db
from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.orm import relationship

# User model for authentication
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='staff')  # admin, staff, practitioner
    
    # Additional properties as methods to avoid database column issues
    @property
    def employment_type(self):
        return getattr(self, '_employment_type', 'staff')
    
    @employment_type.setter
    def employment_type(self, value):
        self._employment_type = value
    
    @property
    def specialty(self):
        return getattr(self, '_specialty', None)
    
    @specialty.setter
    def specialty(self, value):
        self._specialty = value
    
    @property
    def phone(self):
        return getattr(self, '_phone', None)
    
    @phone.setter
    def phone(self, value):
        self._phone = value
    
    @property
    def profile_image_url(self):
        return getattr(self, '_profile_image_url', None)
    
    @profile_image_url.setter
    def profile_image_url(self, value):
        self._profile_image_url = value
    
    @property
    def preferences(self):
        return getattr(self, '_preferences', {})
            
    @preferences.setter
    def preferences(self, value):
        self._preferences = value or {}
            
    @property
    def schedule(self):
        return getattr(self, '_schedule', {})
            
    @schedule.setter
    def schedule(self, value):
        self._schedule = value or {}
    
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
    stripe_customer_id = db.Column(db.String(120), unique=True, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    appointments = db.relationship('Appointment', backref='client', lazy=True)
    pets = db.relationship('Pet', backref='client', lazy=True)
    transactions = db.relationship('Transaction', backref='client', lazy=True)
    intake_forms = db.relationship('IntakeForm', backref='client', lazy=True)

# Pet model for client's pets information
class Pet(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=True)
    business_id = db.Column(db.Integer, db.ForeignKey('business.id'), nullable=True)
    name = db.Column(db.String(64), nullable=False)
    species = db.Column(db.String(64))
    breed = db.Column(db.String(64))
    age = db.Column(db.Integer)
    weight = db.Column(db.Float)  # Weight in pounds
    color = db.Column(db.String(64))
    microchip_id = db.Column(db.String(64))
    is_spayed_neutered = db.Column(db.Boolean, default=False)
    light_system_history = db.Column(db.Text)  # Notes about light system treatments
    last_treatment_date = db.Column(db.DateTime)
    vaccination_status = db.Column(db.String(20), default='unknown')  # up-to-date, expired, unknown
    vaccination_expiry = db.Column(db.DateTime)
    special_needs = db.Column(db.Text)
    emergency_contact = db.Column(db.String(100))
    photo_url = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    notes = db.Column(db.Text)
    
    # Relationships
    vaccinations = db.relationship('PetVaccination', backref='pet', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Pet {self.name}>'

# Pet Vaccination Records
class PetVaccination(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    pet_id = db.Column(db.Integer, db.ForeignKey('pet.id'), nullable=False)
    type = db.Column(db.String(64), nullable=False)  # rabies, distemper, etc.
    date_administered = db.Column(db.DateTime, nullable=False)
    expiry_date = db.Column(db.DateTime, nullable=False)
    administered_by = db.Column(db.String(100))  # Vet/clinic name
    certificate_number = db.Column(db.String(64))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<PetVaccination {self.type} for Pet {self.pet_id}>'
        
    def is_valid(self):
        """Check if the vaccination is still valid."""
        return self.expiry_date > datetime.utcnow()
        
# Business model for storing business clients (for service animals, therapy animals, etc.)
class Business(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    contact_person = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    address = db.Column(db.String(200))
    city = db.Column(db.String(64))
    state = db.Column(db.String(20))
    zip_code = db.Column(db.String(20))
    business_type = db.Column(db.String(64))  # e.g., Therapy Center, Shelter, etc.
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    pets = db.relationship('Pet', backref='business', lazy=True)
    
    def __repr__(self):
        return f'<Business {self.name}>'

# Donor model for storing donor information
class Donor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(64), nullable=False)
    last_name = db.Column(db.String(64), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    address = db.Column(db.String(200))
    city = db.Column(db.String(64))
    state = db.Column(db.String(20))
    zip_code = db.Column(db.String(20))
    is_business = db.Column(db.Boolean, default=False)
    business_name = db.Column(db.String(100))
    donor_type = db.Column(db.String(50))  # individual, corporate, foundation, etc.
    tax_id = db.Column(db.String(50))  # For tax-exempt purposes
    preferred_contact_method = db.Column(db.String(20))  # email, phone, mail
    communication_preferences = db.Column(db.Text)  # JSON string of preferences
    notes = db.Column(db.Text)
    total_donations = db.Column(db.Float, default=0.0)
    first_donation_date = db.Column(db.DateTime)
    last_donation_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    donations = db.relationship('Donation', backref='donor', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Donor {self.first_name} {self.last_name}>'
    
    def update_donation_totals(self):
        """Update the donor's donation totals and dates."""
        donations = Donation.query.filter_by(donor_id=self.id).all()
        
        self.total_donations = sum(d.amount for d in donations if d.status == 'completed')
        
        if donations:
            # Get first donation date
            first_donation = min(donations, key=lambda d: d.donation_date)
            self.first_donation_date = first_donation.donation_date
            
            # Get last donation date
            last_donation = max(donations, key=lambda d: d.donation_date)
            self.last_donation_date = last_donation.donation_date

# Donation model for tracking donations
class Donation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    donor_id = db.Column(db.Integer, db.ForeignKey('donor.id'), nullable=False)
    campaign_id = db.Column(db.Integer, db.ForeignKey('fundraising_campaign.id'), nullable=True)
    amount = db.Column(db.Float, nullable=False)
    donation_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    payment_method = db.Column(db.String(50))  # credit_card, check, cash, etc.
    transaction_id = db.Column(db.String(100))  # For payment processor reference
    status = db.Column(db.String(20), default='pending')  # pending, completed, refunded, etc.
    is_recurring = db.Column(db.Boolean, default=False)
    recurring_schedule = db.Column(db.String(20))  # monthly, quarterly, annually
    is_anonymous = db.Column(db.Boolean, default=False)  # Whether donor wants to remain anonymous
    donation_type = db.Column(db.String(20))  # monetary, in-kind, service
    restricted_purpose = db.Column(db.Text)  # If donation is for a specific purpose
    matching_company = db.Column(db.String(100))  # For matching gifts
    thank_you_sent = db.Column(db.Boolean, default=False)
    tax_receipt_sent = db.Column(db.Boolean, default=False)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Donation ${self.amount} from Donor {self.donor_id}>'

# Event model for managing events and integrating with appointments
class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    start_datetime = db.Column(db.DateTime, nullable=False)
    end_datetime = db.Column(db.DateTime, nullable=False)
    location = db.Column(db.String(100))
    room_id = db.Column(db.Integer, db.ForeignKey('room.id'), nullable=True)
    max_participants = db.Column(db.Integer)
    current_participants = db.Column(db.Integer, default=0)
    event_type = db.Column(db.String(50))  # workshop, class, fundraiser, etc.
    registration_required = db.Column(db.Boolean, default=True)
    registration_deadline = db.Column(db.DateTime)
    price = db.Column(db.Float, default=0.0)
    is_public = db.Column(db.Boolean, default=True)
    event_status = db.Column(db.String(20), default='scheduled')  # scheduled, canceled, completed
    featured_image = db.Column(db.String(255))
    organizer_name = db.Column(db.String(100))
    organizer_contact = db.Column(db.String(100))
    calendly_event_type_id = db.Column(db.String(100))  # For Calendly integration
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    registrations = db.relationship('EventRegistration', backref='event', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Event {self.title}>'
    
    def get_availability(self):
        """Return available spots in the event."""
        if not self.max_participants:
            return None  # Unlimited
        return max(0, self.max_participants - self.current_participants)
    
    def is_fully_booked(self):
        """Check if the event is fully booked."""
        if not self.max_participants:
            return False  # Unlimited capacity
        return self.current_participants >= self.max_participants

# Event Registration model
class EventRegistration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'), nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=True)
    business_id = db.Column(db.Integer, db.ForeignKey('business.id'), nullable=True)
    attendee_name = db.Column(db.String(100))
    attendee_email = db.Column(db.String(120))
    attendee_phone = db.Column(db.String(20))
    registration_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='registered')  # registered, canceled, attended
    payment_status = db.Column(db.String(20), default='pending')  # pending, paid, refunded
    payment_amount = db.Column(db.Float)
    transaction_id = db.Column(db.String(100))
    special_requests = db.Column(db.Text)
    number_of_guests = db.Column(db.Integer, default=1)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<EventRegistration {self.id} for Event {self.event_id}>'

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
    
    # Calendly properties as methods to avoid database column issues
    @property
    def calendly_event_type_id(self):
        return getattr(self, '_calendly_event_type_id', None)
    
    @calendly_event_type_id.setter
    def calendly_event_type_id(self, value):
        self._calendly_event_type_id = value
    
    @property
    def calendly_synced(self):
        return getattr(self, '_calendly_synced', False)
    
    @calendly_synced.setter
    def calendly_synced(self, value):
        self._calendly_synced = value
    
    @property
    def calendly_last_sync(self):
        return getattr(self, '_calendly_last_sync', None)
    
    @calendly_last_sync.setter
    def calendly_last_sync(self, value):
        self._calendly_last_sync = value
    
    @property
    def created_at(self):
        return getattr(self, '_created_at', datetime.utcnow())
    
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
    
    # Calendly properties as methods to avoid database column issues
    @property
    def calendly_event_type_id(self):
        return getattr(self, '_calendly_event_type_id', None)
    
    @calendly_event_type_id.setter
    def calendly_event_type_id(self, value):
        self._calendly_event_type_id = value
    
    @property
    def calendly_synced(self):
        return getattr(self, '_calendly_synced', False)
    
    @calendly_synced.setter
    def calendly_synced(self, value):
        self._calendly_synced = value
    
    @property
    def calendly_last_sync(self):
        return getattr(self, '_calendly_last_sync', None)
    
    @calendly_last_sync.setter
    def calendly_last_sync(self, value):
        self._calendly_last_sync = value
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
    is_active = db.Column(db.Boolean, default=True)
    
    # Property for capacity since column doesn't exist in database yet
    @property
    def capacity(self):
        return getattr(self, '_capacity', 1)
    
    @capacity.setter
    def capacity(self, value):
        self._capacity = value
    
    @property
    def created_at(self):
        return getattr(self, '_created_at', datetime.utcnow())
    
    # Relationships
    appointments = db.relationship('Appointment', backref='room', lazy=True)

# Appointment model for scheduling
class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=True)
    room_id = db.Column(db.Integer, db.ForeignKey('room.id'))
    staff_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='scheduled')  # scheduled, checked-in, completed, cancelled
    notes = db.Column(db.Text)
    
    # Property for appointment_type since column doesn't exist in database yet
    @property
    def appointment_type(self):
        return getattr(self, '_appointment_type', 'standard')
    
    @appointment_type.setter
    def appointment_type(self, value):
        self._appointment_type = value
    
    # Properties for columns that don't exist in database yet
    @property
    def business_id(self):
        return getattr(self, '_business_id', None)
    
    @business_id.setter
    def business_id(self, value):
        self._business_id = value
    
    @property
    def pet_id(self):
        return getattr(self, '_pet_id', None)
    
    @pet_id.setter
    def pet_id(self, value):
        self._pet_id = value
    
    @property
    def event_id(self):
        return getattr(self, '_event_id', None)
    
    @event_id.setter
    def event_id(self, value):
        self._event_id = value
    
    @property
    def calendly_event_id(self):
        return getattr(self, '_calendly_event_id', None)
    
    @calendly_event_id.setter
    def calendly_event_id(self, value):
        self._calendly_event_id = value
    
    @property
    def reminder_sent(self):
        return getattr(self, '_reminder_sent', False)
    
    @reminder_sent.setter
    def reminder_sent(self, value):
        self._reminder_sent = value
    
    @property
    def reminder_sent_at(self):
        return getattr(self, '_reminder_sent_at', None)
    
    @reminder_sent_at.setter
    def reminder_sent_at(self, value):
        self._reminder_sent_at = value
    
    @property
    def reminder_status(self):
        return getattr(self, '_reminder_status', None)
    
    @reminder_status.setter
    def reminder_status(self, value):
        self._reminder_status = value
    
    @property
    def seats_booked(self):
        return getattr(self, '_seats_booked', 1)
    
    @seats_booked.setter
    def seats_booked(self, value):
        self._seats_booked = value
    
    @property
    def is_group_booking(self):
        return getattr(self, '_is_group_booking', False)
    
    @is_group_booking.setter
    def is_group_booking(self, value):
        self._is_group_booking = value
    
    @property
    def is_setup_block(self):
        return getattr(self, '_is_setup_block', False)
    
    @is_setup_block.setter
    def is_setup_block(self, value):
        self._is_setup_block = value
    
    @property
    def is_cleanup_block(self):
        return getattr(self, '_is_cleanup_block', False)
    
    @is_cleanup_block.setter
    def is_cleanup_block(self, value):
        self._is_cleanup_block = value
    
    @property
    def exclude_from_invoice(self):
        return getattr(self, '_exclude_from_invoice', False)
    
    @exclude_from_invoice.setter
    def exclude_from_invoice(self, value):
        self._exclude_from_invoice = value
    
    @property
    def parent_appointment_id(self):
        return getattr(self, '_parent_appointment_id', None)
    
    @parent_appointment_id.setter
    def parent_appointment_id(self, value):
        self._parent_appointment_id = value
    
    @property
    def created_at(self):
        return getattr(self, '_created_at', datetime.utcnow())
    
    # Relationships
    appointment_services = db.relationship('AppointmentService', backref='appointment', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Appointment {self.id} ({self.status})>'
    
    @property
    def is_pet_appointment(self):
        """Check if this is an appointment for a pet."""
        return self.pet_id is not None
        
    @property
    def payment_status(self):
        """Calculate the payment status based on transactions.
        Returns 'paid', 'partial', or 'unpaid'
        """
        # Get all transactions associated with this appointment
        transactions = Transaction.query.filter_by(appointment_id=self.id).all()
        
        if not transactions:
            return 'unpaid'
            
        # Check for completed transactions (not refunded)
        completed_transactions = [t for t in transactions if t.payment_status == 'completed']
        
        if not completed_transactions:
            return 'unpaid'
            
        # Calculate the total amount paid
        total_paid = sum(t.total for t in completed_transactions)
        
        # Calculate the total amount that should be paid based on appointment services
        services_total = 0
        for service in self.appointment_services:
            services_total += service.price
            
        # If no services are associated, use a default amount estimation
        if services_total == 0 and self.appointment_services:
            services_total = sum(svc.service.price for svc in self.appointment_services if svc.service)
            
        # Consider it paid if there's a completed transaction and the amount is close to the services total
        if total_paid >= services_total * 0.95:  # 95% or more of the expected total is paid
            return 'paid'
        elif total_paid > 0:
            return 'partial'
        else:
            return 'unpaid'
    
    @property
    def is_event_appointment(self):
        """Check if this is related to an event."""
        return self.event_id is not None
        
    @property
    def is_light_system_treatment(self):
        """Check if this is a light system treatment."""
        return self.appointment_type == 'light_system'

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


# Document Management models
class DocumentFolder(db.Model):
    """Folder for organizing documents"""
    __tablename__ = 'document_folder'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    parent_id = db.Column(db.Integer, db.ForeignKey('document_folder.id'))
    created_by_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Relationships
    parent = db.relationship('DocumentFolder', remote_side=[id], backref='subfolders')
    documents = db.relationship('Document', back_populates='folder')
    created_by = db.relationship('User')
    
class Document(db.Model):
    """Document file model"""
    __tablename__ = 'document'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    file_extension = db.Column(db.String(10))
    file_size = db.Column(db.Integer)  # size in bytes
    folder_id = db.Column(db.Integer, db.ForeignKey('document_folder.id'))
    folder_type = db.Column(db.String(50))  # For system folders like 'intake_forms'
    description = db.Column(db.Text)
    created_by_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    # Relationships
    folder = db.relationship('DocumentFolder', back_populates='documents')
    created_by = db.relationship('User')
