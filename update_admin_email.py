"""
Script to update the admin account email to admin@aloha-center.org
Run this after starting your local application with run_local.bat
"""
import os
import sys

def update_admin_email():
    """Update the admin account email to admin@aloha-center.org"""
    try:
        # Set up the same environment as the local app
        os.environ['DATABASE_URL'] = 'sqlite:///aloha_light_local.db'
        os.environ['SESSION_SECRET'] = 'local_app_secret_key'
        os.environ['CALENDLY_ENABLED'] = 'false'
        
        # Import the app and models
        from app import app, db
        import models
        
        with app.app_context():
            # Find admin accounts
            admin_users = models.User.query.filter(
                (models.User.role == 'admin') | 
                (models.User.username.like('%admin%')) |
                (models.User.email.like('%admin%'))
            ).all()
            
            if not admin_users:
                print("No admin accounts found. Creating new admin account...")
                # Create new admin account
                new_admin = models.User(
                    username='admin',
                    email='admin@aloha-center.org',
                    role='admin'
                )
                new_admin.set_password('admin123')  # You can change this password after login
                db.session.add(new_admin)
                db.session.commit()
                print("✓ Created new admin account with email: admin@aloha-center.org")
                print("  Username: admin")
                print("  Password: admin123 (please change after first login)")
                
            else:
                # Update existing admin account(s)
                for user in admin_users:
                    old_email = user.email
                    user.email = 'admin@aloha-center.org'
                    print(f"✓ Updated admin account: {user.username}")
                    print(f"  Changed email from: {old_email}")
                    print(f"  Changed email to: admin@aloha-center.org")
                
                db.session.commit()
                print(f"✓ Successfully updated {len(admin_users)} admin account(s)")
            
            # Show all admin accounts
            print("\nCurrent admin accounts:")
            all_admins = models.User.query.filter_by(role='admin').all()
            for admin in all_admins:
                print(f"  - Username: {admin.username}, Email: {admin.email}")
                
    except Exception as e:
        print(f"Error updating admin email: {e}")
        print("Make sure you've started the local application first with run_local.bat")
        return False
        
    return True

if __name__ == "__main__":
    print("Updating admin email to admin@aloha-center.org...")
    if update_admin_email():
        print("\n✓ Admin email update completed successfully!")
    else:
        print("\n✗ Failed to update admin email")
    
    input("\nPress Enter to continue...")