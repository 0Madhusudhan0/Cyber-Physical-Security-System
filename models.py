from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class Zone(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    security_level = db.Column(db.String(20), nullable=False) # Critical, High, Medium, Low
    risk_weight = db.Column(db.Integer, default=0)

class ZonePermission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    zone_id = db.Column(db.Integer, db.ForeignKey('zone.id'), nullable=False)
    role = db.Column(db.String(50), nullable=False)
    
    # Relationship for easier query
    zone = db.relationship('Zone')

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(50), nullable=False)
    
    # Risk Profile
    risk_score = db.Column(db.Integer, default=0)
    date_joined = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Simulation Context
    current_location_id = db.Column(db.Integer, db.ForeignKey('zone.id'), nullable=True) # Physical movement zone
    current_location_name = db.Column(db.String(50), default="OUT") 

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class AccessLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    action = db.Column(db.String(100), nullable=False) 
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    details = db.Column(db.String(200))
    risk_score_snapshot = db.Column(db.Integer) # Store risk at time of log

class PhysicalAccessLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    zone_name = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), nullable=False) # ENTER / EXIT
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class Alert(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    alert_type = db.Column(db.String(50), nullable=False) # e.g., "ZONE_VIOLATION", "TIME_VIOLATION"
    severity = db.Column(db.String(20), default="Medium")
    details = db.Column(db.String(200))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    resolved = db.Column(db.Boolean, default=False)
    
    user = db.relationship('User')

class SecureAsset(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False) # e.g., "Prime DB", "AI Engine"
    status = db.Column(db.String(100), nullable=False) # e.g., "Operational", "Isolated"
    location = db.Column(db.String(20), nullable=False) # e.g., "Rack-01", "Cloud-X"
    deployment_date = db.Column(db.DateTime, default=datetime.utcnow)
    security_clearance = db.Column(db.String(20), default="Restricted")

class RolePolicy(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    role = db.Column(db.String(50), nullable=False, unique=True)
    start_hour = db.Column(db.Integer, nullable=False)
    end_hour = db.Column(db.Integer, nullable=False)
    timeout_minutes = db.Column(db.Integer, default=60)
