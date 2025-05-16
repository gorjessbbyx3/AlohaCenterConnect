#!/usr/bin/env python3
"""
Script to generate a static version of the Flask application
"""
import os
import json
from datetime import datetime, timedelta
from flask import url_for
from app import app
from models import (
    User, Client, Pet, ServiceCategory, Service, Package, 
    Room, Appointment, Transaction, GiftCard, Grant
)

def ensure_dir(directory):
    """Create directory if it doesn't exist"""
    if not os.path.exists(directory):
        os.makedirs(directory)

def save_page(url_path, content):
    """Save HTML content to the appropriate file path"""
    # Convert URL path to a file path (e.g., /clients -> /clients/index.html)
    if url_path.endswith('/'):
        file_path = url_path + 'index.html'
    elif '.' not in os.path.basename(url_path):
        file_path = url_path + '/index.html'
    else:
        file_path = url_path
    
    # Ensure directory exists
    directory = os.path.dirname(f"static_site{file_path}")
    ensure_dir(directory)
    
    # Write the content
    with open(f"static_site{file_path}", 'w') as f:
        f.write(content)
    
    print(f"Generated: static_site{file_path}")

def main():
    """Main function to generate all static pages"""
    # Ensure the static site directory exists
    ensure_dir("static_site")
    
    # Copy static assets
    os.system("cp -r static/* static_site/")
    
    # Set up application context
    with app.app_context():
        # Create mock data for templates
        mock_data = {
            'current_user': {
                'id': 1,
                'username': 'admin',
                'email': 'admin@example.com',
                'role': 'admin'
            },
            'clients': Client.query.all(),
            'services': Service.query.all(),
            'rooms': Room.query.all(),
            'upcoming_appointments': Appointment.query.limit(5).all(),
            'active_grants': Grant.query.filter_by(status='active').all(),
            'notifications': []
        }
        
        # Generate login page (will be the entry point)
        login_html = app.jinja_env.get_template('login.html').render()
        save_page('/index.html', login_html)
        
        # Generate dashboard page with mock data
        dashboard_html = app.jinja_env.get_template('dashboard.html').render(
            current_user=mock_data['current_user'],
            upcoming_appointments=mock_data['upcoming_appointments'],
            room_status=[{'room': room, 'current_appointment': None} for room in mock_data['rooms']],
            notifications=mock_data['notifications'],
            active_grants=mock_data['active_grants'],
            today_appointments=[],
            services=mock_data['services'],
            packages=[]
        )
        save_page('/dashboard/index.html', dashboard_html)
        
        # Generate appointments page
        appointments_html = app.jinja_env.get_template('appointments.html').render(
            current_user=mock_data['current_user'],
            appointments=mock_data['upcoming_appointments'],
            rooms=mock_data['rooms'],
            clients=mock_data['clients'],
            services=mock_data['services'],
            start_date=datetime.now().date().isoformat(),
            end_date=(datetime.now() + timedelta(days=7)).date().isoformat()
        )
        save_page('/appointments/index.html', appointments_html)
        
        # Create a JSON data file for the static frontend
        api_data = {
            'clients': [
                {
                    'id': client.id,
                    'first_name': client.first_name,
                    'last_name': client.last_name,
                    'email': client.email,
                    'phone': client.phone
                } for client in mock_data['clients']
            ],
            'services': [
                {
                    'id': service.id,
                    'name': service.name,
                    'description': service.description,
                    'price': service.price,
                    'duration': service.duration,
                    'category_id': service.category_id
                } for service in mock_data['services']
            ],
            'rooms': [
                {
                    'id': room.id,
                    'name': room.name,
                    'description': room.description
                } for room in mock_data['rooms']
            ],
            'appointments': [
                {
                    'id': appt.id,
                    'client_id': appt.client_id,
                    'room_id': appt.room_id,
                    'start_time': appt.start_time.isoformat(),
                    'end_time': appt.end_time.isoformat(),
                    'status': appt.status
                } for appt in mock_data['upcoming_appointments']
            ]
        }
        
        # Save API data
        ensure_dir("static_site/api")
        with open("static_site/api/data.json", 'w') as f:
            json.dump(api_data, f, indent=2)
        
        # Create a basic README for the static site
        with open("static_site/README.md", 'w') as f:
            f.write("""# Aloha Light Center - Static Site

This is a static version of the Aloha Light Center management system. 
Since this is a static version, many dynamic features are simulated or disabled.

## Features Available in Static Version
- View dashboard (demonstration only)
- View appointments calendar (demonstration only)
- Browse clients (demonstration only)

## Note
For a fully functional version, please deploy the Flask application with a database.
""")
        
        # Create a minimal index.js to handle API calls in the static version
        ensure_dir("static_site/js")
        with open("static_site/js/static-api.js", 'w') as f:
            f.write("""// Static API handler for the static version
async function fetchStaticData(endpoint) {
    try {
        const response = await fetch('/api/data.json');
        const data = await response.json();
        return data[endpoint] || [];
    } catch (error) {
        console.error('Error fetching static data:', error);
        return [];
    }
}

// Example usage:
// fetchStaticData('clients').then(clients => console.log(clients));
""")

if __name__ == "__main__":
    main()