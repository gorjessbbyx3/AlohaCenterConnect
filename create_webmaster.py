#!/usr/bin/env python3
"""
Script to create or update the webmaster account
"""

from app import app, db
from models import User
from werkzeug.security import generate_password_hash

def create_webmaster():
    """Create or update the webmaster account"""
    with app.app_context():
        # Check if webmaster already exists
        user = User.query.filter_by(username='webmaster').first()
        
        if user:
            # Update existing user
            user.password_hash = generate_password_hash('Camputer69!')
            user.role = 'admin'
            print("Updated existing webmaster account")
        else:
            # Create new user
            user = User(
                username='webmaster',
                email='webmaster@alohalight.com',
                password_hash=generate_password_hash('Camputer69!'),
                role='admin'
            )
            db.session.add(user)
            print("Created new webmaster account")
        
        db.session.commit()
        print("Webmaster account ready!")
        print("Username: webmaster")
        print("Password: Camputer69!")

if __name__ == "__main__":
    create_webmaster()