import os
import logging
from datetime import timedelta

from flask import Flask, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from flask_login import LoginManager, current_user
from werkzeug.middleware.proxy_fix import ProxyFix


# Configure logging
logging.basicConfig(level=logging.DEBUG)

# Set up SQLAlchemy base
class Base(DeclarativeBase):
    pass


# Initialize SQLAlchemy
db = SQLAlchemy(model_class=Base)

# Create the Flask app
app = Flask(__name__)

# Security headers
@app.after_request
def add_security_headers(response):
    response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    response.headers['Content-Security-Policy'] = "default-src 'self'"
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    return response

# Session security
app.config['SESSION_COOKIE_SECURE'] = True
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Strict'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=30)

app.secret_key = os.environ.get("SESSION_SECRET", "temporarysecretkey")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configure the database connection
# Use PostgreSQL in production, SQLite in development
if os.environ.get('REPLIT_DEPLOYMENT'):
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/aloha_light")
else:
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///aloha_light.db"
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
    "pool_timeout": 30,
    "connect_args": {} if not os.environ.get('REPLIT_DEPLOYMENT') else {
        "connect_timeout": 10,
        "application_name": "aloha_light_center"
    },
    "max_overflow": 10,
    "pool_size": 5,
    "echo": True
}
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Configure session timeout (20 minutes)
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(minutes=20)

# Initialize SQLAlchemy with app
db.init_app(app)

# Setup Flask-Login
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

# Make session permanent but respect the timeout
@app.before_request
def session_management():
    session.permanent = True
    # Auto-refresh session on each request to avoid logout during active use
    if current_user.is_authenticated:
        session.modified = True

@app.teardown_request
def session_cleanup(exception=None):
    if exception:
        db.session.rollback()
    db.session.remove()

# Import models and create tables
with app.app_context():
    import models
    db.create_all()

# Import routes
from routes import *

# User loader callback for Flask-Login
@login_manager.user_loader
def load_user(user_id):
    from models import User
    return User.query.get(int(user_id))