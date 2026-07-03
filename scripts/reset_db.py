# Create new database with proper schema
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, db
from models import User, RolePolicy, AccessLog, PhysicalAccessLog, Zone, ZonePermission, Alert, SecureAsset

with app.app_context():
    db.drop_all() # Clean slate
    db.create_all()
    print("Created all tables for Tech HQ")
    
    # 1. Seed Zones (Name, Security Level, Risk Weight)
    zones = [
        {'name': 'Data Center', 'level': 'Critical', 'weight': 60},
        {'name': 'R&D Lab', 'level': 'High', 'weight': 30},
        {'name': 'Engineering Wing', 'level': 'Medium', 'weight': 15},
        {'name': 'Executive Suite', 'level': 'High', 'weight': 30},
        {'name': 'Secure Archive', 'level': 'High', 'weight': 30},
        {'name': 'Open Workspace', 'level': 'Low', 'weight': 5}
    ]
    
    zone_objs = {}
    for z in zones:
        new_zone = Zone(name=z['name'], security_level=z['level'], risk_weight=z['weight'])
        db.session.add(new_zone)
        zone_objs[z['name']] = new_zone
        
    db.session.commit()
    
    # Reload zones to get IDs
    zone_map = {z.name: z.id for z in Zone.query.all()}
    
    # 2. Seed Zone Permissions (Matrix)
    permissions = [
        {'zone': 'Data Center', 'roles': ['Lead Architect', 'Security Lead']},
        {'zone': 'R&D Lab', 'roles': ['Lead Architect', 'DevOps Engineer', 'Security Lead']},
        {'zone': 'Engineering Wing', 'roles': ['Lead Architect', 'DevOps Engineer', 'Security Lead']},
        {'zone': 'Executive Suite', 'roles': ['Executive', 'Security Lead']},
        {'zone': 'Secure Archive', 'roles': ['System Admin', 'Security Lead']},
        {'zone': 'Open Workspace', 'roles': ['Lead Architect', 'DevOps Engineer', 'Junior Developer', 'System Admin', 'Executive', 'Security Lead']},
    ]
    
    for p in permissions:
        zid = zone_map[p['zone']]
        for role in p['roles']:
            perm = ZonePermission(zone_id=zid, role=role)
            db.session.add(perm)
            
    # 3. Seed Roles (Policies)
    policies = [
        {'role': 'Lead Architect', 'start': 0, 'end': 24, 'timeout': 30},
        {'role': 'DevOps Engineer', 'start': 0, 'end': 24, 'timeout': 30},
        {'role': 'Junior Developer', 'start': 9, 'end': 18, 'timeout': 30},
        {'role': 'Executive', 'start': 8, 'end': 20, 'timeout': 30},
        {'role': 'System Admin', 'start': 0, 'end': 24, 'timeout': 30},
        {'role': 'Security Lead', 'start': 0, 'end': 24, 'timeout': 30},
    ]
    
    for p in policies:
        policy = RolePolicy(role=p['role'], start_hour=p['start'], end_hour=p['end'], timeout_minutes=p['timeout'])
        db.session.add(policy)
    
    # 4. Seed Users
    users = [
        # Lead Architects
        {'u': 'arch_prime', 'r': 'Lead Architect'},
        {'u': 'arch_smith', 'r': 'Lead Architect'},
        
        # DevOps
        {'u': 'devops_01', 'r': 'DevOps Engineer'},
        {'u': 'devops_mary', 'r': 'DevOps Engineer'},
        
        # Developers
        {'u': 'dev_jr', 'r': 'Junior Developer'},
        {'u': 'dev_ryan', 'r': 'Junior Developer'},
        
        # Executives
        {'u': 'exec_ceo', 'r': 'Executive'},
        {'u': 'exec_lisa', 'r': 'Executive'},
        
        # Admins
        {'u': 'sysadmin', 'r': 'System Admin'},
        {'u': 'admin_kate', 'r': 'System Admin'},
        
        # Security Lead
        {'u': 'security_ciso', 'r': 'Security Lead'}
    ]
    
    for u in users:
        new_user = User(username=u['u'], role=u['r'])
        new_user.set_password('pass')
        db.session.add(new_user)

    # 5. Seed Secure Assets
    assets = [
        {'name': 'Prime Database', 'status': 'Operational', 'loc': 'Rack-A1', 'clearance': 'Top Secret'},
        {'name': 'AI Training Set', 'status': 'Processing', 'loc': 'Cloud-Vault', 'clearance': 'Restricted'},
        {'name': 'Auth Service API', 'status': 'Critical', 'loc': 'Rack-B2', 'clearance': 'Top Secret'},
        {'name': 'Financial Ledger', 'status': 'Locked', 'loc': 'Vault-01', 'clearance': 'Secret'}
    ]
    for a in assets:
        asset = SecureAsset(name=a['name'], status=a['status'], location=a['loc'], security_clearance=a['clearance'])
        db.session.add(asset)
    
    db.session.commit()
    print("Database seeded successfully for IT Enterprise (Tech HQ)!")
