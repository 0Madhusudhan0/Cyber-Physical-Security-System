import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from models import User

with app.app_context():
    # Check 'sysadmin' user
    sysadmin = User.query.filter_by(username='sysadmin').first()
    if sysadmin:
        print("User 'sysadmin' found.")
        print(f"  Role: '{sysadmin.role}'")
        print(f"  Password Check ('pass'): {sysadmin.check_password('pass')}")
    else:
        print("User 'sysadmin' NOT FOUND.")

    # Check 'admin_kate' user
    kate = User.query.filter_by(username='admin_kate').first()
    if kate:
        print("\nUser 'admin_kate' found.")
        print(f"  Role: '{kate.role}'")
        print(f"  Password Check ('pass'): {kate.check_password('pass')}")
    else:
        print("\nUser 'admin_kate' NOT FOUND.")
    
    # List all users for sanity check
    print(f"\nTotal Users: {User.query.count()}")
