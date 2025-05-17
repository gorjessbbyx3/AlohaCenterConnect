"""
Script to add the capacity field to the Room table
"""

from app import app, db
from sqlalchemy import text
import sqlalchemy as sa

def migrate_room_capacity():
    """Add capacity column to Room table"""
    print("Migrating Room table to add capacity field...")
    
    with app.app_context():
        # Let's use the db.create_all() approach first to ensure the model changes are reflected
        db.create_all()
        print("Database tables updated with latest model changes")
        
        # Now add the specialized rooms with capacity data
        from models import Room
        
        # Check if the rooms already exist
        group_room = Room.query.filter_by(name="Group Room").first()
        if not group_room:
            group_room = Room(
                name="Group Room",
                description="A comfortable group room with 6 chairs, perfect for small group sessions and workshops.",
                capacity=6,
                is_active=True
            )
            db.session.add(group_room)
            print("Added Group Room with capacity of 6")
        
        event_space = Room.query.filter_by(name="Event Space").first()
        if not event_space:
            event_space = Room(
                name="Event Space",
                description="Large event room for yoga and sound bowl sessions with capacity for up to 10 people.",
                capacity=10,
                is_active=True
            )
            db.session.add(event_space)
            print("Added Event Space with capacity of 10")
        
        private_suite1 = Room.query.filter_by(name="Private Suite 1").first()
        if not private_suite1:
            private_suite1 = Room(
                name="Private Suite 1",
                description="Intimate private room with space for 1-2 people, designed for one-on-one sessions.",
                capacity=2,
                is_active=True
            )
            db.session.add(private_suite1)
            print("Added Private Suite 1 with capacity of 2")
        
        private_suite2 = Room.query.filter_by(name="Private Suite 2").first()
        if not private_suite2:
            private_suite2 = Room(
                name="Private Suite 2",
                description="Cozy private room with space for 1-2 people, ideal for individual treatments.",
                capacity=2,
                is_active=True
            )
            db.session.add(private_suite2)
            print("Added Private Suite 2 with capacity of 2")
        
        # Commit the changes
        db.session.commit()
        print("New rooms with capacity data added successfully!")

if __name__ == "__main__":
    migrate_room_capacity()