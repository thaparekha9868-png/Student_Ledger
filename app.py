"""
Mid-West University · CSIT Department
Student Information & Academic Ledger System
Built by Rekha Thapa

Run:
    pip install -r requirements.txt
    python app.py
Then open http://127.0.0.1:5000
"""

import os
import secrets
import sqlite3
from datetime import datetime
from functools import wraps

from flask import (Flask, g, render_template, request, redirect,
                    url_for, session, flash, make_response)
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# DB_PATH can be overridden with an env var so it can live on a persistent
# disk in production (e.g. Render disk mounted at /var/data). Without that,
# a redeploy on most free hosts wipes the local filesystem and every account
# would disappear.
DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE_DIR, "sms.db"))

# Only seed the demo faculty/students/courses when explicitly asked to.
# A real deployment should start with just the admin account, not fake data.
SEED_DEMO_DATA = os.environ.get("SEED_DEMO_DATA", "true").lower() == "true"

app = Flask(__name__)
_secret = os.environ.get("SECRET_KEY")
if not _secret:
    _secret = "midwest-csit-ledger-dev-key"
    if os.environ.get("RENDER"):
        print("WARNING: SECRET_KEY env var is not set. Set one in your host's "
              "dashboard before real people log in — sessions aren't safe "
              "without it.")
app.config["SECRET_KEY"] = _secret

# ---------------------------------------------------------------------------
# Grading scale (4.0 CGPA system, matches typical Nepali university CSIT scale)
# ---------------------------------------------------------------------------
GRADE_SCALE = [
    (90, 100, "A+", 4.0),
    (80, 89.99, "A", 3.7),
    (70, 79.99, "B+", 3.3),
    (60, 69.99, "B", 3.0),
    (50, 59.99, "B-", 2.7),
    (40, 49.99, "C+", 2.3),
    (30, 39.99, "C", 2.0),
    (0, 29.99, "F", 0.0),
]


def marks_to_grade(marks):
    marks = float(marks)
    for low, high, letter, point in GRADE_SCALE:
        if low <= marks <= high:
            return letter, point
    return "F", 0.0


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin','teacher','student')),
    full_name TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS teachers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    designation TEXT,
    department TEXT DEFAULT 'CSIT'
);

CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,

    registration_no TEXT UNIQUE NOT NULL,
    roll_no TEXT UNIQUE NOT NULL,

    date_of_birth TEXT,

    degree TEXT DEFAULT 'Bachelor of Science in Computer Science and Information Technology',
    graduate_school TEXT DEFAULT 'School of Engineering',
    area_of_specialization TEXT DEFAULT 'Computer Science and Information Technology',
    institution TEXT DEFAULT 'Mid-West University',

    duration_of_program TEXT DEFAULT '4 Years',
    enrollment_year TEXT,
    completion_year TEXT,

    department TEXT DEFAULT 'CSIT',
    current_semester INTEGER DEFAULT 8,

    email TEXT,
    phone TEXT
);
CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    credit_hours REAL NOT NULL DEFAULT 3,
    semester INTEGER NOT NULL,
    teacher_id INTEGER REFERENCES teachers(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS enrollments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
    semester INTEGER NOT NULL,
    marks REAL,
    grade_letter TEXT,
    grade_point REAL,
    UNIQUE(student_id, course_id)
);
"""


def seed_if_empty(db):
    count = db.execute("SELECT COUNT(*) c FROM users").fetchone()["c"]
    if count > 0:
        return

    def add_user(username, password, role, full_name):
        cur = db.execute(
            "INSERT INTO users(username,password_hash,role,full_name) VALUES (?,?,?,?)",
            (username, generate_password_hash(password), role, full_name),
        )
        return cur.lastrowid

    # --- Admin: always created so someone can sign in on a fresh install ---
    admin_password = os.environ.get("ADMIN_PASSWORD", "admin123")
    add_user("admin", admin_password, "admin", "Registrar's Office")
    db.commit()

    if not SEED_DEMO_DATA:
        # Real deployment: stop here. The admin signs in and adds real
        # faculty, courses and students from the Registrar screens.
        return

    # --- Teachers ---
    t1_uid = add_user("teacher1", "teacher123", "teacher", "Prof. Bikash Shrestha")
    t2_uid = add_user("teacher2", "teacher123", "teacher", "Prof. Anita Karki")
    t1 = db.execute(
        "INSERT INTO teachers(user_id,designation,department) VALUES (?,?,?)",
        (t1_uid, "Assistant Professor", "CSIT"),
    ).lastrowid
    t2 = db.execute(
        "INSERT INTO teachers(user_id,designation,department) VALUES (?,?,?)",
        (t2_uid, "Lecturer", "CSIT"),
    ).lastrowid

    # --- Real Mid-West University BSc CSIT Curriculum ---
    courses = [
        # Semester 1
        ("CSIT101", "Fundamentals of Computer", 3, 1, t1),
        ("CSIT102", "Programming in C", 3, 1, t2),
        ("PHY101", "Physics", 3, 1, t1),
        ("MAT101", "Mathematics I", 3, 1, t2),
        ("CSIT103", "Digital Logic", 3, 1, t1),

        # Semester 2
        ("CSIT201", "Discrete Structure", 3, 2, t1),
        ("CSIT202", "Microprocessor and Assembly Language", 3, 2, t2),
        ("CSIT203", "Object Oriented Programming", 3, 2, t1),
        ("STA201", "Statistics", 3, 2, t2),
        ("MAT202", "Mathematics II", 3, 2, t1),

        # Semester 3
        ("CSIT301", "Data Structure and Algorithm", 3, 3, t1),
        ("CSIT302", "Computer Organization and Architecture", 3, 3, t2),
        ("MAT301", "Numerical Method", 3, 3, t1),
        ("MGT301", "Principle of Management", 3, 3, t2),
        ("CSIT303", "Computer Network", 3, 3, t1),

        # Semester 4
        ("CSIT401", "Operating System", 3, 4, t1),
        ("CSIT402", "Database Management System", 3, 4, t2),
        ("ENG401", "Technical Writing", 3, 4, t1),
        ("CSIT403", "Computer Graphics", 3, 4, t2),
        ("CSIT404", "Theory of Computation", 3, 4, t1),

        # Semester 5
        ("CSIT501", "Artificial Intelligence", 3, 5, t1),
        ("CSIT502", "System Analysis and Design", 3, 5, t2),
        ("CSIT503", "Design and Analysis of Algorithm", 3, 5, t1),
        ("CSIT504", "Compiler Design", 3, 5, t2),
        ("MGT501", "Management Information System", 3, 5, t1),

        # Semester 6
        ("CSIT601", "Simulation and Modeling", 3, 6, t1),
        ("CSIT602", "Software Engineering", 3, 6, t2),
        ("CSIT603", "Web Technology", 3, 6, t1),
        ("CSIT604", "Cryptography", 3, 6, t2),
        ("CSIT605", "Database Administration", 3, 6, t1),

        # Semester 7
        ("CSIT701", "Advanced Java", 3, 7, t1),
        ("CSIT702", "Real-Time System", 3, 7, t2),
        ("CSIT703", "Data Warehousing and Data Mining", 3, 7, t1),
        ("CSIT704", "Project Work", 3, 7, t2),
        ("CSIT705", "Network Security", 3, 7, t1),

        # Semester 8
        ("CSIT801", "Image Processing", 3, 8, t1),
        ("CSIT802", "Cloud Computing", 3, 8, t2),
        ("CSIT803", "Internship", 6, 8, t1),
        ("CSIT804", "Geographical Information System", 3, 8, t2),
    ]

    course_ids = {}
    for course in courses:
        cur = db.execute(
            """INSERT INTO courses(code,name,credit_hours,semester,teacher_id)
               VALUES (?,?,?,?,?)""",
            course,
        )
        course_ids[course[0]] = cur.lastrowid

    # --- Students ---
    students = [
        (
            "rekha", "student123", "Rekha Thapa", "CSIT-078-01", "101",
            "2003-04-21", "2021", "2025", "thaparekha2060@gmail.com",
        ),
        (
            "samir", "student123", "Samir Thapa", "CSIT-078-02", "102",
            "2006-07-26", "2021", "2025", "samir@gmail.com",
        ),
        (
            "dipesh", "student123", "Dipesh Dahal", "CSIT-078-03", "103",
            "2005-05-31", "2021", "2025", "dipesh@gmail.com",
        ),
    ]

    import random

    for uname, pwd, full, reg, roll, dob, enroll, complete, email in students:
        uid = add_user(uname, pwd, "student", full)
        sid = db.execute(
            """INSERT INTO students(
                   user_id, registration_no, roll_no, date_of_birth,
                   enrollment_year, completion_year, email
               ) VALUES (?,?,?,?,?,?,?)""",
            (uid, reg, roll, dob, enroll, complete, email),
        ).lastrowid

        random.seed(sid)
        for code, cid in course_ids.items():
            sem = next(c[3] for c in courses if c[0] == code)
            marks = round(random.uniform(55, 95), 1)
            letter, point = marks_to_grade(marks)
            db.execute(
                """INSERT INTO enrollments(
                       student_id, course_id, semester, marks, grade_letter, grade_point
                   ) VALUES (?,?,?,?,?,?)""",
                (sid, cid, sem, marks, letter, point),
            )

    db.commit()


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    seed_if_empty(db)
    db.close()


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------
def login_required(role=None):
    def decorator(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Please sign in to continue.", "error")
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                flash("You don't have access to that page.", "error")
                return redirect(url_for("dashboard_redirect"))
            return fn(*args, **kwargs)
        return wrapped
    return decorator


@app.context_processor
def inject_globals():
    return {
        "current_year": datetime.now().year,
        "session_user": session.get("full_name"),
        "session_role": session.get("role"),
    }


# ---------------------------------------------------------------------------
# Auth routes
# ---------------------------------------------------------------------------
@app.route("/", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard_redirect"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["role"] = user["role"]
            session["full_name"] = user["full_name"]
            flash(f"Welcome back, {user['full_name']}.", "success")
            return redirect(url_for("dashboard_redirect"))
        flash("Incorrect username or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("login"))


@app.route("/account/password", methods=["GET", "POST"])
@login_required()
def change_password():
    db = get_db()
    if request.method == "POST":
        current = request.form.get("current_password", "")
        new = request.form.get("new_password", "")
        confirm = request.form.get("confirm_password", "")
        user = db.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()

        if not check_password_hash(user["password_hash"], current):
            flash("Your current password doesn't match.", "error")
        elif len(new) < 6:
            flash("New password should be at least 6 characters.", "error")
        elif new != confirm:
            flash("New password and confirmation don't match.", "error")
        else:
            db.execute(
                "UPDATE users SET password_hash=? WHERE id=?",
                (generate_password_hash(new), user["id"]),
            )
            db.commit()
            flash("Password updated.", "success")
            return redirect(url_for("dashboard_redirect"))
    return render_template("account/password.html")


@app.route("/dashboard")
@login_required()
def dashboard_redirect():
    role = session.get("role")
    if role == "admin":
        return redirect(url_for("admin_dashboard"))
    if role == "teacher":
        return redirect(url_for("teacher_dashboard"))
    return redirect(url_for("student_dashboard"))


# ---------------------------------------------------------------------------
# Admin routes
# ---------------------------------------------------------------------------
@app.route("/admin")
@login_required("admin")
def admin_dashboard():
    db = get_db()
    total_students = db.execute("SELECT COUNT(*) c FROM students").fetchone()["c"]
    total_teachers = db.execute("SELECT COUNT(*) c FROM teachers").fetchone()["c"]
    total_courses = db.execute("SELECT COUNT(*) c FROM courses").fetchone()["c"]

    rows = db.execute(
        """SELECT semester, AVG(grade_point) avg_gp
           FROM enrollments WHERE grade_point IS NOT NULL
           GROUP BY semester ORDER BY semester"""
    ).fetchall()
    semester_labels = [f"Sem {r['semester']}" for r in rows]
    semester_avgs = [round(r["avg_gp"], 2) for r in rows]

    grade_rows = db.execute(
        """SELECT grade_letter, COUNT(*) c FROM enrollments
           WHERE grade_letter IS NOT NULL GROUP BY grade_letter"""
    ).fetchall()
    grade_labels = [r["grade_letter"] for r in grade_rows]
    grade_counts = [r["c"] for r in grade_rows]

    recent_students = db.execute(
        """SELECT s.roll_no, u.full_name, s.current_semester
           FROM students s JOIN users u ON u.id = s.user_id
           ORDER BY s.id DESC LIMIT 5"""
    ).fetchall()

    return render_template(
        "admin/dashboard.html",
        total_students=total_students,
        total_teachers=total_teachers,
        total_courses=total_courses,
        semester_labels=semester_labels,
        semester_avgs=semester_avgs,
        grade_labels=grade_labels,
        grade_counts=grade_counts,
        recent_students=recent_students,
    )


@app.route("/admin/reset-demo", methods=["POST"])
@login_required("admin")
def admin_reset_demo():
    if not SEED_DEMO_DATA:
        flash("Demo reset is disabled on this deployment.", "error")
        return redirect(url_for("admin_dashboard"))
    db = get_db()
    db.executescript(
        "DELETE FROM enrollments; DELETE FROM courses; DELETE FROM teachers; "
        "DELETE FROM students; DELETE FROM users;"
    )
    db.commit()
    seed_if_empty(db)
    flash("Demo data has been reset.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/students")
@login_required("admin")
def admin_students():
    db = get_db()
    q = request.args.get("q", "").strip()
    if q:
        rows = db.execute(
            """SELECT s.id, s.roll_no, u.full_name, s.department, s.current_semester, s.email
               FROM students s JOIN users u ON u.id = s.user_id
               WHERE s.roll_no LIKE ? OR u.full_name LIKE ?
               ORDER BY s.roll_no""",
            (f"%{q}%", f"%{q}%"),
        ).fetchall()
    else:
        rows = db.execute(
            """SELECT s.id, s.roll_no, u.full_name, s.department, s.current_semester, s.email
               FROM students s JOIN users u ON u.id = s.user_id ORDER BY s.roll_no"""
        ).fetchall()
    return render_template("admin/students.html", students=rows, q=q)


@app.route("/admin/students/add", methods=["GET", "POST"])
@login_required("admin")
def admin_add_student():
    db = get_db()
    if request.method == "POST":
        full_name = request.form["full_name"].strip()
        roll_no = request.form["roll_no"].strip()
        username = request.form["username"].strip()
        password = request.form["password"]
        semester = int(request.form["semester"])
        year = request.form["enrollment_year"].strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()

        existing = db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
        if existing:
            flash("That username is already taken.", "error")
            return render_template("admin/student_form.html", form=request.form)

        uid = db.execute(
            "INSERT INTO users(username,password_hash,role,full_name) VALUES (?,?,?,?)",
            (username, generate_password_hash(password), "student", full_name),
        ).lastrowid
        db.execute(
            """INSERT INTO students(user_id, roll_no, department, current_semester, enrollment_year, email, phone)
               VALUES (?,?,?,?,?,?,?)""",
            (uid, roll_no, "CSIT", semester, year, email, phone),
        )
        db.commit()
        flash(f"{full_name} has been added to the register.", "success")
        return redirect(url_for("admin_students"))

    return render_template("admin/student_form.html", form={})


@app.route("/admin/students/<int:student_id>/delete", methods=["POST"])
@login_required("admin")
def admin_delete_student(student_id):
    db = get_db()
    row = db.execute("SELECT user_id FROM students WHERE id=?", (student_id,)).fetchone()
    if row:
        db.execute("DELETE FROM users WHERE id=?", (row["user_id"],))
        db.commit()
        flash("Student record removed.", "success")
    return redirect(url_for("admin_students"))


@app.route("/admin/students/<int:student_id>/reset-password", methods=["POST"])
@login_required("admin")
def admin_reset_student_password(student_id):
    db = get_db()
    row = db.execute(
        """SELECT u.id, u.full_name FROM users u JOIN students s ON s.user_id = u.id
           WHERE s.id=?""", (student_id,)
    ).fetchone()
    if not row:
        flash("Student not found.", "error")
        return redirect(url_for("admin_students"))
    temp_password = secrets.token_urlsafe(6)
    db.execute("UPDATE users SET password_hash=? WHERE id=?",
               (generate_password_hash(temp_password), row["id"]))
    db.commit()
    flash(f"New temporary password for {row['full_name']}: {temp_password} "
          f"— share it with them directly, it won't be shown again.", "success")
    return redirect(url_for("admin_students"))


@app.route("/admin/students/<int:student_id>/ledger")
@login_required("admin")
def admin_view_ledger(student_id):
    return student_ledger_view(student_id, admin_view=True)


@app.route("/admin/courses", methods=["GET", "POST"])
@login_required("admin")
def admin_courses():
    db = get_db()
    if request.method == "POST":
        code = request.form["code"].strip().upper()
        name = request.form["name"].strip()
        credit = float(request.form["credit_hours"])
        semester = int(request.form["semester"])
        teacher_id = request.form.get("teacher_id") or None
        try:
            db.execute(
                "INSERT INTO courses(code,name,credit_hours,semester,teacher_id) VALUES (?,?,?,?,?)",
                (code, name, credit, semester, teacher_id),
            )
            db.commit()
            flash(f"Course {code} added to the curriculum.", "success")
        except sqlite3.IntegrityError:
            flash("That course code already exists.", "error")
        return redirect(url_for("admin_courses"))

    courses = db.execute(
        """SELECT c.*, u.full_name teacher_name FROM courses c
           LEFT JOIN teachers t ON t.id = c.teacher_id
           LEFT JOIN users u ON u.id = t.user_id
           ORDER BY c.semester, c.code"""
    ).fetchall()
    teachers = db.execute(
        "SELECT t.id, u.full_name FROM teachers t JOIN users u ON u.id = t.user_id"
    ).fetchall()
    return render_template("admin/courses.html", courses=courses, teachers=teachers)


@app.route("/admin/courses/<int:course_id>/delete", methods=["POST"])
@login_required("admin")
def admin_delete_course(course_id):
    db = get_db()
    db.execute("DELETE FROM courses WHERE id=?", (course_id,))
    db.commit()
    flash("Course removed from the curriculum.", "success")
    return redirect(url_for("admin_courses"))


@app.route("/admin/teachers", methods=["GET", "POST"])
@login_required("admin")
def admin_teachers():
    db = get_db()
    if request.method == "POST":
        full_name = request.form["full_name"].strip()
        username = request.form["username"].strip()
        password = request.form["password"]
        designation = request.form.get("designation", "").strip()

        existing = db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
        if existing:
            flash("That username is already taken.", "error")
        else:
            uid = db.execute(
                "INSERT INTO users(username,password_hash,role,full_name) VALUES (?,?,?,?)",
                (username, generate_password_hash(password), "teacher", full_name),
            ).lastrowid
            db.execute(
                "INSERT INTO teachers(user_id,designation,department) VALUES (?,?,?)",
                (uid, designation, "CSIT"),
            )
            db.commit()
            flash(f"{full_name} added to the faculty.", "success")
        return redirect(url_for("admin_teachers"))

    teachers = db.execute(
        """SELECT t.id, u.full_name, t.designation,
                  (SELECT COUNT(*) FROM courses c WHERE c.teacher_id = t.id) course_count
           FROM teachers t JOIN users u ON u.id = t.user_id ORDER BY u.full_name"""
    ).fetchall()
    return render_template("admin/teachers.html", teachers=teachers)


@app.route("/admin/teachers/<int:teacher_id>/reset-password", methods=["POST"])
@login_required("admin")
def admin_reset_teacher_password(teacher_id):
    db = get_db()
    row = db.execute(
        """SELECT u.id, u.full_name FROM users u JOIN teachers t ON t.user_id = u.id
           WHERE t.id=?""", (teacher_id,)
    ).fetchone()
    if not row:
        flash("Faculty member not found.", "error")
        return redirect(url_for("admin_teachers"))
    temp_password = secrets.token_urlsafe(6)
    db.execute("UPDATE users SET password_hash=? WHERE id=?",
               (generate_password_hash(temp_password), row["id"]))
    db.commit()
    flash(f"New temporary password for {row['full_name']}: {temp_password} "
          f"— share it with them directly, it won't be shown again.", "success")
    return redirect(url_for("admin_teachers"))


@app.route("/admin/enroll/<int:student_id>", methods=["GET", "POST"])
@login_required("admin")
def admin_enroll(student_id):
    db = get_db()
    student = db.execute(
        """SELECT s.*, u.full_name FROM students s JOIN users u ON u.id = s.user_id
           WHERE s.id=?""", (student_id,)
    ).fetchone()
    if not student:
        flash("Student not found.", "error")
        return redirect(url_for("admin_students"))

    if request.method == "POST":
        course_id = int(request.form["course_id"])
        semester = int(request.form["semester"])
        try:
            db.execute(
                "INSERT INTO enrollments(student_id, course_id, semester) VALUES (?,?,?)",
                (student_id, course_id, semester),
            )
            db.commit()
            flash("Student enrolled in course.", "success")
        except sqlite3.IntegrityError:
            flash("Student is already enrolled in that course.", "error")
        return redirect(url_for("admin_enroll", student_id=student_id))

    courses = db.execute("SELECT * FROM courses ORDER BY semester, code").fetchall()
    enrolled = db.execute(
        """SELECT e.*, c.code, c.name FROM enrollments e
           JOIN courses c ON c.id = e.course_id
           WHERE e.student_id=? ORDER BY e.semester, c.code""",
        (student_id,),
    ).fetchall()
    return render_template("admin/enroll.html", student=student, courses=courses, enrolled=enrolled)


# ---------------------------------------------------------------------------
# Teacher routes
# ---------------------------------------------------------------------------
def current_teacher_id():
    db = get_db()
    row = db.execute("SELECT id FROM teachers WHERE user_id=?", (session["user_id"],)).fetchone()
    return row["id"] if row else None


@app.route("/teacher")
@login_required("teacher")
def teacher_dashboard():
    db = get_db()
    tid = current_teacher_id()
    courses = db.execute(
        """SELECT c.*, (SELECT COUNT(*) FROM enrollments e WHERE e.course_id=c.id) student_count
           FROM courses c WHERE c.teacher_id=? ORDER BY c.semester, c.code""",
        (tid,),
    ).fetchall()
    return render_template("teacher/dashboard.html", courses=courses)


@app.route("/teacher/course/<int:course_id>", methods=["GET", "POST"])
@login_required("teacher")
def teacher_course(course_id):
    db = get_db()
    tid = current_teacher_id()
    course = db.execute("SELECT * FROM courses WHERE id=? AND teacher_id=?", (course_id, tid)).fetchone()
    if not course:
        flash("You are not assigned to that course.", "error")
        return redirect(url_for("teacher_dashboard"))

    if request.method == "POST":
        for key, value in request.form.items():
            if key.startswith("marks_") and value.strip() != "":
                enrollment_id = int(key.split("_")[1])
                marks = float(value)
                letter, point = marks_to_grade(marks)
                db.execute(
                    "UPDATE enrollments SET marks=?, grade_letter=?, grade_point=? WHERE id=?",
                    (marks, letter, point, enrollment_id),
                )
        db.commit()
        flash("Marks ledger updated.", "success")
        return redirect(url_for("teacher_course", course_id=course_id))

    roster = db.execute(
        """SELECT e.id enrollment_id, s.roll_no, u.full_name, e.marks, e.grade_letter
           FROM enrollments e
           JOIN students s ON s.id = e.student_id
           JOIN users u ON u.id = s.user_id
           WHERE e.course_id=? ORDER BY s.roll_no""",
        (course_id,),
    ).fetchall()
    return render_template("teacher/course.html", course=course, roster=roster)


# ---------------------------------------------------------------------------
# Student routes
# ---------------------------------------------------------------------------
def student_ledger_view(student_id, admin_view=False):
    db = get_db()
    student = db.execute(
        """SELECT s.*, u.full_name FROM students s JOIN users u ON u.id = s.user_id
           WHERE s.id=?""", (student_id,)
    ).fetchone()
    if not student:
        flash("Student record not found.", "error")
        return redirect(url_for("dashboard_redirect"))

    rows = db.execute(
        """SELECT e.*, c.code, c.name, c.credit_hours FROM enrollments e
           JOIN courses c ON c.id = e.course_id
           WHERE e.student_id=? ORDER BY e.semester, c.code""",
        (student_id,),
    ).fetchall()

    semesters = {}
    for r in rows:
        semesters.setdefault(r["semester"], []).append(r)

    semester_gpa = []
    total_points, total_credits = 0.0, 0.0
    for sem in sorted(semesters):
        courses_in_sem = semesters[sem]
        gp_courses = [c for c in courses_in_sem if c["grade_point"] is not None]
        sem_points = sum(c["grade_point"] * c["credit_hours"] for c in gp_courses)
        sem_credits = sum(c["credit_hours"] for c in gp_courses)
        gpa = round(sem_points / sem_credits, 2) if sem_credits else None
        semester_gpa.append({"semester": sem, "gpa": gpa, "courses": courses_in_sem})
        if gpa is not None:
            total_points += sem_points
            total_credits += sem_credits

    cgpa = round(total_points / total_credits, 2) if total_credits else 0.0

    template = "admin/ledger.html" if admin_view else "student/dashboard.html"
    return render_template(
        template,
        student=student,
        semester_gpa=semester_gpa,
        cgpa=cgpa,
        chart_labels=[f"Sem {s['semester']}" for s in semester_gpa if s["gpa"] is not None],
        chart_data=[s["gpa"] for s in semester_gpa if s["gpa"] is not None],
    )


@app.route("/student")
@login_required("student")
def student_dashboard():
    db = get_db()
    row = db.execute("SELECT id FROM students WHERE user_id=?", (session["user_id"],)).fetchone()
    if not row:
        flash("No student record linked to this account.", "error")
        return redirect(url_for("login"))
    return student_ledger_view(row["id"])


@app.route("/student/print")
@login_required("student")
def student_print():
    db = get_db()
    row = db.execute("SELECT id FROM students WHERE user_id=?", (session["user_id"],)).fetchone()
    resp = make_response(student_ledger_view(row["id"]))
    return resp


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
else:
    # also initialize when imported by a WSGI server (gunicorn on Render, etc.)
    init_db()
    