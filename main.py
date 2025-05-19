from app import app
import routes  # Import main routes
import routes_pos  # Import POS routes
import routes_pos_enhanced  # Import enhanced POS features
import routes_export  # Import export routes
import routes_group_booking  # Import group room booking routes
import routes_private_booking  # Import private room booking routes
import calendly_service_sync  # Import Calendly service sync module

# Import and register the Calendly sync blueprint
from routes_calendly_sync import calendly_sync_bp
app.register_blueprint(calendly_sync_bp)

# Import and register the Calendly service sync blueprint
import routes_calendly_service_sync

# Import and register the Stripe checkout blueprint
from routes_stripe_checkout import stripe_checkout_bp
app.register_blueprint(stripe_checkout_bp)

# Import and register the Stripe test blueprint
from routes_stripe_test import stripe_test_bp
app.register_blueprint(stripe_test_bp)

# Import and register the Onboarding tutorial blueprint
from routes_onboarding import onboarding_bp
app.register_blueprint(onboarding_bp)

# Import and register the Pet Management blueprint
from routes_pets_blueprint import pets_bp
app.register_blueprint(pets_bp)

# Import and register the Document Management blueprint
from routes_documents import documents_bp, register_documents_routes
register_documents_routes(app)

# Import newly added SpaSoft feature routes
import routes_workshops  # Import workshop management routes
import routes_intake  # Import digital intake forms routes
import routes_journey  # Import client journey tracking routes

# Initialize the Calendly service sync module with app context
with app.app_context():
    calendly_service_sync.init_calendly_service_sync()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
