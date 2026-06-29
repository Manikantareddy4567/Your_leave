# OffTime: Employee Leave Management System

OffTime is a premium, glassmorphic single-page web application (SPA) and command-line portal designed for managing employee profiles, leave requests, and approval workflows. Built with a robust 3-tier layered architecture, it supports weekend exclusion, overlap checks, credential-based authentication, and admin staff management.

---

## 🌟 Key Features

### 💻 Modern Web Application (SPA)
- **Credential-Based Login System**: Secure email/password login flow (passwords hashed with SHA-256).
- **Interactive Glassmorphic Interface**: Dark mode aesthetics featuring vibrant gradient stat cards, SVG balance rings, custom tables, and backdrop blur modal dialogs.
- **Dedicated Leave Request Forms**: Multi-view submission forms featuring client-side weekends-excluded working day estimations.
- **Manager Approval Dashboard**: Actionable request cards for pending leave approvals (accessible only to users with the `manager` role).
- **Staff Directory (Profile CRUD)**: Comprehensive administrative staff records board (create, edit, update, delete employee profiles) secured under manager authorization.

### ⚙️ Engine & Architecture
- **Layered Architecture**: CLI/Web Server → Business Services → Repository → SQLite Database.
- **Business Rule Validation**: Overlap prevention, balance deduction on submit, balance auto-refund on reject/cancel, and last-manager deletion locks.
- **Standard Library Only Backend**: High-performance HTTP routing engine built utilizing solely standard Python libraries (`http.server` & `sqlite3`).

---

## 🛠️ Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | HTML5, Vanilla JavaScript (ES6+), Custom CSS variables (Aura Dark theme) |
| **Backend** | Python 3.11+, standard library `http.server` |
| **Database** | SQLite (with foreign key enforcement and indices) |
| **CLI App** | `argparse`, `colorama`, `tabulate` |
| **Unit Testing** | `unittest` (stdlib) |

---

## 📁 Architecture Directory

```text
leave_cli/
├── main.py                   # CLI Portal Entry point
├── web_server.py             # HTTP Static File & REST API Server
├── src/
│   ├── web/                  # Web Frontend Static Assets
│   │   ├── index.html        # App Markup Structure
│   │   ├── styles.css        # Glassmorphic Theme Design
│   │   └── app.js            # UI Rendering & AJAX API Interactions
│   ├── services/
│   │   ├── leave_service.py  # Core Business Logic & validations
│   │   └── auth_service.py   # SHA-256 Credentials Verification
│   ├── db/
│   │   ├── connection.py     # Database connection pool manager
│   │   ├── schema.py         # DB migration & demo seeding script
│   │   └── repository.py     # CRUD operations (Repository Pattern)
│   ├── models/
│   │   └── exceptions.py     # Typed exception hierarchy
│   └── utils/
│       ├── date_utils.py     # Working day utilities (excluding Sat/Sun)
│       └── display.py        # Tabulate CLI printing styles
└── tests/                    # Database & business rules unit tests
```

---

## 🚀 Local Setup & Run

### 1. Clone & Install
```bash
git clone https://github.com/yourusername/offtime-leave-system.git
cd offtime-leave-system
pip install -r requirements.txt
```

### 2. Run the Web App
Start the python server:
```bash
python web_server.py
```
Open **[http://localhost:8080](http://localhost:8080)** in your browser.

### 3. Demo Credentials
- **Manager**: `alice@company.com` (Password: `password123`)
- **Developer**: `bob@company.com` (Password: `password123`)

---

## 🌐 Configuring a Custom Local Domain Name

You can configure the application to run under a clean domain (like `http://yourleave`) without port numbers:

### 1. Map name in Windows Hosts
Run PowerShell **as Administrator** and execute:
```powershell
Add-Content -Path C:\Windows\System32\drivers\etc\hosts -Value "`n127.0.0.1    yourleave"
```

### 2. Run on standard Port 80
Start the python web server on standard HTTP port 80 (requires running command prompt/terminal as Administrator):
```cmd
python web_server.py 80
```
Open your browser and navigate directly to:
👉 **[http://yourleave](http://yourleave)**

---

## 🧪 Running Unit Tests

To verify core business functions (overlap check, balance refunds, weekend exclusions, credentials login):
```bash
python -m unittest discover tests/ -v
```
