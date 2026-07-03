# Cyber-Physical Zero-Trust Security System

An enterprise security surveillance platform and cyber-physical simulator demonstrating Zero-Trust access control policies in a hybrid digital-physical corporate workspace. This system features dynamic risk scoring, temporal shifting access constraints, multi-factor physical terminal verification, and a central Security Operations Center (SOC) incident feed.

---

## 🏗️ System Architecture

This project is built around a unified **Zero-Trust Access Policy Engine** that evaluates three core dimensions before granting or denying access:
1. **Logical Identity**: Role-based access control (RBAC).
2. **Temporal Policy**: Role-specific shift schedules enforced strictly in real-time or simulated time.
3. **Physical Proximity**: Verification of physical presence via a badge-and-biometric simulation modal.

```mermaid
graph TD
    A[Access Request] --> B{Identity Checked?}
    B -- Yes --> C{Inside Shift Hours?}
    B -- No --> H[Log FAILED_LOGIN & Raise Alert]
    C -- Yes --> D{Physical Proximity Verified?}
    C -- No --> I[Log TIME_VIOLATION & Block Access]
    D -- Yes --> E{Role Has Zone Permission?}
    D -- No --> J[Prompt Biometric Scan]
    E -- Yes --> F[Access Granted & Log MOVEMENT]
    E -- No --> G[Log ZONE_VIOLATION & Raise CRITICAL Alert]
```

---

## 🛡️ Enterprise Access & Shift Matrix

| Role | Authorized Hubs / Zones | Authorized Shift Hours (UTC) | Inactivity Timeout |
| :--- | :--- | :---: | :---: |
| **Lead Architect** | All Zones | 24/7 (00:00 - 24:00) | 30 minutes |
| **DevOps Engineer** | R&D Lab, Engineering Wing, Open Workspace | 24/7 (00:00 - 24:00) | 30 minutes |
| **Junior Developer** | Open Workspace | Shift (09:00 - 18:00) | 30 minutes |
| **Executive** | Executive Suite, Open Workspace | Shift (08:00 - 20:00) | 30 minutes |
| **System Admin** | Secure Archive, Open Workspace | 24/7 (00:00 - 24:00) | 30 minutes |
| **Security Lead** | All Zones + SOC Security Dashboard | 24/7 (00:00 - 24:00) | 30 minutes |

### Physical Hubs (Zones) & Risk Weights:
- **Data Center** (Critical / Weight: 60)
- **R&D Lab** (High / Weight: 30)
- **Executive Suite** (High / Weight: 30)
- **Secure Archive** (High / Weight: 30)
- **Engineering Wing** (Medium / Weight: 15)
- **Open Workspace** (Low / Weight: 5)

---

## 🛠️ Tech Stack

- **Backend**: Python, Flask, Flask-SQLAlchemy
- **Database**: SQLite (ORM via SQLAlchemy)
- **Frontend**: HTML5, Vanilla CSS3 (Dark Glassmorphic design system), Vanilla JavaScript (Biometric & Reality simulator integration)
- **Environment Management**: `python-dotenv`

---

## 📂 Project Structure

```
Cyber-Physical-Security-System/
│
├── app.py                  # Flask Main Application Routes and Policy Engine
├── models.py               # SQLAlchemy Database Models (User, Zone, Logs, Alerts, Assets)
├── config.py               # Flask Configuration Class (loads environment variables)
├── requirements.txt        # Production Dependencies
├── README.md               # Portfolio Documentation
├── .env.example            # Environment variables template
├── .gitignore              # Files ignored in repository tracking
│
├── templates/              # Jinja2 HTML Templates
│   ├── base.html           # Layout shell, Simulator sidebar, and Biometric Modal
│   ├── login.html          # Corporate login landing page
│   ├── admin_login.html    # Administrative credential gateway
│   ├── dashboard.html      # Asset provisioning platform
│   ├── security_dashboard.html # Security SOC Threat & incident panel
│   ├── users.html          # Admin User management dashboard
│   └── logs.html           # Security Audit Logs portal
│
├── static/                 # Static Assets
│   ├── css/
│   │   └── style.css       # Custom vanilla CSS with glassmorphic styles
│   └── js/
│       ├── simulation.js   # Client side biometric scanning and status sync
│       └── inactivity.js   # Session inactivity watchdog and warning timer
│
├── scripts/                # Database Administration & Helper Utilities
│   ├── reset_db.py         # Full database cleaner & seeder
│   ├── add_users.py        # Seeds additional corporate accounts
│   ├── check_admin_user.py # Audits admin identity setup
│   ├── check_policies.py   # Prints active system policies
│   ├── migrate_date_joined.py # Backfills user join timestamp
│   └── add_date_joined_column.py # DB schema adjustment utility
│
└── instance/               # Flask Instance directory (contains cyber_security.db)
```

---

## 🚀 Setup & Installation

### 1. Prerequisite
Ensure you have **Python 3.8+** installed.

### 2. Clone and Initialize Environment
```bash
# Clone the repository
git clone https://github.com/your-username/Cyber-Physical-Security-System.git
cd Cyber-Physical-Security-System

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows PowerShell:
.venv\Scripts\Activate.ps1
# On macOS/Linux:
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Copy `.env.example` to `.env` and adjust the variables as required:
```bash
cp .env.example .env
```
Default contents:
```env
SECRET_KEY=cyber-physical-secret-key-123
FLASK_DEBUG=True
DATABASE_URL=sqlite:///cyber_security.db
```

### 5. Setup and Seed Database
Run the database initializer script to create the schema, zones, policies, and default users:
```bash
python scripts/reset_db.py
```

### 6. Run Application
```bash
python app.py
```
Open your browser and navigate to `http://127.0.0.1:5000/`.

---

## 🛡️ Default Identities for Testing

| Username | Password | Role | Access / Shift |
| :--- | :--- | :--- | :--- |
| **arch_prime** | `pass` | Lead Architect | 24/7 access to all zones |
| **devops_01** | `pass` | DevOps Engineer | 24/7 access to Labs/Wings |
| **dev_jr** | `pass` | Junior Developer | 9:00 - 18:00 (Open Workspace only) |
| **sysadmin** | `pass` | System Admin | Admin portal, user provisioning |
| **security_ciso**| `pass` | Security Lead | SOC dashboard incident stream |
| **admin_kate** | `pass` | System Admin | Secondary administrative user |

---

## 🔍 Features & Verification Walkthrough

1. **Reality Simulation Panel**:
   Located in the bottom-right of the dashboard interface. It allows users to simulate physical presence and initiate transitions between various security hubs in the HQ.
2. **Two-Factor Biometric Scanner**:
   Initiating a hub transition prompts a terminal scan. This simulates checking a hardware identity card and validating a fingerprint hash before communicating with the Flask backend.
3. **Strict Session Inactivity Watchdog**:
   Based on the role's policy, if no mouse, keyboard, or touch events are registered within the timeout period, a warnings dialog counts down 10 seconds before automatically logging out the user.
4. **Active SOC Incident Feed**:
   Logs `FAILED_LOGIN` events, `TIME_VIOLATION` alerts, and `ZONE_VIOLATION` breaches. The Security Lead can review user risk scores and click to dispatch real-time physical security response to the violated hub.
