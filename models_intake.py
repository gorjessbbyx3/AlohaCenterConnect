"""
Digital Intake Forms System for Client Information Collection
This module provides models for digital intake forms and client submissions
"""
from datetime import datetime
import json
from app import db
from models import Client

# Form template model
class IntakeFormTemplate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    description = db.Column(db.Text)
    form_fields = db.Column(db.Text, nullable=False)  # JSON string of fields and properties
    is_active = db.Column(db.Boolean, default=True)
    is_required = db.Column(db.Boolean, default=False)  # Whether this form is required for all clients
    validity_days = db.Column(db.Integer, default=365)  # How many days before form needs to be updated
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    service_categories = db.Column(db.Text)  # JSON array of service category IDs this form applies to
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    submissions = db.relationship('IntakeFormSubmission', backref='template', lazy=True)
    
    # Helper methods to handle JSON data
    def get_fields(self):
        """Get form fields as a dictionary"""
        if self.form_fields:
            return json.loads(self.form_fields)
        return []
    
    def set_fields(self, fields):
        """Set form fields from a dictionary"""
        self.form_fields = json.dumps(fields)
    
    def get_service_categories(self):
        """Get service categories as a list"""
        if self.service_categories:
            return json.loads(self.service_categories)
        return []
    
    def set_service_categories(self, categories):
        """Set service categories from a list"""
        self.service_categories = json.dumps(categories)

# Form submission model
class IntakeFormSubmission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(db.Integer, db.ForeignKey('intake_form_template.id'), nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    submission_data = db.Column(db.Text, nullable=False)  # JSON string of form answers
    ip_address = db.Column(db.String(45))  # Store IP for audit purposes
    user_agent = db.Column(db.String(255))  # Store browser/device info
    is_complete = db.Column(db.Boolean, default=False)  # Whether all required fields are filled
    submission_date = db.Column(db.DateTime, default=datetime.utcnow)
    expires_on = db.Column(db.DateTime)  # When this submission expires and needs to be renewed
    signature = db.Column(db.Text)  # Client signature (can be image data or typed name)
    signature_date = db.Column(db.DateTime)
    staff_reviewed = db.Column(db.Boolean, default=False)  # Whether staff has reviewed this submission
    reviewed_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    review_date = db.Column(db.DateTime)
    review_notes = db.Column(db.Text)
    
    # Relationships
    client = db.relationship('Client', backref='intake_submissions')
    reviewer = db.relationship('User', foreign_keys=[reviewed_by])
    
    # Helper methods to handle JSON data
    def get_data(self):
        """Get submission data as a dictionary"""
        if self.submission_data:
            return json.loads(self.submission_data)
        return {}
    
    def set_data(self, data):
        """Set submission data from a dictionary"""
        self.submission_data = json.dumps(data)
    
    def is_valid(self):
        """Check if the submission is still valid or expired"""
        if not self.expires_on:
            return True
        return self.expires_on > datetime.utcnow()

# Form field types and validations
class FormFieldType:
    TEXT = 'text'
    TEXTAREA = 'textarea'
    SELECT = 'select'
    MULTISELECT = 'multiselect'
    CHECKBOX = 'checkbox'
    RADIO = 'radio'
    DATE = 'date'
    EMAIL = 'email'
    PHONE = 'phone'
    NUMBER = 'number'
    FILE = 'file'
    SIGNATURE = 'signature'
    HEADING = 'heading'
    PARAGRAPH = 'paragraph'
    
    @classmethod
    def get_all_types(cls):
        """Get all available field types"""
        return [
            cls.TEXT, cls.TEXTAREA, cls.SELECT, cls.MULTISELECT, 
            cls.CHECKBOX, cls.RADIO, cls.DATE, cls.EMAIL, 
            cls.PHONE, cls.NUMBER, cls.FILE, cls.SIGNATURE,
            cls.HEADING, cls.PARAGRAPH
        ]

# Form invitation for clients to complete forms
class IntakeFormInvitation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    template_id = db.Column(db.Integer, db.ForeignKey('intake_form_template.id'), nullable=False)
    sent_date = db.Column(db.DateTime, default=datetime.utcnow)
    expiry_date = db.Column(db.DateTime)  # When invitation expires
    token = db.Column(db.String(128), nullable=False, unique=True)  # Unique token for form access
    sent_to_email = db.Column(db.String(128))
    is_completed = db.Column(db.Boolean, default=False)
    completed_date = db.Column(db.DateTime)
    reminder_sent = db.Column(db.Boolean, default=False)
    reminder_date = db.Column(db.DateTime)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    
    # Relationships
    client = db.relationship('Client', backref='form_invitations')
    template = db.relationship('IntakeFormTemplate')
    sender = db.relationship('User', foreign_keys=[created_by])
    
    def is_expired(self):
        """Check if invitation has expired"""
        if not self.expiry_date:
            return False
        return self.expiry_date < datetime.utcnow()

# Client document form that combines multiple intake forms
class ClientDocumentPackage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    description = db.Column(db.Text)
    template_ids = db.Column(db.Text, nullable=False)  # JSON array of form template IDs
    is_active = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    creator = db.relationship('User', foreign_keys=[created_by])
    
    def get_template_ids(self):
        """Get template IDs as a list"""
        if self.template_ids:
            return json.loads(self.template_ids)
        return []
    
    def set_template_ids(self, template_ids):
        """Set template IDs from a list"""
        self.template_ids = json.dumps(template_ids)

# Package invitation for clients
class DocumentPackageInvitation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    package_id = db.Column(db.Integer, db.ForeignKey('client_document_package.id'), nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    sent_date = db.Column(db.DateTime, default=datetime.utcnow)
    expiry_date = db.Column(db.DateTime)
    token = db.Column(db.String(128), nullable=False, unique=True)
    sent_to_email = db.Column(db.String(128))
    is_completed = db.Column(db.Boolean, default=False)
    percent_completed = db.Column(db.Integer, default=0)  # Percentage of forms completed
    completed_date = db.Column(db.DateTime)
    reminder_sent = db.Column(db.Boolean, default=False)
    reminder_date = db.Column(db.DateTime)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    
    # Relationships
    package = db.relationship('ClientDocumentPackage')
    client = db.relationship('Client', backref='package_invitations')
    sender = db.relationship('User', foreign_keys=[created_by])