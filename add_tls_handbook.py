"""
Script to add the TLS Handbook to the document management system
This ensures the handbook is properly indexed and available in the documents page
"""

import os
import sys
from app import app, db
from models import Document, DocumentFolder, User
from datetime import datetime

def add_tls_handbook():
    """Add the TLS Handbook to the intake forms folder in the document system"""
    
    # Path to the handbook file
    handbook_path = 'static/uploads/documents/intake_forms/TLS_Handbook_Copy.pdf'
    
    # Verify file exists
    if not os.path.exists(handbook_path):
        print(f"Error: Could not find TLS Handbook at {handbook_path}")
        return False
    
    # Get file size
    file_size = os.path.getsize(handbook_path)
    
    # Get admin user
    admin_user = User.query.filter_by(role='admin').first()
    if not admin_user:
        # If no admin, use first user
        admin_user = User.query.first()
    
    if not admin_user:
        print("Error: No user found to associate with document")
        return False
    
    # Check if document already exists
    existing_doc = Document.query.filter_by(
        name='TLS Handbook.pdf',
        folder_type='intake_forms'
    ).first()
    
    if existing_doc:
        print("TLS Handbook already exists in the system")
        return True
    
    # Create document record
    handbook = Document(
        name='TLS Handbook.pdf',
        file_path=handbook_path,
        file_extension='pdf',
        file_size=file_size,
        folder_type='intake_forms',
        description='The complete TLS Handbook for client reference',
        created_by_id=admin_user.id
    )
    
    # Add to database
    db.session.add(handbook)
    db.session.commit()
    
    print(f"Added TLS Handbook to document management system (ID: {handbook.id})")
    return True

if __name__ == '__main__':
    with app.app_context():
        add_tls_handbook()