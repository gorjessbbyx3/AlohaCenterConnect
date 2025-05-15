from app import app
import routes  # Import main routes
import routes_pos  # Import POS routes

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
