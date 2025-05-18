from app import app
import routes  # Import main routes
import routes_pos  # Import POS routes
import routes_pos_enhanced  # Import enhanced POS features
import routes_calendly_sync  # Import Calendly sync routes
import routes_export  # Import export routes
import routes_stripe_checkout  # Import Stripe checkout routes
import routes_stripe_test  # Import Stripe test routes
import routes_onboarding  # Import onboarding tutorial routes
import routes_group_booking  # Import group room booking routes
import routes_private_booking  # Import private room booking routes
import routes_calendly_service_sync  # Import Calendly service sync routes
import calendly_service_sync  # Import Calendly service sync module

# Register the Calendly sync blueprint
app.register_blueprint(routes_calendly_sync.calendly_sync_bp)

# Register the Stripe checkout blueprint
from routes_stripe_checkout import stripe_checkout_bp
app.register_blueprint(stripe_checkout_bp)

# Register the Stripe test blueprint
from routes_stripe_test import stripe_test_bp
app.register_blueprint(stripe_test_bp)

# Register the Onboarding tutorial blueprint
from routes_onboarding import onboarding_bp
app.register_blueprint(onboarding_bp)

# Initialize the Calendly service sync module with app context
with app.app_context():
    calendly_service_sync.init_calendly_service_sync()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
