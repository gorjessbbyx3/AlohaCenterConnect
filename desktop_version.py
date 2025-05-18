"""
Aloha Light Center Desktop Application

This is a simplified version of the Aloha Light Center management system
designed to run as a desktop application on Windows.
"""
import os
import sys
import threading
import logging
import webview
from pathlib import Path
from flask import Flask, render_template, redirect, url_for, request, flash, session
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from flask_login import LoginManager, login_user, logout_user, current_user, login_required, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('AlohaDesktop')

# Get the application directory for data storage
def get_app_dir():
    """Get application data directory"""
    if getattr(sys, 'frozen', False):
        # Running as compiled executable
        base_dir = Path(sys.executable).parent
    else:
        # Running in development environment
        base_dir = Path(__file__).parent
    
    data_dir = base_dir / 'data'
    data_dir.mkdir(exist_ok=True)
    return data_dir

# Database setup
class Base(DeclarativeBase):
    pass

# Initialize Flask application
app = Flask(__name__)
app.config['SECRET_KEY'] = 'desktopappsecretkey'
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{get_app_dir() / 'aloha_center.db'}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize SQLAlchemy
db = SQLAlchemy(model_class=Base)
db.init_app(app)

# User model for authentication
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256))
    role = db.Column(db.String(20), default='staff')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

# Room model
class Room(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    capacity = db.Column(db.Integer, default=1)
    is_active = db.Column(db.Boolean, default=True)
    
# Service model
class Service(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    duration = db.Column(db.Integer, nullable=False)  # in minutes
    is_active = db.Column(db.Boolean, default=True)

# Appointment model
class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_name = db.Column(db.String(100), nullable=False)
    client_email = db.Column(db.String(120))
    client_phone = db.Column(db.String(20))
    service_id = db.Column(db.Integer, db.ForeignKey('service.id'))
    room_id = db.Column(db.Integer, db.ForeignKey('room.id'))
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='scheduled')
    notes = db.Column(db.Text)
    
    # Relationships
    service = db.relationship('Service', backref='appointments')
    room = db.relationship('Room', backref='appointments')

# Initialize login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = 'remember' in request.form
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user, remember=remember)
            flash('Login successful', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard'))
        
        flash('Invalid username or password', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Get upcoming appointments
    upcoming_appointments = Appointment.query.filter_by(status='scheduled').limit(5).all()
    rooms = Room.query.filter_by(is_active=True).all()
    
    return render_template('dashboard.html', 
                           current_user=current_user,
                           upcoming_appointments=upcoming_appointments,
                           rooms=rooms)

@app.route('/appointments')
@login_required
def appointments():
    return render_template('appointments.html', current_user=current_user)

@app.route('/services')
@login_required
def services():
    services_list = Service.query.filter_by(is_active=True).all()
    return render_template('services.html', 
                           current_user=current_user,
                           services=services_list)

@app.route('/rooms')
@login_required
def rooms():
    rooms_list = Room.query.filter_by(is_active=True).all()
    return render_template('rooms.html', 
                           current_user=current_user,
                           rooms=rooms_list)

@app.route('/setup', methods=['GET', 'POST'])
def setup():
    """First-time setup for the desktop application"""
    # Check if any users exist
    if User.query.count() > 0:
        # If users exist, redirect to login
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        if not username or not email or not password:
            flash('All fields are required', 'danger')
            return render_template('setup.html')
        
        # Create admin user
        user = User(username=username, email=email, role='admin')
        user.set_password(password)
        
        # Add initial rooms and services
        rooms = [
            Room(name='Private Room 1', description='For individual sessions', capacity=2),
            Room(name='Private Room 2', description='For individual sessions', capacity=2),
            Room(name='Group Room', description='For group sessions', capacity=6),
            Room(name='Studio Room', description='For classes and workshops', capacity=10)
        ]
        
        services = [
            Service(name='60 Minute Session', description='Standard session', price=95.0, duration=60),
            Service(name='90 Minute Session', description='Extended session', price=140.0, duration=90),
            Service(name='Group Session', description='Group healing session', price=45.0, duration=120)
        ]
        
        # Add to database
        db.session.add(user)
        for room in rooms:
            db.session.add(room)
        for service in services:
            db.session.add(service)
            
        db.session.commit()
        
        flash('Setup completed successfully! You can now log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('setup.html')

# Create database and tables
def init_database():
    """Initialize the database with tables"""
    with app.app_context():
        db.create_all()
        logger.info(f"Database initialized at {get_app_dir() / 'aloha_center.db'}")

# Start the Flask server in a thread
def start_server():
    """Start the Flask application server"""
    app.run(host='127.0.0.1', port=5000, debug=False, threaded=True)

# Main application entry point
def main():
    """Main function for the desktop application"""
    # Initialize database
    init_database()
    
    # Start Flask in a separate thread
    server_thread = threading.Thread(target=start_server)
    server_thread.daemon = True
    server_thread.start()
    
    # Create and start webview window
    logger.info("Starting Aloha Light Center desktop application")
    webview.create_window('Aloha Light Center', 'http://127.0.0.1:5000',
                         width=1200, height=800, resizable=True)
    webview.start()

if __name__ == '__main__':
    main()