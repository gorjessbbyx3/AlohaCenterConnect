"""
Workshop and Class Extension Models for Group Booking System
This module extends the group booking system with features specific to classes and workshops
including instructors, materials, recurring schedules, and waitlists.
"""
from datetime import datetime
from app import db
from models import User, Client, Room

# Workshop/Class Definition Model
class Workshop(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    description = db.Column(db.Text)
    duration = db.Column(db.Integer, nullable=False)  # in minutes
    capacity = db.Column(db.Integer, nullable=False)  # Maximum number of participants
    price = db.Column(db.Float, nullable=False, default=0.0)
    workshop_type = db.Column(db.String(20), default='workshop')  # workshop, class, seminar
    materials_included = db.Column(db.Text)  # Description of materials provided
    prerequisites = db.Column(db.Text)  # Prerequisites for attending
    is_active = db.Column(db.Boolean, default=True)
    image_url = db.Column(db.String(255))  # Image for the workshop
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    sessions = db.relationship('WorkshopSession', backref='workshop', lazy=True, cascade='all, delete-orphan')

# Workshop Session Model (Individual occurrences)
class WorkshopSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    workshop_id = db.Column(db.Integer, db.ForeignKey('workshop.id'), nullable=False)
    room_id = db.Column(db.Integer, db.ForeignKey('room.id'), nullable=False)
    instructor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    max_participants = db.Column(db.Integer)  # Overrides workshop capacity if set
    current_participants = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='scheduled')  # scheduled, in-progress, completed, cancelled
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    registrations = db.relationship('WorkshopRegistration', backref='session', lazy=True, cascade='all, delete-orphan')
    waitlist_entries = db.relationship('WorkshopWaitlist', backref='session', lazy=True, cascade='all, delete-orphan')
    
    # Get available spots
    @property
    def available_spots(self):
        capacity = self.max_participants if self.max_participants else self.workshop.capacity
        return max(0, capacity - self.current_participants)
    
    # Check if full
    @property
    def is_full(self):
        return self.available_spots <= 0

# Workshop Registration Model
class WorkshopRegistration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('workshop_session.id'), nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    registration_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='registered')  # registered, cancelled, attended, no-show
    payment_status = db.Column(db.String(20), default='pending')  # pending, paid, refunded
    transaction_id = db.Column(db.Integer, db.ForeignKey('transaction.id'))
    special_needs = db.Column(db.Text)
    notes = db.Column(db.Text)
    checked_in = db.Column(db.Boolean, default=False)
    check_in_time = db.Column(db.DateTime)
    
    # Tracking email communications
    confirmation_email_sent = db.Column(db.Boolean, default=False)
    reminder_email_sent = db.Column(db.Boolean, default=False)
    
    # Relationships
    client = db.relationship('Client', backref='workshop_registrations')

# Workshop Waitlist Model
class WorkshopWaitlist(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('workshop_session.id'), nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    join_date = db.Column(db.DateTime, default=datetime.utcnow)
    priority = db.Column(db.Integer, default=0)  # Higher number = higher priority
    notes = db.Column(db.Text)
    notified = db.Column(db.Boolean, default=False)  # Whether client has been notified of availability
    notification_date = db.Column(db.DateTime)
    
    # Relationships
    client = db.relationship('Client', backref='workshop_waitlists')

# Workshop materials and requirements
class WorkshopMaterial(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    workshop_id = db.Column(db.Integer, db.ForeignKey('workshop.id'), nullable=False)
    name = db.Column(db.String(128), nullable=False)
    description = db.Column(db.Text)
    quantity_required = db.Column(db.Integer, default=1)
    provided_by_center = db.Column(db.Boolean, default=True)
    optional = db.Column(db.Boolean, default=False)
    
    # Relationships
    workshop = db.relationship('Workshop', backref='materials')

# Recurring workshop schedule pattern
class RecurringWorkshopPattern(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    workshop_id = db.Column(db.Integer, db.ForeignKey('workshop.id'), nullable=False)
    instructor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    room_id = db.Column(db.Integer, db.ForeignKey('room.id'), nullable=False)
    day_of_week = db.Column(db.Integer)  # 0=Monday, 6=Sunday
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date)  # Null means indefinite
    frequency = db.Column(db.String(20), default='weekly')  # weekly, biweekly, monthly
    active = db.Column(db.Boolean, default=True)
    
    # Relationships
    workshop = db.relationship('Workshop', backref='recurring_patterns')
    instructor = db.relationship('User')
    room = db.relationship('Room')