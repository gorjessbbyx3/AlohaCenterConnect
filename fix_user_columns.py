#!/usr/bin/env python3
"""
Script to add missing columns to the User table
This fixes the database schema issues by adding the columns that the model expects
"""

import os
import sqlite3
from app import app, db
from models import User

def add_missing_columns():
    """Add missing columns to User table if they don't exist"""
    
    # Check if we're using SQLite (for development) or PostgreSQL (for production)
    database_url = os.environ.get("DATABASE_URL", "")
    
    if database_url.startswith("sqlite"):
        # SQLite approach
        db_path = database_url.replace("sqlite:///", "")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get existing columns
        cursor.execute("PRAGMA table_info(user)")
        existing_columns = [row[1] for row in cursor.fetchall()]
        
        # Add missing columns
        columns_to_add = [
            ("employment_type", "VARCHAR(20) DEFAULT 'staff'"),
            ("specialty", "VARCHAR(64)"),
            ("phone", "VARCHAR(20)"),
            ("profile_image_url", "VARCHAR(256)"),
            ("schedule_json", "TEXT DEFAULT '{}'"),
            ("preferences_json", "TEXT DEFAULT '{}'"),
            ("created_at", "DATETIME DEFAULT CURRENT_TIMESTAMP")
        ]
        
        for column_name, column_def in columns_to_add:
            if column_name not in existing_columns:
                try:
                    cursor.execute(f"ALTER TABLE user ADD COLUMN {column_name} {column_def}")
                    print(f"Added column: {column_name}")
                except sqlite3.OperationalError as e:
                    print(f"Could not add column {column_name}: {e}")
        
        conn.commit()
        conn.close()
        
    else:
        # PostgreSQL approach
        with app.app_context():
            # Use SQLAlchemy's text() for raw SQL
            from sqlalchemy import text
            
            # Get existing columns
            result = db.session.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'user' AND table_schema = 'public'
            """))
            existing_columns = [row[0] for row in result.fetchall()]
            
            # Add missing columns
            columns_to_add = [
                ("employment_type", "VARCHAR(20) DEFAULT 'staff'"),
                ("specialty", "VARCHAR(64)"),
                ("phone", "VARCHAR(20)"),
                ("profile_image_url", "VARCHAR(256)"),
                ("schedule_json", "TEXT DEFAULT '{}'"),
                ("preferences_json", "TEXT DEFAULT '{}'"),
                ("created_at", "TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
            ]
            
            for column_name, column_def in columns_to_add:
                if column_name not in existing_columns:
                    try:
                        db.session.execute(text(f"ALTER TABLE \"user\" ADD COLUMN {column_name} {column_def}"))
                        print(f"Added column: {column_name}")
                    except Exception as e:
                        print(f"Could not add column {column_name}: {e}")
            
            db.session.commit()
    
    print("Database schema update complete!")

if __name__ == "__main__":
    add_missing_columns()