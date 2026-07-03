import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, db
from models import User

with app.app_context():
    # Define new users to add (Tech HQ Roles Only)
    new_users = [
        # Additional DevOps Engineers
        {'u': 'devops_02', 'r': 'DevOps Engineer'},
        {'u': 'devops_sky', 'r': 'DevOps Engineer'},
        
        # Additional Developers
        {'u': 'dev_senior', 'r': 'Junior Developer'},
        {'u': 'dev_emma', 'r': 'Junior Developer'},
        
        # Additional Executives
        {'u': 'exec_cfo', 'r': 'Executive'},
        
        # Additional Admins
        {'u': 'sysadmin_backup', 'r': 'System Admin'},
        
        # Additional Security Lead
        {'u': 'security_analyst', 'r': 'Security Lead'}
    ]
    
    added_count = 0
    for u in new_users:
        # Check if user already exists
        existing = User.query.filter_by(username=u['u']).first()
        if not existing:
            new_user = User(username=u['u'], role=u['r'])
            new_user.set_password('pass')
            db.session.add(new_user)
            added_count += 1
            print(f"Added user: {u['u']} ({u['r']})")
        else:
            print(f"User {u['u']} already exists, skipping.")
    
    db.session.commit()
    print(f"\nMigration complete! Added {added_count} new users.")
    print(f"Total users in system: {User.query.count()}")
