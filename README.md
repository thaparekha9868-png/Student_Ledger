# 🎓 Mid-West University · CSIT Department — Student Ledger

A role-based Student Management System that replicates the look and feel of a
real university academic ledger instead of a conventional admin dashboard.
The application features a parchment-inspired transcript design, an oxblood
color palette, the department's seal, and semester-wise grade sheets styled
like an official university mark ledger.

Built with Flask, SQLite, and Chart.js, the project demonstrates backend
development, role-based authentication, database design, academic record
management, and interactive data visualization.

  ## 🚀 Live Demo

Check out the deployed application here:

[🎓 Student Ledger — Live Demo](https://student-ledger-63cf.onrender.com)


## 🚀 Features

### 🔐 Role-Based Access Control (RBAC)

**👨‍💼 Administrator (Registrar)**
- Register and remove students and faculty
- Manage the course catalogue
- Enroll students into courses
- View department-wide statistics
- Access any student's academic ledger
- Reset any student's or faculty member's password
- Reset the whole system back to its original demo data in one click

**👨‍🏫 Faculty**
- View assigned courses
- Enter student marks
- Automatic calculation of letter grades, grade points, and semester GPA

**👩‍🎓 Student**
- View semester-wise academic transcript
- Automatic cumulative CGPA calculation
- GPA trend visualization using Chart.js
- Print-ready transcript view

**🔑 Every account**
- Change their own password from the sidebar at any time

## 📊 Grading System

The application uses a 4.0 grade-point scale.

| Marks (/100) | Letter Grade | Grade Point |
|---|---|---|
| 90–100 | A+ | 4.0 |
| 80–89 | A | 3.7 |
| 70–79 | B+ | 3.3 |
| 60–69 | B | 3.0 |
| 50–59 | B- | 2.7 |
| 40–49 | C+ | 2.3 |
| 30–39 | C | 2.0 |
| Below 30 | F | 0.0 |

Grades are calculated automatically — a faculty member enters raw marks, and
the letter grade, grade point, semester GPA, and CGPA all update on their own.

## 🛠 Technology Stack

- **Backend:** Python, Flask
- **Database:** SQLite (`sqlite3`, no ORM — raw SQL)
- **Frontend:** HTML5, CSS3, JavaScript
- **Charts:** Chart.js
- **Authentication:** Session-based login, hashed passwords (Werkzeug)
- **Architecture:** REST-style Flask routes

## 📂 Project Structure

```
student-ledger/
│
├── app.py                     Routes, grading logic, DB schema + seed data
├── requirements.txt
├── runtime.txt                 Pins Python 3.11.9 for deployment
│
├── templates/
│   ├── base.html                Sidebar shell + university seal
│   ├── login.html                Sign-in portal
│   ├── partials/ledger_body.html   Shared transcript view
│   ├── account/                  Change-password page
│   ├── admin/                    Registrar screens
│   ├── teacher/                   Faculty screens
│   └── student/                   Student ledger
│
└── static/
    ├── css/style.css              Parchment / oxblood / brass design system
    ├── js/main.js
    └── img/mwu-logo.jpg            Mid-West University seal
```

`sms.db` is **not** part of the repo — it's created automatically on first
run (see below), and shouldn't be committed since it holds password hashes.

## ⚙️ Installation

```bash
git clone https://github.com/yourusername/student-ledger.git
cd student-ledger
python -m venv venv

# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
python app.py
```

Visit **http://127.0.0.1:5000**. The app automatically creates and seeds
`sms.db` on first launch. To reset it, delete `sms.db` and restart — or, once
signed in as admin, use the **Reset demo data** button on the dashboard.

## 🔑 Demo Credentials

| Role | Username | Password |
|---|---|---|
| Administrator | `admin` | `admin123` |
| Teacher | `teacher1` | `teacher123` |
| Student | `rekha` | `student123` |

## ☁️ Deployment (Render)

1. Push the repository to GitHub.
2. Create a new **Web Service** on Render and connect the repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. `runtime.txt` pins Python 3.11.9 for a consistent build.
6. Add a small persistent disk (mount path `/var/data`) so accounts and
   grades survive a redeploy — SQLite files on most free hosts are wiped
   otherwise.
7. Set these environment variables under **Environment**:

## 🚀 Live Demo

Check out the deployed application here:

[🎓 Student Ledger — Live Demo](https://student-ledger-63cf.onrender.com)

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Required — any long random string, keeps sessions secure |
| `DB_PATH` | `/var/data/sms.db` — points the database at the persistent disk |
| `SEED_DEMO_DATA` | `true` for a portfolio demo, `false` for a real department deployment (starts with just an admin account, no sample students) |
| `ADMIN_PASSWORD` | Sets the initial admin password on first run |

Generate a `SECRET_KEY` with:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

## 📈 Key Learning Outcomes

- Flask web development & REST-style routing
- Session-based authentication and role-based authorization (RBAC)
- SQLite database design, SQL queries & CRUD operations
- Academic record management — GPA & CGPA calculation logic
- Dynamic data visualization with Chart.js
- Responsive, print-aware UI design


## 📸 Screenshots

_Add screenshots of the login page, admin dashboard, teacher grade entry,
and student transcript here before sharing the repo link._

## 👩‍💻 Author

**Rekha Thapa**
B.Sc. CSIT — Mid-West University
Software Developer · Python · Flask · SQLite · Web Development · Cloud Computing
