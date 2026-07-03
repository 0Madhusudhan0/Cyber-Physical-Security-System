import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, db
from models import User
from datetime import datetime, timedelta
import random

with app.app_context():
    # Ensure all tables are created
    db.create_all()
    
    # Update existing users with random dates in the past year
    users = User.query.all()
    updated_count = 0
    for user in users:
        if not user.date_joined:
            # Assign dates spread over the past year
            days_ago = random.randint(30, 365)
            user.date_joined = datetime.utcnow() - timedelta(days=days_ago)
            updated_count += 1
    
    db.session.commit()
    print(f"Migration complete! Updated {updated_count} users with date_joined.")
    print(f"Total users in system: {len(users)}")
