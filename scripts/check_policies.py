import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from models import RolePolicy

with app.app_context():
    # Check RolePolicy for 'System Admin'
    policy = RolePolicy.query.filter_by(role='System Admin').first()
    if policy:
        print("Policy for 'System Admin':")
        print(f"  Start Hour: {policy.start_hour}")
        print(f"  End Hour: {policy.end_hour}")
        print(f"  Timeout: {policy.timeout_minutes} mins")
    else:
        print("NO POLICY found for 'System Admin'")
        
    print("-" * 30)
    # Check all policies
    all_policies = RolePolicy.query.all()
    print("All Registered Role Policies:")
    for p in all_policies:
        print(f"  Role: {p.role:<20} | Authorized Shift: {p.start_hour:02d}:00-{p.end_hour:02d}:00 | Inactivity Timeout: {p.timeout_minutes}m")
