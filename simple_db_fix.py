#!/usr/bin/env python3
"""
Simple script to fix the User table schema by adding missing columns
"""

import sqlite3
import os

def fix_database():
    """Add missing columns to the user table"""
    
    # Find the SQLite database file
    db_path = "instance/project.db"  # Default SQLite path for Flask apps
    if not os.path.exists(db_path):
        # Try alternative paths
        if os.path.exists("project.db"):
            db_path = "project.db"
        else:
            print("Could not find database file")
            return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Get existing columns
    cursor.execute("PRAGMA table_info(user)")
    existing_columns = [row[1] for row in cursor.fetchall()]
    print(f"Existing columns: {existing_columns}")
    
    # Add missing columns one by one
    columns_to_add = [
        "employment_type VARCHAR(20) DEFAULT 'staff'",
        "specialty VARCHAR(64)",
        "phone VARCHAR(20)", 
        "profile_image_url VARCHAR(256)",
        "schedule_json TEXT DEFAULT '{}'",
        "preferences_json TEXT DEFAULT '{}'",
        "created_at DATETIME DEFAULT CURRENT_TIMESTAMP"
    ]
    
    for column_def in columns_to_add:
        column_name = column_def.split()[0]
        if column_name not in existing_columns:
            try:
                cursor.execute(f"ALTER TABLE user ADD COLUMN {column_def}")
                print(f"✓ Added column: {column_name}")
            except sqlite3.OperationalError as e:
                print(f"✗ Could not add column {column_name}: {e}")
        else:
            print(f"- Column {column_name} already exists")
    
    conn.commit()
    conn.close()
    print("Database fix complete!")

if __name__ == "__main__":
    fix_database()