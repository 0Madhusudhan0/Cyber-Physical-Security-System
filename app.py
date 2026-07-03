from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from datetime import datetime, timedelta
import os
import logging
from config import Config
from models import db, User, AccessLog, RolePolicy, PhysicalAccessLog, Zone, ZonePermission, Alert, SecureAsset

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config.from_object(Config)

if app.config['DEBUG']:
    logger.setLevel(logging.DEBUG)

db.init_app(app)

# In-memory Simulation State: Maps user_id -> {'zone_id': int, 'sim_hour': int}
context_state = {}

@app.context_processor
def inject_global_vars():
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user:
            policy = RolePolicy.query.filter_by(role=user.role).first()
            timeout = policy.timeout_minutes if policy else 60
            return dict(all_zones=Zone.query.all(), timeout=timeout)
    return {}

def get_context(user_id):
    if user_id not in context_state:
        # Recover from User model persistence
        u = User.query.get(user_id)
        context_state[user_id] = {
            'zone_id': u.current_location_id if u else None, 
            'sim_hour': datetime.now().hour,
            'use_real_time': True
        }
    return context_state[user_id]

def calculate_risk_score(user_id, current_zone_id, sim_hour):
    """
    Step 7 & 8: Dynamic Risk Calculation
    Risk = Base Risk + Zone Weight + Anomalies
    """
    risk = 0
    user = User.query.get(user_id)
    if not user: return 0
    
    # Zone Weight
    if current_zone_id:
        zone = Zone.query.get(current_zone_id)
        if zone:
            risk += zone.risk_weight
            
    # Time Risk (e.g. at night +10)
    if sim_hour < 6 or sim_hour > 22:
        risk += 10
        
    # check history (if recently denied, add risk) -- Simplified for now
    
    return risk

@app.before_request
def global_security_check():
    """
    Global Security: Updates Risk Score and Checks basic Time Policy.
    Note: Zone access is checked in Views, but we log risk here.
    """
    ignored_endpoints = ['login', 'logout', 'static', 'update_context', 'get_context_status', 'index']
    if 'user_id' in session and request.endpoint not in ignored_endpoints:
        user = User.query.get(session['user_id'])
        if not user:
            session.clear(); return redirect(url_for('login'))
            
        ctx = get_context(user.id)
        
        # Real-Time Sync Override
        if ctx.get('use_real_time'):
            ctx['sim_hour'] = datetime.now().hour

        # Update User Risk Score
        new_risk = calculate_risk_score(user.id, ctx['zone_id'], ctx['sim_hour'])
        user.risk_score = new_risk
        db.session.commit()
        
        # Time Policy Check: Enforce shift hours and inactivity timeout
        policy = RolePolicy.query.filter_by(role=user.role).first()
        if policy:
            logger.debug(
                "Checking policy: User=%s, Role=%s, SimHour=%d, Range=%d-%d",
                user.username, user.role, ctx['sim_hour'],
                policy.start_hour, policy.end_hour
            )

            if not (policy.start_hour <= ctx['sim_hour'] < policy.end_hour):
                logger.warning("TIME VIOLATION DETECTED for user: %s", user.username)
                alert = Alert(
                    user_id=user.id,
                    alert_type="TIME_VIOLATION",
                    severity="High",
                    details=(
                        f"Shift Hours Violation: {ctx['sim_hour']}:00 "
                        f"(Allowed: {policy.start_hour}-{policy.end_hour})"
                    )
                )
                db.session.add(alert)
                db.session.commit()
                flash(
                    f"SECURITY ALERT: Shift Hours Violation "
                    f"({policy.start_hour}:00 - {policy.end_hour}:00). "
                    f"Current Sim Time: {ctx['sim_hour']}:00",
                    "error"
                )
                return redirect(url_for('logout', reason="Time Policy Violation"))

            # Inactivity check — timeout_minutes is in minutes
            last_activity = session.get('last_activity')
            if last_activity:
                try:
                    last_time = datetime.fromisoformat(last_activity)
                except ValueError:
                    last_time = datetime.now()

                timeout_delta = timedelta(minutes=policy.timeout_minutes)
                if datetime.now() - last_time > timeout_delta:
                    return redirect(url_for('logout', reason="Inactivity Timeout"))

        session['last_activity'] = datetime.now().isoformat()

@app.route('/')
def index():
    if 'user_id' in session: return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['role'] = user.role
            session['last_activity'] = datetime.now().isoformat()
            
            # Context Init
            default_zone = Zone.query.filter_by(name='Open Workspace').first()
            initial_zone_id = default_zone.id if default_zone else 1
            
            use_real_time = bool(request.form.get('use_real_time'))
            if use_real_time:
                initial_hour = datetime.now().hour
            else:
                initial_hour = int(request.form.get('sim_hour', 12))
            
            context_state[user.id] = {
                'zone_id': initial_zone_id, 
                'sim_hour': initial_hour,
                'use_real_time': use_real_time
            }
            
            # Log
            log = AccessLog(user_id=user.id, action="LOGIN", details=f"Login at {initial_hour}:00 (Sync: {use_real_time})", risk_score_snapshot=0)
            db.session.add(log); db.session.commit()
            
            if user.role == 'Security Lead':
                return redirect(url_for('security_dashboard'))
                
            return redirect(url_for('dashboard'))
        else:
            # Log failed login attempt. If the username doesn't exist, attribute
            # the alert to user_id=1 (the primary sysadmin seeded in reset_db).
            log_uid = user.id if user else 1
            alert = Alert(
                user_id=log_uid,
                alert_type="FAILED_LOGIN",
                severity="High",
                details=f"Failed login attempt for identity: {username}"
            )
            db.session.add(alert)
            db.session.commit()
            flash('Invalid credentials', 'error')
            
    return render_template('login.html')

@app.route('/security-dashboard')
def security_dashboard():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    # Strict Role Check
    if user.role != 'Security Lead':
        flash("Unauthorized: Security Personnel Only.", "error")
        return redirect(url_for('dashboard'))
        
    # Fetch Alert Data
    alerts = Alert.query.order_by(Alert.timestamp.desc()).limit(50).all()
    # Physical Breaches: Count unresolved ZONE_VIOLATIONS
    critical_count = Alert.query.filter_by(alert_type='ZONE_VIOLATION', resolved=False).count()
    # Unauthorized Access: Count everything else unresolved (Login fails, Time violations, etc.)
    identity_alerts = Alert.query.filter(Alert.alert_type.in_(['FAILED_LOGIN', 'TIME_VIOLATION', 'ZONE_VIOLATION']), Alert.resolved == False).count()
    
    # Top Risky Users
    risky_users = User.query.order_by(User.risk_score.desc()).limit(5).all()
    
    return render_template('security_dashboard.html', 
                           user=user, 
                           alerts=alerts, 
                           critical_count=critical_count, 
                           identity_alerts=identity_alerts,
                           risky_users=risky_users)

@app.route('/admin-login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'GET':
        session.clear()
        
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            # Strict Admin Check
            if user.role != 'System Admin':
                flash("Unauthorized: This portal is for Administrators only.", "error")
                return redirect(url_for('admin_login'))

            session['user_id'] = user.id
            session['role'] = user.role
            session['last_activity'] = datetime.now().isoformat()
            logger.info("Admin login successful for user: %s", user.username)

            # Context Init for Admin (Default to Secure Archive or Open Workspace)
            initial_hour = int(request.form.get('sim_hour', 8))
            
            # Find Secure Archive zone (authorized for Admin)
            zone = Zone.query.filter_by(name='Secure Archive').first()
            if not zone:
                zone = Zone.query.filter_by(name='Open Workspace').first()
            initial_zone_id = zone.id if zone else 1
            
            context_state[user.id] = {
                'zone_id': initial_zone_id,
                'sim_hour': initial_hour,
                'use_real_time': True  # Admins always sync to real time
            }
            
            # Log
            log = AccessLog(user_id=user.id, action="ADMIN_LOGIN", details=f"Admin access at {initial_hour}:00", risk_score_snapshot=0)
            db.session.add(log); db.session.commit()
            
            flash("Welcome, Administrator.", "success")
            return redirect(url_for('dashboard')) # Redirect to dashboard to see assets
        else:
            flash("Invalid credentials", "error")
            
    return render_template('admin_login.html')

@app.route('/logout')
def logout():
    uid = session.get('user_id')
    reason = request.args.get('reason', 'User initiated logout')
    if uid:
        log = AccessLog(user_id=uid, action="LOGOUT", details=reason)
        db.session.add(log); db.session.commit()
    session.clear()
    if reason != 'User initiated logout': flash(reason, 'error')
    return redirect(url_for('login'))



@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    ctx = get_context(user.id)
    
    # Resolve Zone
    current_zone = Zone.query.get(ctx['zone_id']) if ctx['zone_id'] else None
    
    allowed = True
    reason = "ACCESS GRANTED"
    
    if current_zone:
        # Check whether this role has permission in the current zone.
        # Zone violation alerts are only raised on physical movement (update_context),
        # not on every dashboard refresh, to avoid duplicate alert spam.
        perm = ZonePermission.query.filter_by(zone_id=current_zone.id, role=user.role).first()
        if not perm:
            allowed = False
            reason = f"UNAUTHORIZED ZONE: {user.role}s are not permitted in {current_zone.name}"

    # All zones
    all_zones = Zone.query.all()
    
    # Get Assets
    assets = SecureAsset.query.all()

    return render_template('dashboard.html', 
                           user=user, 
                           allowed=allowed, 
                           reason=reason, 
                           context=ctx, 
                           current_zone=current_zone, 
                           all_zones=all_zones,
                           assets=assets)

@app.route('/add_asset', methods=['POST'])
def add_asset():
    if 'user_id' not in session: return jsonify({'status': '401'}), 401
    
    try:
        data = request.form
        name = data.get('name')
        status = data.get('status')
        location = data.get('location')
        
        if name and status and location:
            new_a = SecureAsset(name=name, status=status, location=location)
            db.session.add(new_a)
            db.session.commit()
            
            # Log action
            uid = session['user_id']
            log = AccessLog(user_id=uid, action="DATA_ENTRY", details=f"Added asset: {name}", risk_score_snapshot=0)
            db.session.add(log)
            db.session.commit()
            
            flash(f"Asset '{name}' added successfully.", "success")
        else:
            flash("Missing required fields.", "error")
            
    except Exception as e:
        flash(f"Error adding asset: {str(e)}", "error")
        
    return redirect(url_for('dashboard'))

@app.route('/delete_asset/<int:asset_id>', methods=['POST'])
def delete_asset(asset_id):
    if 'user_id' not in session: return jsonify({'status': '401'}), 401
    
    try:
        asset = SecureAsset.query.get(asset_id)
        if asset:
            asset_name = asset.name
            db.session.delete(asset)
            db.session.commit()
            
            # Log action
            uid = session['user_id']
            log = AccessLog(user_id=uid, action="DATA_DELETION", details=f"Deleted asset: {asset_name}", risk_score_snapshot=0)
            db.session.add(log)
            db.session.commit()
            
            flash(f"Asset '{asset_name}' deleted.", "success")
        else:
            flash("Asset not found.", "error")
            
    except Exception as e:
        flash(f"Error deleting asset: {str(e)}", "error")
        
    return redirect(url_for('dashboard'))

@app.route('/users')
def manage_users():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    # Admin-only access
    user = User.query.get(session['user_id'])
    if not user or user.role != 'System Admin':
        flash("Access Denied: Admin privileges required.", "error")
        return redirect(url_for('dashboard'))
    
    all_users = User.query.order_by(User.role, User.username).all()
    roles = ['Lead Architect', 'DevOps Engineer', 'Junior Developer', 'Executive', 'System Admin', 'Security Lead']
    
    return render_template('users.html', users=all_users, roles=roles)

@app.route('/add_user', methods=['POST'])
def add_user():
    if 'user_id' not in session: return jsonify({'status': '401'}), 401
    
    try:
        data = request.form
        username = data.get('username')
        role = data.get('role')
        password = data.get('password', 'pass')
        
        if username and role:
            # Check if username already exists
            existing = User.query.filter_by(username=username).first()
            if existing:
                flash(f"Username '{username}' already exists.", "error")
            else:
                new_user = User(username=username, role=role)
                new_user.set_password(password)
                db.session.add(new_user)
                db.session.commit()
                
                # Log action
                uid = session['user_id']
                log = AccessLog(user_id=uid, action="USER_CREATED", details=f"Created user: {username} ({role})", risk_score_snapshot=0)
                db.session.add(log)
                db.session.commit()
                
                flash(f"User '{username}' created successfully.", "success")
        else:
            flash("Missing required fields.", "error")
            
    except Exception as e:
        flash(f"Error creating user: {str(e)}", "error")
        
    return redirect(url_for('manage_users'))

@app.route('/delete_user/<int:user_id>', methods=['POST'])
def delete_user(user_id):
    if 'user_id' not in session: return jsonify({'status': '401'}), 401
    
    try:
        # Prevent deleting yourself
        if user_id == session['user_id']:
            flash("You cannot delete your own account.", "error")
            return redirect(url_for('manage_users'))
        
        user = User.query.get(user_id)
        if user:
            username = user.username
            db.session.delete(user)
            db.session.commit()
            
            # Log action
            uid = session['user_id']
            log = AccessLog(user_id=uid, action="USER_DELETED", details=f"Deleted user: {username}", risk_score_snapshot=0)
            db.session.add(log)
            db.session.commit()
            
            flash(f"User '{username}' has been deleted.", "success")
        else:
            flash("User not found.", "error")
            
    except Exception as e:
        flash(f"Error deleting user: {str(e)}", "error")
        
    return redirect(url_for('manage_users'))

@app.route('/logs')
def view_logs():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    logs = AccessLog.query.order_by(AccessLog.timestamp.desc()).all()
    phys_logs = PhysicalAccessLog.query.order_by(PhysicalAccessLog.timestamp.desc()).all()
    alerts = Alert.query.order_by(Alert.timestamp.desc()).all()
    
    # Process for display
    display_logs = []
    for l in logs:
        u = User.query.get(l.user_id)
        display_logs.append({
            'timestamp': l.timestamp,
            'user': u.username if u else '?',
            'role': u.role if u else '?',
            'action': l.action,
            'details': l.details,
            'risk': l.risk_score_snapshot
        })
        
    return render_template('logs.html', logs=display_logs, phys_logs=phys_logs, alerts=alerts)

@app.route('/api/context-update', methods=['POST'])
def update_context():
    if 'user_id' not in session: return jsonify({'status': '401'}), 401
    
    data = request.json
    uid = session['user_id']
    user = User.query.get(uid)
    ctx = get_context(uid) # Ensure state is initialized
    
    if 'zone_id' in data:
        try:
            val = data['zone_id']
            if val == "" or val is None:
                new_zid = None 
            else:
                new_zid = int(val)
                
            if new_zid is not None:
                old_zid = ctx.get('zone_id')
                ctx['zone_id'] = new_zid
                
                # Check for EXIT event (Moving from a zone to Outside/0)
                check_time_logout = False
                if (new_zid == 0 or new_zid is None) and old_zid:
                    check_time_logout = True
                    
                # Continue with logging logic
                if str(old_zid) != str(new_zid):
                    z = Zone.query.get(new_zid) if new_zid and new_zid != 0 else None
                    z_name = z.name if z else "OUTSIDE"
                    status = 'ENTER' if new_zid and new_zid != 0 else 'EXIT'
                    
                    # Update User Model for persistence
                    user.current_location_id = new_zid if new_zid != 0 else None
                    user.current_location_name = z_name
                    
                    # Check Permission Logic
                    allowed = True
                    if new_zid and new_zid > 0:
                        perm = ZonePermission.query.filter_by(zone_id=new_zid, role=user.role).first()
                        if not perm: allowed = False
                    
                    if allowed:
                        plog = PhysicalAccessLog(user_id=uid, zone_name=z_name, status=status)
                        db.session.add(plog)
                        log = AccessLog(user_id=uid, action="MOVEMENT", details=f"Terminal access: {status} {z_name}", risk_score_snapshot=user.risk_score)
                        db.session.add(log)
                        
                        # check_time_logout is set when the user leaves a zone.
                        # Future: trigger additional policy review on exit events.

                    else:
                        # Unauthorized Entry
                        plog = PhysicalAccessLog(user_id=uid, zone_name=z_name, status="BREACH")
                        db.session.add(plog)
                        log = AccessLog(user_id=uid, action="ACCESS BLOCKED", details=f"Entry blocked/Unauth: {z_name}", risk_score_snapshot=user.risk_score + 20)
                        db.session.add(log)
                        alert = Alert(user_id=uid, alert_type="ZONE_VIOLATION", severity="Critical", details=f"Physical breach attempt in {z_name}")
                        db.session.add(alert)
                        user.risk_score += 20
                        
                    db.session.commit()
        except ValueError:
            pass 
            
    if 'sim_hour' in data:
        context_state[uid]['sim_hour'] = int(data['sim_hour'])

    if 'use_real_time' in data:
        context_state[uid]['use_real_time'] = bool(data['use_real_time'])
        if context_state[uid]['use_real_time']:
            context_state[uid]['sim_hour'] = datetime.now().hour
        
    new_score = calculate_risk_score(uid, context_state[uid]['zone_id'], context_state[uid]['sim_hour'])
    # User object update (safeguard re-query)
    u = User.query.get(uid)
    if u.risk_score != new_score:
        u.risk_score = new_score
        db.session.commit()

    return jsonify({'status': 'ok', 'risk': new_score})

@app.route('/api/context-status')
def get_context_status():
    if 'user_id' not in session: return jsonify({'status': '401'}), 401
    uid = session['user_id']
    ctx = get_context(uid)
    
    z = Zone.query.get(ctx['zone_id']) if ctx['zone_id'] else None
    display_zone = z.name if z else "OUT"
    
    if ctx.get('use_real_time'):
        now = datetime.now()
        ctx['sim_hour'] = now.hour
        display_time = now.strftime("%H:%M")
    else:
        display_time = f"{ctx['sim_hour']}:00"

    return jsonify({
        'zone_id': ctx['zone_id'],
        'location': display_zone,
        'sim_hour': ctx['sim_hour'],
        'display_time': display_time,
        'use_real_time': ctx.get('use_real_time', False)
    })

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
