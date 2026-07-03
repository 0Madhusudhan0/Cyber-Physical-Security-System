"""
This script adds the date_joined column to the user table.
Run this ONCE to migrate an existing older database.
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, db
from datetime import datetime, timedelta
from sqlalchemy import text
import random

with app.app_context():
    # Add the column using raw SQL since SQLAlchemy won't auto-migrate
    try:
        # Try to add the column
        with db.engine.connect() as conn:
            conn.execute(text('ALTER TABLE user ADD COLUMN date_joined DATETIME'))
            conn.commit()
        print("Added date_joined column to user table.")
        
        # Update existing users with random dates
        from models import User
        users = User.query.all()
        for user in users:
            if not user.date_joined:
                days_ago = random.randint(30, 365)
                user.date_joined = datetime.utcnow() - timedelta(days=days_ago)
        
        db.session.commit()
        print(f"Updated {len(users)} existing users with random join dates.")
        
    except Exception as e:
        if "duplicate column name" in str(e).lower():
            print("Column already exists, skipping.")
        else:
            print(f"Error: {e}")
