from flask import Flask, request, redirect, url_for, session, render_template_string
from urllib.parse import quote_plus
from html import escape
import sqlite3
import os
import hashlib
from datetime import datetime

app = Flask(__name__)
app.secret_key = "ProjectPilot_Final_2026"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

from flask import Flask, request, redirect, url_for, session, render_template_string
from urllib.parse import quote_plus
from html import escape
import sqlite3
import os
import hashlib
import tempfile
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "ProjectPilot_Final_2026")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Vercel writable temporary database location
DB_DIR = tempfile.gettempdir()
DB = os.path.join(DB_DIR, "projectpilot.db")


# =========================================================
# DATABASE
# =========================================================

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def init_db():
    conn = get_db()

    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        phone TEXT,
        password TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS profiles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER UNIQUE NOT NULL,
        department TEXT DEFAULT 'CSE',
        year TEXT DEFAULT '2',
        semester TEXT DEFAULT '3',
        scheme TEXT DEFAULT 'VTU',
        subjects TEXT DEFAULT '',
        skills TEXT DEFAULT '',
        career_goal TEXT DEFAULT '',
        location TEXT DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        department TEXT NOT NULL,
        semester TEXT NOT NULL,
        subject TEXT NOT NULL,
        unit TEXT NOT NULL,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        source_name TEXT NOT NULL,
        source_url TEXT NOT NULL,
        last_verified TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS opportunities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kind TEXT NOT NULL,
        title TEXT NOT NULL,
        organizer TEXT NOT NULL,
        description TEXT NOT NULL,
        departments TEXT NOT NULL,
        skills TEXT NOT NULL,
        eligibility TEXT NOT NULL,
        location TEXT NOT NULL,
        mode TEXT NOT NULL,
        venue TEXT NOT NULL,
        deadline TEXT NOT NULL,
        stipend TEXT NOT NULL,
        prize TEXT NOT NULL,
        fee TEXT NOT NULL,
        team_size TEXT NOT NULL,
        judging TEXT NOT NULL,
        source_url TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL DEFAULT 0,
        project_name TEXT NOT NULL DEFAULT '',
        problem TEXT DEFAULT '',
        description TEXT DEFAULT '',
        target_users TEXT DEFAULT '',
        how_it_works TEXT DEFAULT '',
        features TEXT DEFAULT '',
        technologies TEXT DEFAULT '',
        innovation TEXT DEFAULT '',
        impact TEXT DEFAULT '',
        results TEXT DEFAULT '',
        scalability TEXT DEFAULT '',
        testing TEXT DEFAULT '',
        deployment TEXT DEFAULT '',
        github TEXT DEFAULT '',
        role TEXT DEFAULT '',
        challenges TEXT DEFAULT '',
        score INTEGER DEFAULT 0,
        industry_level TEXT DEFAULT '',
        problem_score INTEGER DEFAULT 0,
        technical_score INTEGER DEFAULT 0,
        branch_relevance INTEGER DEFAULT 0,
        student_level_score INTEGER DEFAULT 0,
        career_alignment_score INTEGER DEFAULT 0,
        innovation_score INTEGER DEFAULT 0,
        impact_score INTEGER DEFAULT 0,
        functionality_score INTEGER DEFAULT 0,
        testing_score INTEGER DEFAULT 0,
        deployment_score INTEGER DEFAULT 0,
        skill_alignment_score INTEGER DEFAULT 0,
        expected_description TEXT DEFAULT '',
        industry_comparison TEXT DEFAULT '',
        missing_items TEXT DEFAULT '[]',
        interview_questions TEXT DEFAULT '[]',
        created_at TEXT NOT NULL DEFAULT '',
        updated_at TEXT NOT NULL DEFAULT '',
        title TEXT DEFAULT '',
        deployed TEXT DEFAULT ''
    );

    CREATE TABLE IF NOT EXISTS quiz_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        subject TEXT NOT NULL,
        score INTEGER NOT NULL,
        total INTEGER NOT NULL,
        created_at TEXT NOT NULL
    );
    """)

    # -----------------------------------------------------
    # BACKWARD-COMPATIBLE SCHEMA MIGRATION
    # -----------------------------------------------------
    def ensure_column(table, column, definition):
        cols = {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        if column not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
            return True
        return False

    # Old versions of ProjectPilot used different columns. Upgrade them
    # instead of asking the user to delete projectpilot.db.
    ensure_column("users", "password", "TEXT DEFAULT ''")
    ensure_column("users", "password_hash", "TEXT DEFAULT ''")
    ensure_column("users", "email_verified", "INTEGER NOT NULL DEFAULT 0")
    ensure_column("users", "phone_verified", "INTEGER NOT NULL DEFAULT 0")
    ensure_column("users", "created_at", "TEXT NOT NULL DEFAULT ''")
    ensure_column("users", "updated_at", "TEXT NOT NULL DEFAULT ''")

    user_cols = {r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
    if "password_hash" in user_cols and "password" in user_cols:
        conn.execute("""
            UPDATE users
            SET password=password_hash
            WHERE (password IS NULL OR password='')
              AND password_hash IS NOT NULL
              AND password_hash<>''
        """)

    for col, definition in {
        "scheme": "TEXT DEFAULT 'VTU'",
        "subjects": "TEXT DEFAULT ''",
        "skills": "TEXT DEFAULT ''",
        "career_goal": "TEXT DEFAULT ''",
        "location": "TEXT DEFAULT ''",
        "year": "TEXT DEFAULT '2'",
        "semester": "TEXT DEFAULT '3'",
        "department": "TEXT DEFAULT 'CSE'"
    }.items():
        ensure_column("profiles", col, definition)

    for col, definition in {
        "department": "TEXT DEFAULT 'CSE'",
        "semester": "TEXT DEFAULT '1'",
        "subject": "TEXT DEFAULT ''",
        "unit": "TEXT DEFAULT ''",
        "title": "TEXT DEFAULT ''",
        "content": "TEXT DEFAULT ''",
        "source_name": "TEXT DEFAULT 'ProjectPilot Academic Resource'",
        "source_url": "TEXT DEFAULT 'https://vtu.ac.in/'",
        "last_verified": "TEXT DEFAULT ''",
        "created_at": "TEXT DEFAULT ''"
    }.items():
        ensure_column("notes", col, definition)

    # This is the important old-database fix for the project analyser.
    # Keep fresh databases and older projectpilot.db files compatible with
    # the complete project-entry and project-analysis forms.
    for col, definition in {
        "user_id": "INTEGER NOT NULL DEFAULT 0",
        "project_name": "TEXT NOT NULL DEFAULT ''",
        "problem": "TEXT DEFAULT ''",
        "description": "TEXT DEFAULT ''",
        "target_users": "TEXT DEFAULT ''",
        "how_it_works": "TEXT DEFAULT ''",
        "features": "TEXT DEFAULT ''",
        "technologies": "TEXT DEFAULT ''",
        "innovation": "TEXT DEFAULT ''",
        "impact": "TEXT DEFAULT ''",
        "results": "TEXT DEFAULT ''",
        "scalability": "TEXT DEFAULT ''",
        "testing": "TEXT DEFAULT ''",
        "deployment": "TEXT DEFAULT ''",
        "github": "TEXT DEFAULT ''",
        "role": "TEXT DEFAULT ''",
        "challenges": "TEXT DEFAULT ''",
        "score": "INTEGER DEFAULT 0",
        "industry_level": "TEXT DEFAULT ''",
        "problem_score": "INTEGER DEFAULT 0",
        "technical_score": "INTEGER DEFAULT 0",
        "branch_relevance": "INTEGER DEFAULT 0",
        "student_level_score": "INTEGER DEFAULT 0",
        "career_alignment_score": "INTEGER DEFAULT 0",
        "innovation_score": "INTEGER DEFAULT 0",
        "impact_score": "INTEGER DEFAULT 0",
        "functionality_score": "INTEGER DEFAULT 0",
        "testing_score": "INTEGER DEFAULT 0",
        "deployment_score": "INTEGER DEFAULT 0",
        "skill_alignment_score": "INTEGER DEFAULT 0",
        "expected_description": "TEXT DEFAULT ''",
        "industry_comparison": "TEXT DEFAULT ''",
        "missing_items": "TEXT DEFAULT '[]'",
        "interview_questions": "TEXT DEFAULT '[]'",
        "created_at": "TEXT NOT NULL DEFAULT ''",
        "updated_at": "TEXT NOT NULL DEFAULT ''",
        "title": "TEXT DEFAULT ''",
        "deployed": "TEXT DEFAULT ''"
    }.items():
        ensure_column("projects", col, definition)

    project_cols = {r[1] for r in conn.execute("PRAGMA table_info(projects)").fetchall()}
    if "name" in project_cols:
        conn.execute("""
            UPDATE projects
            SET title=name
            WHERE (title IS NULL OR title='')
              AND name IS NOT NULL
        """)
    if "project_name" in project_cols:
        conn.execute("""
            UPDATE projects
            SET title=project_name
            WHERE (title IS NULL OR title='')
              AND project_name IS NOT NULL
        """)

    for col, definition in {
        "user_id": "INTEGER DEFAULT 0",
        "subject": "TEXT DEFAULT ''",
        "score": "INTEGER DEFAULT 0",
        "total": "INTEGER DEFAULT 0",
        "created_at": "TEXT DEFAULT ''"
    }.items():
        ensure_column("quiz_results", col, definition)

    conn.commit()

    # -----------------------------------------------------
    # LARGE ACADEMIC LIBRARY
    # -----------------------------------------------------

    if True:

        subjects_by_department = {

            "CSE": [
                "Engineering Mathematics",
                "Programming in C",
                "Data Structures",
                "Java Programming",
                "Database Management Systems",
                "Computer Networks",
                "Operating Systems",
                "Software Engineering",
                "Web Technology",
                "Artificial Intelligence",
                "Machine Learning",
                "Cloud Computing"
            ],

            "ISE": [
                "Engineering Mathematics",
                "Programming",
                "Data Structures",
                "Database Management Systems",
                "Computer Networks",
                "Operating Systems",
                "Software Engineering",
                "Web Technology",
                "Artificial Intelligence",
                "Cloud Computing"
            ],

            "AIML": [
                "Engineering Mathematics",
                "Programming",
                "Data Structures",
                "Database Management Systems",
                "Artificial Intelligence",
                "Machine Learning",
                "Deep Learning",
                "Computer Networks",
                "Cloud Computing",
                "Data Analytics"
            ],

            "ECE": [
                "Engineering Mathematics",
                "Basic Electronics",
                "Digital Electronics",
                "Signals and Systems",
                "Microprocessors",
                "Communication Systems",
                "VLSI",
                "Embedded Systems",
                "Control Systems"
            ],

            "EEE": [
                "Engineering Mathematics",
                "Electrical Circuits",
                "Electrical Machines",
                "Power Systems",
                "Control Systems",
                "Power Electronics",
                "Digital Signal Processing",
                "Renewable Energy"
            ],

            "ME": [
                "Engineering Mathematics",
                "Engineering Mechanics",
                "Thermodynamics",
                "Fluid Mechanics",
                "Manufacturing Processes",
                "Machine Design",
                "Heat Transfer",
                "CAD"
            ],

            "CV": [
                "Engineering Mathematics",
                "Engineering Mechanics",
                "Building Materials",
                "Surveying",
                "Structural Analysis",
                "Geotechnical Engineering",
                "Transportation Engineering",
                "Environmental Engineering"
            ],

            "AE": [
                "Engineering Mathematics",
                "Engineering Mechanics",
                "Aerodynamics",
                "Aircraft Structures",
                "Propulsion",
                "Flight Mechanics",
                "Avionics",
                "Aircraft Design"
            ]
        }

        now = datetime.now().strftime("%Y-%m-%d")

        notes = []

        for department, subjects in subjects_by_department.items():

            for semester in range(1, 9):

                for subject in subjects:

                    for unit in range(1, 6):

                        content = f"""
{subject}
Semester {semester}
Unit {unit}

OVERVIEW
This topic belongs to the {subject} curriculum and is organized for
semester-wise student learning.

CORE CONCEPTS
• Understand the fundamental terminology.
• Learn the important definitions and principles.
• Study the relationships between major concepts.
• Practice examples related to the topic.
• Review important examination points.

LEARNING METHOD
1. Read the concept.
2. Understand the examples.
3. Practice questions.
4. Take the ProjectPilot quiz.
5. Review incorrect answers.
6. Revisit the weak topic.

REVISION POINTS
• Definitions
• Important concepts
• Diagrams where applicable
• Algorithms/formulas where applicable
• Applications
• Advantages and limitations
• Examination-oriented questions

TUTOR CONNECTION
ProjectPilot uses this subject and topic to generate the
personalized learning path and quiz for the student's profile.

IMPORTANT
This application organizes academic resources according to the
student's department and semester. Official VTU documents should
always be checked for the latest syllabus, scheme and regulations.
"""

                        notes.append((
                            department,
                            str(semester),
                            subject,
                            f"Unit {unit}",
                            f"{subject} - Unit {unit} Complete Notes",
                            content,
                            "VTU / ProjectPilot Academic Resource",
                            "https://vtu.ac.in/",
                            now,
                            now
                        ))

        # Insert only missing department/semester/subject/unit combinations.
        # This expands an old partial database (for example, only CSE semester 3)
        # into the complete 1-8 semester library without duplicating existing notes.
        for note_row in notes:
            exists = conn.execute("""
                SELECT 1 FROM notes
                WHERE department=? AND semester=? AND subject=? AND unit=?
                LIMIT 1
            """, note_row[:4]).fetchone()
            if not exists:
                conn.execute("""
                    INSERT INTO notes
                    (department, semester, subject, unit, title,
                     content, source_name, source_url, last_verified, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, note_row)

    # -----------------------------------------------------
    # INTERNSHIPS + HACKATHONS
    # -----------------------------------------------------

    if conn.execute(
        "SELECT COUNT(*) FROM opportunities"
    ).fetchone()[0] == 0:

        opportunities = [

            (
                "internship",
                "AICTE Internship Opportunities",
                "AICTE",
                "Internship opportunities available through the AICTE ecosystem.",
                "CSE,ISE,AIML,ECE,EEE,ME,CV,AE",
                "Programming,Communication,Technical Skills,Problem Solving",
                "Eligibility varies according to the individual internship listing.",
                "India",
                "Varies",
                "Host organization venue / online as announced",
                "Check official listing",
                "As announced",
                "Not applicable",
                "As announced",
                "As announced",
                "As announced",
                "https://internship.aicte-india.org/"
            ),

            (
                "internship",
                "FOSSEE Internship",
                "FOSSEE",
                "Open-source software and technical internship opportunities.",
                "CSE,ISE,AIML,ECE,EEE",
                "Python,Programming,Git,Open Source",
                "Eligibility depends on the current official programme.",
                "India",
                "Online / as announced",
                "Online / host organization",
                "Check official listing",
                "As announced",
                "Not applicable",
                "As announced",
                "As announced",
                "As announced",
                "https://fossee.in/"
            ),

            (
                "internship",
                "DRDO Internship Opportunities",
                "DRDO",
                "Technical and research internship opportunities in eligible laboratories.",
                "CSE,ISE,AIML,ECE,EEE,ME,CV,AE",
                "Engineering,Programming,Research",
                "Eligibility depends on laboratory and current notification.",
                "India",
                "On-site",
                "Relevant DRDO laboratory",
                "Check current notification",
                "As notified",
                "Not applicable",
                "As notified",
                "As notified",
                "As notified",
                "https://www.drdo.gov.in/"
            ),

            (
                "hackathon",
                "Smart India Hackathon",
                "Government of India",
                "National innovation hackathon involving software and hardware problem statements.",
                "CSE,ISE,AIML,ECE,EEE,ME,CV,AE",
                "Programming,AI,Web Development,Problem Solving,Teamwork",
                "Eligibility and team rules depend on the current edition.",
                "India",
                "Hybrid",
                "Officially announced SIH venue",
                "Check current edition",
                "Not applicable",
                "Prizes announced for current edition",
                "Current edition rules",
                "Current edition rules",
                "Innovation,implementation,presentation",
                "https://www.sih.gov.in/"
            ),

            (
                "hackathon",
                "Devfolio Hackathons",
                "Various Organizers",
                "Technology hackathon directory containing multiple developer events.",
                "CSE,ISE,AIML,ECE,EEE",
                "Programming,AI,Web,Blockchain,Design",
                "Event-specific eligibility.",
                "India / Global",
                "Online / On-site",
                "Event-specific venue",
                "Event-specific",
                "Not applicable",
                "Event-specific",
                "Event-specific",
                "Event-specific",
                "Event-specific",
                "https://devfolio.co/hackathons"
            )
        ]

        conn.executemany("""
            INSERT INTO opportunities
            (kind,title,organizer,description,departments,skills,
             eligibility,location,mode,venue,deadline,stipend,prize,
             fee,team_size,judging,source_url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, opportunities)

    conn.commit()
    conn.close()


# =========================================================
# HELPERS
# =========================================================

def user():
    uid = session.get("user_id")

    if not uid:
        return None

    conn = get_db()

    result = conn.execute(
        "SELECT * FROM users WHERE id=?",
        (uid,)
    ).fetchone()

    conn.close()

    return result


def profile():
    u = user()

    if not u:
        return None

    conn = get_db()

    result = conn.execute(
        "SELECT * FROM profiles WHERE user_id=?",
        (u["id"],)
    ).fetchone()

    # Create a default profile for older accounts that have no profile row.
    if result is None:
        conn.execute("INSERT OR IGNORE INTO profiles (user_id) VALUES (?)", (u["id"],))
        conn.commit()
        result = conn.execute(
            "SELECT * FROM profiles WHERE user_id=?",
            (u["id"],)
        ).fetchone()

    conn.close()

    return result


def match_score(opportunity, student_profile):

    if not student_profile:
        return 0

    score = 0

    department = student_profile["department"].lower()
    skills = student_profile["skills"].lower()
    goal = student_profile["career_goal"].lower()
    location = student_profile["location"].lower()

    opportunity_departments = opportunity["departments"].lower()
    opportunity_skills = opportunity["skills"].lower()
    opportunity_description = opportunity["description"].lower()
    opportunity_location = opportunity["location"].lower()

    # Department match
    if department in opportunity_departments:
        score += 30

    # Skill matching
    if skills:

        skill_list = [
            x.strip()
            for x in skills.split(",")
            if x.strip()
        ]

        for skill in skill_list:

            if skill in opportunity_skills:
                score += 8

            elif skill in opportunity_description:
                score += 5

    # Career goal
    if goal:

        goals = [
            x.strip()
            for x in goal.split(",")
            if x.strip()
        ]

        for g in goals:

            if g in opportunity_skills:
                score += 7

            elif g in opportunity_description:
                score += 5

    # Location
    if location and location in opportunity_location:
        score += 10

    return min(score, 100)


# =========================================================
# CSS
# =========================================================

CSS = """
* {
    box-sizing: border-box;
}

body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: #f4f7fb;
    color: #172033;
}

nav {
    background: #111827;
    padding: 16px 5%;
    display: flex;
    gap: 18px;
    align-items: center;
    flex-wrap: wrap;
}

nav a {
    color: white;
    text-decoration: none;
}

.brand {
    font-size: 22px;
    font-weight: bold;
    margin-right: auto;
}

.container {
    width: min(1200px, 92%);
    margin: 30px auto;
}

.hero {
    padding: 70px 30px;
    text-align: center;
    background: linear-gradient(135deg,#dbeafe,#eef2ff);
    border-radius: 25px;
    margin-bottom: 25px;
}

.hero h1 {
    font-size: 50px;
    margin: 0;
}

.grid {
    display: grid;
    grid-template-columns:
        repeat(auto-fit,minmax(280px,1fr));
    gap: 20px;
}

.card {
    background: white;
    border-radius: 18px;
    padding: 24px;
    margin: 18px 0;
    box-shadow: 0 5px 25px rgba(0,0,0,.07);
}

.btn,
button {
    display: inline-block;
    background: #2563eb;
    color: white;
    border: none;
    border-radius: 10px;
    padding: 11px 17px;
    text-decoration: none;
    cursor: pointer;
}

input,
textarea,
select {
    width: 100%;
    padding: 13px;
    border: 1px solid #ccd4e0;
    border-radius: 10px;
    margin: 7px 0 14px;
}

textarea {
    min-height: 150px;
}

.form {
    max-width: 700px;
    margin: auto;
}

.tag {
    background: #e0e7ff;
    padding: 6px 10px;
    border-radius: 20px;
    display: inline-block;
}

.score {
    font-size: 48px;
    font-weight: bold;
    color: #2563eb;
}

.note {
    white-space: pre-wrap;
    line-height: 1.8;
}

.error {
    color: #b91c1c;
    font-weight: bold;
}

.success {
    color: #15803d;
    font-weight: bold;
}
"""


# =========================================================
# TEMPLATE WRAPPER
# =========================================================

def page(title, body):

    u = user()

    nav = f"""
    <nav>
        <a class="brand" href="/">ProjectPilot</a>
        <a href="/notes">Notes</a>
        <a href="/roadmap">Roadmap</a>
        <a href="/tutor">Tutor</a>
        <a href="/internships">Internships</a>
        <a href="/hackathons">Hackathons</a>
        <a href="/projects">Projects</a>
        <a href="/project-match">Project Match</a>
        <a href="/project-ideas">Project Ideas</a>
        <a href="/industry">Industry</a>
    """

    if u:
        nav += """
        <a href="/dashboard">Dashboard</a>
        <a href="/profile">Profile</a>
        <a href="/logout">Logout</a>
        """
    else:
        nav += """
        <a href="/login">Login</a>
        <a href="/signup">Sign up</a>
        """

    nav += "</nav>"

    return f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} - ProjectPilot</title>
<style>{CSS}</style>
</head>
<body>
{nav}

<div class="container">

{body}

</div>
</body>
</html>
"""


# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():

    body = """
    <section class="hero">

        <h1>ProjectPilot</h1>

        <h2>Your complete student career & learning companion</h2>

        <p>
        Personalized notes, tutor, quizzes, roadmap,
        internships, hackathons and project analysis.
        </p>

        <br>

        <a class="btn" href="/signup">
            Create Student Account
        </a>

        <a class="btn" href="/login">
            Existing User Login
        </a>

    </section>

    <div class="grid">

        <div class="card">
            <h2>📚 Academic Notes</h2>
            <p>
            Semester 1 to Semester 8 resources.
            Filtered according to department and student profile.
            </p>
        </div>

        <div class="card">
            <h2>🤖 Personalized Tutor</h2>
            <p>
            Tutor follows the student's semester,
            subjects and learning topics.
            </p>
        </div>

        <div class="card">
            <h2>📝 Personalized Quiz</h2>
            <p>
            Quizzes are generated around the subjects
            selected in the student's profile.
            </p>
        </div>

        <div class="card">
            <h2>💼 Internships</h2>
            <p>
            Eligibility, location, venue and profile match score.
            </p>
        </div>

        <div class="card">
            <h2>🏆 Hackathons</h2>
            <p>
            Venue, mode, team size, prizes, judging and
            profile/project relevance.
            </p>
        </div>

        <div class="card">
            <h2>🚀 Project Analysis</h2>
            <p>
            Analyze technologies, GitHub, deployment,
            documentation and career readiness.
            </p>
        </div>

    </div>
    """

    return page("Home", body)


# =========================================================
# SIGN UP
# =========================================================

@app.route("/signup", methods=["GET", "POST"])
def signup():

    error = ""

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        if not name or not email or not password:
            error = "Please fill all required fields."

        else:

            conn = get_db()

            try:

                cursor = conn.execute("""
                    INSERT INTO users
                    (name,email,phone,password)
                    VALUES (?,?,?,?)
                """, (
                    name,
                    email,
                    phone,
                    hash_password(password)
                ))

                uid = cursor.lastrowid

                conn.execute("""
                    INSERT INTO profiles
                    (user_id)
                    VALUES (?)
                """, (uid,))

                conn.commit()

                session["user_id"] = uid

                conn.close()

                return redirect("/profile")

            except sqlite3.IntegrityError:

                conn.rollback()
                conn.close()
                error = "An account with this email already exists. Please log in."

    body = f"""

    <div class="card form">

        <h1>Create Account</h1>

        <p class="error">{error}</p>

        <form method="POST">

            <label>Name</label>
            <input name="name" required>

            <label>Email</label>
            <input type="email" name="email" required>

            <label>Phone Number</label>
            <input name="phone">

            <label>Password</label>
            <input type="password" name="password" required>

            <button>Create Account</button>

        </form>

        <p>
        Already have an account?
        <a href="/login">Login here</a>
        </p>

    </div>
    """

    return page("Sign Up", body)


# =========================================================
# LOGIN
# =========================================================

@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE lower(trim(email))=? LIMIT 1",
            (email,)
        ).fetchone()
        conn.close()

        valid = False

        if user:
            stored_hash = user["password_hash"] or ""

            try:
                stored_password = user["password"] or ""
            except (KeyError, IndexError):
                stored_password = ""

            if stored_hash:
                if stored_hash == hash_password(password):
                    valid = True

                if not valid:
                    try:
                        from werkzeug.security import check_password_hash
                        valid = check_password_hash(stored_hash, password)
                    except Exception:
                        valid = False

            if not valid and stored_password:
                valid = stored_password == hash_password(password)

        if valid:
            session.clear()
            session["user_id"] = user["id"]
            return redirect("/dashboard")

        error = "Invalid email or password."

    body = f"""
    <div class="card form">
        <h1>Login</h1>
        <p class="error">{error}</p>
        <form method="POST">
            <label>Email</label>
            <input type="email" name="email" required>

            <label>Password</label>
            <input type="password" name="password" required>

            <button>Login</button>
        </form>
        <p>
            New user?
            <a href="/signup">Create account</a>
        </p>
    </div>
    """

    return page("Login", body)


@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")


# =========================================================
# PROFILE
# =========================================================

@app.route("/profile", methods=["GET", "POST"])
def profile_page():

    u = user()

    if not u:
        return redirect("/login")

    conn = get_db()

    if request.method == "POST":

        conn.execute("""
            UPDATE profiles
            SET department=?,
                year=?,
                semester=?,
                scheme=?,
                subjects=?,
                skills=?,
                career_goal=?,
                location=?
            WHERE user_id=?
        """, (
            request.form.get("department", "CSE"),
            request.form.get("year", "2"),
            request.form.get("semester", "3"),
            request.form.get("scheme", "VTU"),
            request.form.get("subjects", ""),
            request.form.get("skills", ""),
            request.form.get("career_goal", ""),
            request.form.get("location", ""),
            u["id"]
        ))

        conn.commit()

    p = conn.execute("""
        SELECT *
        FROM profiles
        WHERE user_id=?
    """, (u["id"],)).fetchone()

    if not p:
        conn.execute("INSERT INTO profiles (user_id) VALUES (?)", (u["id"],))
        conn.commit()
        p = conn.execute("SELECT * FROM profiles WHERE user_id=?", (u["id"],)).fetchone()

    conn.close()

    body = f"""

    <div class="card form">

        <h1>Student Profile</h1>

        <p>
        Your profile controls your Notes,
        Tutor, Quiz, Internship and Hackathon recommendations.
        </p>

        <form method="POST">

            <label>Department</label>
            <input name="department"
                   value="{p['department']}"
                   placeholder="CSE / ISE / AIML / ECE">

            <label>Year</label>
            <input name="year"
                   value="{p['year']}">

            <label>Semester</label>
            <select name="semester">
    """

    for i in range(1, 9):

        selected = "selected" if str(p["semester"]) == str(i) else ""

        body += f"""
                <option value="{i}" {selected}>
                    Semester {i}
                </option>
        """

    body += f"""

            </select>

            <label>VTU Scheme</label>
            <input name="scheme"
                   value="{p['scheme']}">

            <label>Subjects</label>
            <input name="subjects"
                   value="{p['subjects']}"
                   placeholder="Data Structures, Java Programming">

            <label>Skills</label>
            <input name="skills"
                   value="{p['skills']}"
                   placeholder="Python, Java, SQL, React">

            <label>Career Goal</label>
            <input name="career_goal"
                   value="{p['career_goal']}"
                   placeholder="Software Developer, AI Engineer">

            <label>Preferred Location</label>
            <input name="location"
                   value="{p['location']}"
                   placeholder="Bangalore, Hyderabad">

            <button>Save Profile</button>

        </form>

    </div>
    """

    return page("Profile", body)


# =========================================================
# DASHBOARD
# =========================================================

@app.route("/dashboard")
def dashboard():

    u = user()

    if not u:
        return redirect("/login")

    p = profile()

    body = f"""

    <h1>Welcome, {u['name']} 👋</h1>

    <div class="card">

        <h2>Your Learning Profile</h2>

        <p>
        <b>Department:</b> {p['department']}
        </p>

        <p>
        <b>Year:</b> {p['year']}
        </p>

        <p>
        <b>Semester:</b> {p['semester']}
        </p>

        <p>
        <b>Subjects:</b> {p['subjects'] or 'Not specified'}
        </p>

    </div>

    <div class="grid">

        <div class="card">
            <h2>📚 Notes</h2>
            <a class="btn" href="/notes">
                Open Notes
            </a>
        </div>

        <div class="card">
            <h2>🤖 Tutor</h2>
            <a class="btn" href="/tutor">
                Start Tutor
            </a>
        </div>

        <div class="card">
            <h2>🗺 Roadmap</h2>
            <a class="btn" href="/roadmap">
                View Roadmap
            </a>
        </div>

        <div class="card">
            <h2>💼 Internships</h2>
            <a class="btn" href="/internships">
                Find Internships
            </a>
        </div>

        <div class="card">
            <h2>🏆 Hackathons</h2>
            <a class="btn" href="/hackathons">
                Find Hackathons
            </a>
        </div>

        <div class="card">
            <h2>🚀 Projects</h2>
            <a class="btn" href="/projects">
                Analyze Projects
            </a>
        </div>

    </div>
    """

    return page("Dashboard", body)


# =========================================================
# NOTES
# =========================================================

@app.route("/notes")
def notes():
    p = profile()

    department = request.args.get("department", "").strip()
    semester = request.args.get("semester", "").strip()
    subject = request.args.get("subject", "").strip()

    # If the user is logged in and has a profile, use it as the initial
    # selection only. The Notes page itself does NOT require login.
    if not department and p:
        department = p["department"] or ""
    if not semester and p:
        semester = p["semester"] or ""

    subjects_by_department = {
        "CSE": [
            "Engineering Mathematics", "Programming in C", "Data Structures",
            "Java Programming", "Database Management Systems", "Computer Networks",
            "Operating Systems", "Software Engineering", "Web Technology",
            "Artificial Intelligence", "Machine Learning", "Cloud Computing"
        ],
        "ISE": [
            "Engineering Mathematics", "Programming", "Data Structures",
            "Database Management Systems", "Computer Networks", "Operating Systems",
            "Software Engineering", "Web Technology", "Artificial Intelligence",
            "Cloud Computing"
        ],
        "AIML": [
            "Engineering Mathematics", "Programming", "Data Structures",
            "Database Management Systems", "Artificial Intelligence",
            "Machine Learning", "Deep Learning", "Computer Networks",
            "Cloud Computing", "Data Analytics"
        ],
        "ECE": [
            "Engineering Mathematics", "Basic Electronics", "Digital Electronics",
            "Signals and Systems", "Microprocessors", "Communication Systems",
            "VLSI", "Embedded Systems", "Control Systems"
        ],
        "EEE": [
            "Engineering Mathematics", "Electrical Circuits", "Electrical Machines",
            "Power Systems", "Control Systems", "Power Electronics",
            "Digital Signal Processing", "Renewable Energy"
        ],
        "ME": [
            "Engineering Mathematics", "Engineering Mechanics", "Thermodynamics",
            "Fluid Mechanics", "Manufacturing Processes", "Machine Design",
            "Heat Transfer", "CAD"
        ],
        "CV": [
            "Engineering Mathematics", "Engineering Mechanics", "Building Materials",
            "Surveying", "Structural Analysis", "Geotechnical Engineering",
            "Transportation Engineering", "Environmental Engineering"
        ],
        "AE": [
            "Engineering Mathematics", "Engineering Mechanics", "Aerodynamics",
            "Aircraft Structures", "Propulsion", "Flight Mechanics",
            "Avionics", "Aircraft Design"
        ]
    }

    departments = list(subjects_by_department.keys())
    subjects = []
    rows = []

    conn = get_db()

    if department and semester:
        db_subjects = [
            r["subject"] for r in conn.execute("""
                SELECT DISTINCT subject
                FROM notes
                WHERE department=? AND semester=?
                  AND subject IS NOT NULL AND TRIM(subject)<>''
                ORDER BY subject
            """, (department, semester)).fetchall()
        ]

        # Always show a subject selector, even if an old DB has no rows.
        subjects = db_subjects or subjects_by_department.get(department, [])

        if subject and subject in subjects:
            count = conn.execute("""
                SELECT COUNT(*) AS c FROM notes
                WHERE department=? AND semester=? AND subject=?
            """, (department, semester, subject)).fetchone()["c"]

            # Make the five unit entries available for every selected subject
            # without requiring the user to manually repair the database.
            if count == 0:
                now = datetime.now().isoformat()
                for i in range(1, 6):
                    unit = f"Unit {i}"
                    conn.execute("""
                        INSERT INTO notes
                        (department,semester,subject,unit,title,content,
                         source_name,source_url,last_verified,created_at)
                        VALUES (?,?,?,?,?,?,?,?,?,?)
                    """, (
                        department, semester, subject, unit,
                        f"{subject} - {unit} Notes",
                        f"""
{subject}
Department: {department}
Semester: {semester}
{unit}

CORE STUDY NOTES
• Important definitions and terminology
• Fundamental concepts and principles
• Examples and applications
• Examination-oriented points
• Revision topics

Use the official university syllabus and prescribed textbook
for the authoritative detailed academic content.
""".strip(),
                        "ProjectPilot Academic Resource",
                        "https://vtu.ac.in/",
                        datetime.now().strftime("%Y-%m-%d"),
                        now
                    ))
                conn.commit()

            rows = conn.execute("""
                SELECT * FROM notes
                WHERE department=? AND semester=? AND subject=?
                ORDER BY id
            """, (department, semester, subject)).fetchall()

    conn.close()

    body = """
    <h1>📚 Notes & Handouts</h1>
    <div class="card form">
        <h2>Choose Notes</h2>
        <form method="GET">
            <label>Department</label>
            <select name="department" required onchange="this.form.submit()">
                <option value="">Select Department</option>
    """

    for d in departments:
        body += f'<option value="{escape(d)}" {"selected" if d==department else ""}>{escape(d)}</option>'

    body += """
            </select>

            <label>Semester</label>
            <select name="semester" required onchange="this.form.submit()">
                <option value="">Select Semester</option>
    """

    for i in range(1, 9):
        body += f'<option value="{i}" {"selected" if str(i)==str(semester) else ""}>Semester {i}</option>'

    body += "</select>"

    if department and semester:
        body += """
            <label>Subject</label>
            <select name="subject" required onchange="this.form.submit()">
                <option value="">Select Subject</option>
        """
        for s in subjects:
            body += f'<option value="{escape(s)}" {"selected" if s==subject else ""}>{escape(s)}</option>'
        body += "</select>"

    body += "</form></div>"

    if department and semester and not subject:
        body += f"<h2>📖 Subjects — {escape(department)}, Semester {escape(semester)}</h2><div class='grid'>"
        for s in subjects:
            body += f"""
            <div class="card">
                <h2>{escape(s)}</h2>
                <a class="btn" href="/notes?department={quote_plus(department)}&semester={quote_plus(semester)}&subject={quote_plus(s)}">
                    Open Subject
                </a>
            </div>
            """
        body += "</div>"

    elif department and semester and subject:
        body += f"<h2>{escape(subject)} — Semester {escape(semester)}</h2><div class='grid'>"
        for n in rows:
            body += f"""
            <div class="card">
                <span class="tag">{escape(n["unit"])}</span>
                <h2>{escape(n["title"])}</h2>
                <p>{escape((n["content"] or "")[:300])}...</p>
                <a class="btn" href="/notes/{n["id"]}">Read Full Notes</a>
            </div>
            """
        body += "</div>"
    else:
        body += """
        <div class="card">
            <h2>Select Department → Semester → Subject</h2>
            <p>The subjects will appear after you select the semester.</p>
        </div>
        """

    return page("Notes", body)


# =========================================================
# NOTE DETAIL
# =========================================================

@app.route("/notes/<int:note_id>")
def note_detail(note_id):

    conn = get_db()

    note = conn.execute("""
        SELECT *
        FROM notes
        WHERE id=?
    """, (note_id,)).fetchone()

    conn.close()

    if not note:

        return page(
            "Not Found",
            "<div class='card'><h1>Note not found</h1></div>"
        ), 404

    body = f"""

    <div class="card">

        <span class="tag">
            {note['subject']}
        </span>

        <h1>
            {note['title']}
        </h1>

        <h3>
            {note['unit']}
            · Semester {note['semester']}
        </h3>

        <div class="note">
            {note['content']}
        </div>

        <hr>

        <p>
        <b>Source:</b>
        {note['source_name']}
        </p>

        <p>
        <b>Verified:</b>
        {note["last_verified"] or "Not specified"}
        </p>

        <a class="btn"
           href="{note['source_url']}"
           target="_blank">
           Open Official VTU Source
        </a>

    </div>
    """

    return page(note["title"], body)


# =========================================================
# ROADMAP
# =========================================================

@app.route("/roadmap")
def roadmap():

    p = profile()

    body = """
    <h1>🗺 Complete 8-Semester Roadmap</h1>

    <p>
    ProjectPilot follows the student from Semester 1
    through Semester 8.
    </p>
    """

    for semester in range(1, 9):

        status = ""

        if p and str(p["semester"]) == str(semester):

            status = """
            <p class="success">
            ⭐ Your current semester
            </p>
            """

        body += f"""

        <div class="card">

            <h2>
                Semester {semester}
            </h2>

            {status}

            <ol>

                <li>
                Read your semester subjects.
                </li>

                <li>
                Study unit-wise notes.
                </li>

                <li>
                Practice important concepts.
                </li>

                <li>
                Take personalized quizzes.
                </li>

                <li>
                Review weak topics.
                </li>

                <li>
                Build a project.
                </li>

                <li>
                Start internship preparation.
                </li>

                <li>
                Participate in relevant hackathons.
                </li>

            </ol>

        </div>
        """

    return page("Roadmap", body)


# =========================================================
# TUTOR
# =========================================================

@app.route("/tutor")
def tutor():
    p = profile()

    department = request.args.get("department", "").strip()
    year = request.args.get("year", "").strip()
    semester = request.args.get("semester", "").strip()

    if not department and p:
        department = p["department"] or ""
    if not year and p:
        year = p["year"] or ""
    if not semester and p:
        semester = p["semester"] or ""

    departments = ["CSE","ISE","AIML","ECE","EEE","ME","CV","AE"]

    conn = get_db()
    subjects = []
    if department and semester:
        subjects = [r["subject"] for r in conn.execute("""
            SELECT DISTINCT subject FROM notes
            WHERE department=? AND semester=?
              AND subject IS NOT NULL AND TRIM(subject)<>''
            ORDER BY subject
        """,(department,semester)).fetchall()]
    conn.close()

    body = """
    <h1>🤖 Personalized Tutor</h1>
    <div class="card form">
        <h2>Select Department, Year and Semester</h2>
        <form method="GET">
            <label>Department</label>
            <select name="department" required onchange="this.form.submit()">
                <option value="">Select Department</option>
    """
    for d in departments:
        body += f'<option value="{escape(d)}" {"selected" if d==department else ""}>{escape(d)}</option>'
    body += """
            </select>
            <label>Year</label>
            <select name="year">
    """
    for y in range(1,5):
        body += f'<option value="{y}" {"selected" if str(y)==str(year) else ""}>Year {y}</option>'
    body += """
            </select>
            <label>Semester</label>
            <select name="semester" required onchange="this.form.submit()">
                <option value="">Select Semester</option>
    """
    for s in range(1,9):
        body += f'<option value="{s}" {"selected" if str(s)==str(semester) else ""}>Semester {s}</option>'
    body += "</select></form></div>"

    if department and semester:
        body += f"<h2>Subjects — {escape(department)}, Semester {escape(semester)}</h2><div class='grid'>"
        for s in subjects:
            body += f"""
            <div class="card">
                <h2>{escape(s)}</h2>
                <p>Learn → Practice → Quiz → Review</p>
                <a class="btn" href="/quiz?subject={quote_plus(s)}&department={quote_plus(department)}&semester={quote_plus(semester)}">
                    Take Quiz
                </a>
            </div>
            """
        body += "</div>"

    return page("Tutor", body)


# =========================================================
# QUIZ
# =========================================================

def make_questions(subject):

    return [

        (
            f"What should you understand first when studying {subject}?",
            [
                "Fundamental concepts",
                "Only advanced topics",
                "Only memorization",
                "Nothing"
            ],
            "Fundamental concepts"
        ),

        (
            f"What is a good way to improve in {subject}?",
            [
                "Practice questions",
                "Never practice",
                "Skip difficult topics",
                "Only read headings"
            ],
            "Practice questions"
        ),

        (
            f"What should you do after getting a quiz answer wrong?",
            [
                "Review the weak topic",
                "Ignore it",
                "Delete the result",
                "Stop learning"
            ],
            "Review the weak topic"
        ),

        (
            f"Which learning cycle is recommended for {subject}?",
            [
                "Learn → Practice → Quiz → Review",
                "Read once",
                "Memorize everything",
                "Skip revision"
            ],
            "Learn → Practice → Quiz → Review"
        )
    ]


@app.route("/quiz", methods=["GET", "POST"])
def quiz():
    subject = (
        request.form.get("subject","").strip()
        if request.method == "POST"
        else request.args.get("subject","").strip()
    )

    if not subject:
        return redirect("/tutor")

    questions = make_questions(subject)

    if request.method == "POST":
        score = sum(
            1 for i,q in enumerate(questions)
            if request.form.get(f"q{i}") == q[2]
        )

        if session.get("user_id"):
            conn=get_db()
            conn.execute("""
                INSERT INTO quiz_results
                (user_id,subject,score,total,created_at)
                VALUES (?,?,?,?,?)
            """,(session["user_id"],subject,score,len(questions),datetime.now().isoformat()))
            conn.commit()
            conn.close()

        return page("Quiz Result", f"""
        <div class="card">
            <h1>Quiz Completed 🎉</h1>
            <h2>{escape(subject)}</h2>
            <div class="score">{score}/{len(questions)}</div>
            <a class="btn" href="/tutor">Back to Tutor</a>
        </div>
        """)

    body=f"""
    <h1>{escape(subject)} Quiz</h1>
    <form method="POST">
        <input type="hidden" name="subject" value="{escape(subject)}">
    """
    for i,q in enumerate(questions):
        body += f'<div class="card"><h3>{i+1}. {escape(q[0])}</h3>'
        for option in q[1]:
            body += f'<label><input type="radio" name="q{i}" value="{escape(option)}" required> {escape(option)}</label><br>'
        body += "</div>"
    body += "<button>Submit Quiz</button></form>"
    return page("Quiz", body)


# =========================================================
# OPPORTUNITIES
# =========================================================

def opportunity_page(kind):

    conn = get_db()

    rows = conn.execute("""
        SELECT *
        FROM opportunities
        WHERE kind=?
        ORDER BY id
    """, (kind,)).fetchall()

    conn.close()

    p = profile()

    title = (
        "Internship Opportunities"
        if kind == "internship"
        else "Hackathons"
    )

    body = f"<h1>{title}</h1>"

    if p:

        body += f"""
        <div class="card">

        <h2>
        Personalized for you
        </h2>

        <p>
        Department:
        <b>{p['department']}</b>
        </p>

        <p>
        Skills:
        <b>{p['skills'] or 'Not specified'}</b>
        </p>

        <p>
        Career Goal:
        <b>{p['career_goal'] or 'Not specified'}</b>
        </p>

        </div>
        """

    body += '<div class="grid">'

    for o in rows:

        score = match_score(o, p)

        body += f"""

        <div class="card">

            <span class="tag">
                {o['organizer']}
            </span>

            <h2>
                {o['title']}
            </h2>

            <p>
            {o['description']}
            </p>

            <p>
            <b>Eligibility:</b>
            {o['eligibility']}
            </p>

            <p>
            <b>Location:</b>
            {o['location']}
            </p>

            <p>
            <b>Mode:</b>
            {o['mode']}
            </p>

            <p>
            <b>Venue:</b>
            {o['venue']}
            </p>

        """

        if kind == "internship":

            body += f"""

            <p>
            <b>Stipend:</b>
            {o['stipend']}
            </p>
            """

        else:

            body += f"""

            <p>
            <b>Prize:</b>
            {o['prize']}
            </p>

            <p>
            <b>Registration Fee:</b>
            {o['fee']}
            </p>

            <p>
            <b>Team Size:</b>
            {o['team_size']}
            </p>

            <p>
            <b>Judging:</b>
            {o['judging']}
            </p>
            """

        body += f"""

            <p>
            <b>Deadline:</b>
            {o['deadline']}
            </p>

            <h2>
            Profile Match: {score}%
            </h2>

            <a class="btn"
               href="/opportunity/{o['id']}">
               View Full Details
            </a>

        </div>
        """

    body += "</div>"

    return page(title, body)


@app.route("/internships")
def internships():

    return opportunity_page("internship")


@app.route("/hackathons")
def hackathons():

    return opportunity_page("hackathon")


# =========================================================
# OPPORTUNITY DETAIL
# =========================================================

@app.route("/opportunity/<int:oid>")
def opportunity_detail(oid):

    conn = get_db()

    o = conn.execute("""
        SELECT *
        FROM opportunities
        WHERE id=?
    """, (oid,)).fetchone()

    conn.close()

    if not o:

        return "Opportunity not found", 404

    score = match_score(o, profile())

    body = f"""

    <div class="card">

        <h1>
        {o['title']}
        </h1>

        <h2>
        {o['organizer']}
        </h2>

        <p>
        {o['description']}
        </p>

        <hr>

        <p>
        <b>Eligibility:</b>
        {o['eligibility']}
        </p>

        <p>
        <b>Departments:</b>
        {o['departments']}
        </p>

        <p>
        <b>Required Skills:</b>
        {o['skills']}
        </p>

        <p>
        <b>Location:</b>
        {o['location']}
        </p>

        <p>
        <b>Mode:</b>
        {o['mode']}
        </p>

        <p>
        <b>Venue:</b>
        {o['venue']}
        </p>

        <p>
        <b>Deadline:</b>
        {o['deadline']}
        </p>

        <p>
        <b>Stipend:</b>
        {o['stipend']}
        </p>

        <p>
        <b>Prize:</b>
        {o['prize']}
        </p>

        <p>
        <b>Registration Fee:</b>
        {o['fee']}
        </p>

        <p>
        <b>Team Size:</b>
        {o['team_size']}
        </p>

        <p>
        <b>Judging:</b>
        {o['judging']}
        </p>

        <hr>

        <h1>
        Profile Match: {score}%
        </h1>

        <p>
        This is ProjectPilot's estimated compatibility score
        based on the student's department, skills, career goal
        and location. It is not an official selection result.
        </p>

        <a class="btn"
           href="{o['source_url']}"
           target="_blank">
           Open Official Source
        </a>

    </div>
    """

    return page(o["title"], body)


# =========================================================
# PROJECTS
# =========================================================



@app.route("/projects", methods=["GET", "POST"])
def projects():
    u = user()
    if not u:
        return redirect("/login")

    conn = get_db()
    message = ""
    message_class = "success"

    if request.method == "POST":
        # Exact fields supported by the existing projects table.
        project_name = request.form.get("project_name", "").strip()
        problem = request.form.get("problem", "").strip()
        description = request.form.get("description", "").strip()
        target_users = request.form.get("target_users", "").strip()
        how_it_works = request.form.get("how_it_works", "").strip()
        features = request.form.get("features", "").strip()
        technologies = request.form.get("technologies", "").strip()
        innovation = request.form.get("innovation", "").strip()
        impact = request.form.get("impact", "").strip()
        results = request.form.get("results", "").strip()
        scalability = request.form.get("scalability", "").strip()
        testing = request.form.get("testing", "").strip()
        deployment = request.form.get("deployment", "").strip()
        github = request.form.get("github", "").strip()
        role = request.form.get("role", "").strip()
        challenges = request.form.get("challenges", "").strip()

        if not project_name:
            message = "Project name is required."
            message_class = "error"
        elif not problem:
            message = "Please describe the problem your project solves."
            message_class = "error"
        elif not description:
            message = "Please provide a project description."
            message_class = "error"
        else:
            try:
                now = datetime.now().isoformat()

                cur = conn.execute("""
                    INSERT INTO projects
                    (
                        user_id, project_name, problem, description,
                        target_users, how_it_works, features, technologies,
                        innovation, impact, results, scalability, testing,
                        deployment, github, role, challenges,
                        score, industry_level,
                        problem_score, technical_score, branch_relevance,
                        student_level_score, career_alignment_score,
                        innovation_score, impact_score, functionality_score,
                        testing_score, deployment_score, skill_alignment_score,
                        expected_description, industry_comparison,
                        missing_items, interview_questions,
                        created_at, updated_at, title, deployed
                    )
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    u["id"],
                    project_name,
                    problem,
                    description,
                    target_users,
                    how_it_works,
                    features,
                    technologies,
                    innovation,
                    impact,
                    results,
                    scalability,
                    testing,
                    deployment,
                    github,
                    role,
                    challenges,
                    0,
                    "",
                    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                    "",
                    "[]",
                    "[]",
                    "[]",
                    now,
                    now,
                    project_name,
                    deployment
                ))

                conn.commit()
                project_id = cur.lastrowid

                # Verify the insert.
                check = conn.execute(
                    "SELECT id FROM projects WHERE id=? AND user_id=?",
                    (project_id, u["id"])
                ).fetchone()

                if check:
                    message = "Project added successfully. Click Analyze Project for the full score breakdown."
                else:
                    message = "The project could not be verified after saving."
                    message_class = "error"

            except sqlite3.Error as e:
                conn.rollback()
                message = f"Could not add project: {e}"
                message_class = "error"

    rows = conn.execute("""
        SELECT *
        FROM projects
        WHERE user_id=?
        ORDER BY id DESC
    """, (u["id"],)).fetchall()

    conn.close()

    body = f"""
    <h1>🚀 ProjectPilot — Projects</h1>
    <p class="{message_class}">{escape(message)}</p>

    <div class="card form">
        <h2>Add Your Project</h2>

        <form method="POST">

            <label>Project Name</label>
            <input name="project_name" required>

            <label>Problem Your Project Solves</label>
            <textarea name="problem" required></textarea>

            <label>Project Description</label>
            <textarea name="description" required></textarea>

            <label>Target Users</label>
            <textarea name="target_users"></textarea>

            <label>How It Works</label>
            <textarea name="how_it_works"></textarea>

            <label>Main Features</label>
            <textarea name="features"></textarea>

            <label>Technologies Used</label>
            <textarea name="technologies"
                      placeholder="Python, Flask, SQLite, HTML, CSS"></textarea>

            <label>What Is Innovative About It?</label>
            <textarea name="innovation"></textarea>

            <label>Impact / Benefit</label>
            <textarea name="impact"></textarea>

            <label>Results</label>
            <textarea name="results"></textarea>

            <label>Scalability</label>
            <textarea name="scalability"></textarea>

            <label>Testing</label>
            <textarea name="testing"></textarea>

            <label>Deployment</label>
            <textarea name="deployment"></textarea>

            <label>GitHub URL</label>
            <input name="github">

            <label>Your Role</label>
            <textarea name="role"></textarea>

            <label>Challenges Faced</label>
            <textarea name="challenges"></textarea>

            <button type="submit">Add Project</button>
        </form>
    </div>

    <h2>My Projects</h2>
    <div class="grid">
    """

    if not rows:
        body += """
        <div class="card">
            <h2>No projects added yet.</h2>
            <p>Add your first project above.</p>
        </div>
        """

    for project in rows:
        body += f"""
        <div class="card">
            <h2>{escape(project["project_name"] or project["title"] or "Untitled Project")}</h2>

            <p>
                <b>Problem:</b>
                {escape(project["problem"] or "")}
            </p>

            <p>
                <b>Technologies:</b>
                {escape(project["technologies"] or "Not provided")}
            </p>

            <p>
                <b>Current Score:</b>
                {project["score"] or 0}/100
            </p>

            <a class="btn" href="/project/{project["id"]}">
                Analyze Project
            </a>
        </div>
        """

    body += "</div>"
    return page("Projects", body)


# =========================================================
# PROJECT ANALYSIS
# =========================================================

@app.route("/project/<int:pid>")
def project_analysis(pid):
    u = user()
    if not u:
        return redirect("/login")

    conn = get_db()
    p = conn.execute("""
        SELECT *
        FROM projects
        WHERE id=? AND user_id=?
    """, (pid, u["id"])).fetchone()
    conn.close()

    if not p:
        return page(
            "Project Not Found",
            """
            <div class="card">
                <h2>Project not found.</h2>
                <a class="btn" href="/projects">Back to Projects</a>
            </div>
            """
        )

    def val(name):
        try:
            return (p[name] or "").strip()
        except (KeyError, IndexError):
            return ""

    project_name = val("project_name") or val("title") or "Untitled Project"
    problem = val("problem")
    description = val("description")
    target_users = val("target_users")
    how_it_works = val("how_it_works")
    features = val("features")
    technologies = val("technologies")
    innovation = val("innovation")
    impact = val("impact")
    results = val("results")
    scalability = val("scalability")
    testing = val("testing")
    deployment = val("deployment") or val("deployed")
    github = val("github")
    role = val("role")
    challenges = val("challenges")

    # Exact 100-point breakdown aligned with the database's score columns.
    problem_score = 15 if len(problem) >= 120 else 10 if len(problem) >= 50 else 5
    technical_score = 20 if technologies and (features or how_it_works) else 12 if technologies else 5
    project_description_score = 20 if len(description) >= 180 else 15 if len(description) >= 80 else 8
    github_score = 15 if github else 0
    developer_role_score = 10 if role else 5
    innovation_score = 5 if innovation else 2
    impact_score = 5 if impact else 2
    functionality_score = 5 if features and how_it_works else 2
    testing_score = 3 if testing else 0
    deployment_score = 2 if deployment else 0

    total = min(
        problem_score +
        technical_score +
        project_description_score +
        github_score +
        developer_role_score +
        innovation_score +
        impact_score +
        functionality_score +
        testing_score +
        deployment_score,
        100
    )

    industry_level = (
        "Strong Portfolio Project"
        if total >= 85
        else "Very Good Student Project"
        if total >= 70
        else "Good Student Project"
        if total >= 55
        else "Needs Improvement"
    )

    missing = []
    if not problem: missing.append("Add a clear problem statement.")
    if not technologies: missing.append("Add the technologies used.")
    if len(description) < 180: missing.append("Expand the project description.")
    if not github: missing.append("Add a GitHub repository.")
    if not deployment: missing.append("Add a deployment/live link.")
    if not role: missing.append("Explain your personal/developer role.")
    if not testing: missing.append("Describe testing performed.")
    if not innovation: missing.append("Explain what is innovative.")
    if not impact: missing.append("Explain project impact.")
    if not scalability: missing.append("Explain how the project can scale.")

    interview_questions = [
        f"What problem does {project_name} solve?",
        "Why did you choose the technologies used?",
        "Explain how your project works from input to output.",
        "What was your personal contribution?",
        "What was the biggest challenge you faced?",
        "How did you test the project?",
        "How would you scale it for more users?",
        "What would you improve in the next version?"
    ]

    # Save the analysis back into the existing database columns.
    conn = get_db()
    conn.execute("""
        UPDATE projects
        SET score=?,
            industry_level=?,
            problem_score=?,
            technical_score=?,
            branch_relevance=?,
            student_level_score=?,
            career_alignment_score=?,
            innovation_score=?,
            impact_score=?,
            functionality_score=?,
            testing_score=?,
            deployment_score=?,
            skill_alignment_score=?,
            expected_description=?,
            industry_comparison=?,
            missing_items=?,
            interview_questions=?,
            updated_at=?
        WHERE id=? AND user_id=?
    """, (
        total,
        industry_level,
        problem_score,
        technical_score,
        0,
        0,
        0,
        innovation_score,
        impact_score,
        functionality_score,
        testing_score,
        deployment_score,
        0,
        description,
        "Project evaluated across problem clarity, technical quality, evidence, impact and portfolio readiness.",
        str(missing),
        str(interview_questions),
        datetime.now().isoformat(),
        pid,
        u["id"]
    ))
    conn.commit()
    conn.close()

    body = f"""
    <h1>📊 Project Analysis</h1>

    <div class="card">
        <h2>{escape(project_name)}</h2>
        <div class="score">{total}/100</div>
        <h3>{industry_level}</h3>
        <p>This is the ProjectPilot project-strength score.</p>
    </div>

    <div class="card">
        <h2>📈 Score Breakdown</h2>
        <p><b>Problem Clarity:</b> {problem_score}/15</p>
        <p><b>Technology Stack:</b> {technical_score}/20</p>
        <p><b>Project Description:</b> {project_description_score}/20</p>
        <p><b>GitHub:</b> {github_score}/15</p>
        <p><b>Developer Role:</b> {developer_role_score}/10</p>
        <p><b>Innovation:</b> {innovation_score}/5</p>
        <p><b>Impact:</b> {impact_score}/5</p>
        <p><b>Functionality:</b> {functionality_score}/5</p>
        <p><b>Testing:</b> {testing_score}/3</p>
        <p><b>Deployment:</b> {deployment_score}/2</p>
    </div>

    <div class="card">
        <h2>💪 Strengths</h2>
        <ul>
            <li>Project strength score: {total}/100</li>
            <li>Technology stack: {escape(technologies or "Not provided")}</li>
            <li>GitHub evidence: {"Provided" if github else "Not provided"}</li>
            <li>Deployment evidence: {"Provided" if deployment else "Not provided"}</li>
        </ul>
    </div>

    <div class="card">
        <h2>🛠 Suggested Improvements</h2>
        <ul>
    """

    if missing:
        body += "".join(f"<li>{escape(item)}</li>" for item in missing)
    else:
        body += "<li>No major missing items detected.</li>"

    body += """
        </ul>
    </div>

    <div class="card">
        <h2>🎤 Interview Questions</h2>
        <ol>
    """

    for q in interview_questions:
        body += f"<li>{escape(q)}</li>"

    body += """
        </ol>
    </div>

    <div class="card">
        <h2>Project Details</h2>
        <p><b>Problem:</b> """ + escape(problem or "Not provided") + """</p>
        <p><b>Target Users:</b> """ + escape(target_users or "Not provided") + """</p>
        <p><b>How It Works:</b> """ + escape(how_it_works or "Not provided") + """</p>
        <p><b>Features:</b> """ + escape(features or "Not provided") + """</p>
        <p><b>Innovation:</b> """ + escape(innovation or "Not provided") + """</p>
        <p><b>Impact:</b> """ + escape(impact or "Not provided") + """</p>
        <p><b>Results:</b> """ + escape(results or "Not provided") + """</p>
        <p><b>Scalability:</b> """ + escape(scalability or "Not provided") + """</p>
        <p><b>Testing:</b> """ + escape(testing or "Not provided") + """</p>
        <p><b>Deployment:</b> """ + escape(deployment or "Not provided") + """</p>
        <p><b>GitHub:</b> """ + escape(github or "Not provided") + """</p>
        <p><b>Role:</b> """ + escape(role or "Not provided") + """</p>
        <p><b>Challenges:</b> """ + escape(challenges or "Not provided") + """</p>
    </div>

    <a class="btn" href="/projects">← Back to Projects</a>
    """

    return page("Project Analysis", body)


# =========================================================
# PROJECT IDEAS + PROJECT MATCH
# =========================================================

PROJECT_IDEAS = [
    {
        "title": "Student Expense Tracker",
        "category": "Web Development",
        "description": "Help students record expenses, set monthly budgets and understand spending patterns.",
        "technologies": "Python, Flask, SQLite, HTML, CSS, JavaScript",
        "skills": "python flask sqlite web development database",
        "level": "Beginner to Intermediate"
    },
    {
        "title": "Campus Lost-and-Found Portal",
        "category": "Web Development",
        "description": "Let students report lost items, add found-item posts and search by category or campus location.",
        "technologies": "Python, Flask, SQLite, HTML, CSS, JavaScript",
        "skills": "python flask sqlite web development database",
        "level": "Beginner to Intermediate"
    },
    {
        "title": "Student Skill Roadmap",
        "category": "Education Technology",
        "description": "Create semester-wise learning plans with milestones, progress tracking and recommended practice tasks.",
        "technologies": "Python, Flask, SQLite, JavaScript, Chart.js",
        "skills": "python flask sqlite javascript data visualization",
        "level": "Intermediate"
    },
    {
        "title": "Campus Event Manager",
        "category": "Web Development",
        "description": "Organise college events, registrations, schedules, attendance and participation certificates.",
        "technologies": "Python, Flask, SQLite, HTML, CSS, JavaScript",
        "skills": "python flask sqlite javascript database",
        "level": "Intermediate"
    },
    {
        "title": "Library Seat and Book Availability",
        "category": "Database Applications",
        "description": "Show book availability and let students check library seat or study-room availability.",
        "technologies": "Python, Flask, SQLite, HTML, CSS",
        "skills": "python flask sqlite database web development",
        "level": "Beginner to Intermediate"
    },
    {
        "title": "Placement Preparation Tracker",
        "category": "Career Development",
        "description": "Track coding practice, aptitude preparation, mock interviews and skill goals in one dashboard.",
        "technologies": "Python, Flask, SQLite, JavaScript",
        "skills": "python flask sqlite algorithms problem solving",
        "level": "Intermediate"
    },
    {
        "title": "Smart Canteen Pre-order System",
        "category": "Web Development",
        "description": "Allow students to view a menu, place a pre-order and check order status to reduce waiting time.",
        "technologies": "Python, Flask, SQLite, HTML, CSS, JavaScript",
        "skills": "python flask sqlite web development database",
        "level": "Intermediate"
    },
    {
        "title": "Accessible Learning Resource Hub",
        "category": "Education Technology",
        "description": "Organise learning resources by department, semester, subject and topic with clear accessibility options.",
        "technologies": "Python, Flask, SQLite, HTML, CSS, JavaScript",
        "skills": "python flask sqlite web development accessibility",
        "level": "Intermediate"
    }
]


def idea_match_score(idea, student_profile):
    if not student_profile:
        return 0

    profile_terms = set()
    for field in ("skills", "career_goal", "subjects", "department"):
        value = str(student_profile[field] or "").lower()
        profile_terms.update(
            word.strip(" ,.;:/|-") for word in value.replace("/", " ").split()
            if len(word.strip(" ,.;:/|-")) > 2
        )

    idea_text = " ".join((idea["skills"], idea["technologies"], idea["description"])).lower()
    matched = sum(1 for term in profile_terms if term in idea_text)
    department_bonus = 10 if str(student_profile["department"] or "").upper() in ("CSE", "ISE", "AIML") else 0
    return min(100, matched * 12 + department_bonus)


@app.route("/project-ideas")
def project_ideas():
    body = """
    <h1>💡 Project Ideas</h1>
    <p>Explore student-sized project ideas. Choose one, adapt the scope and build a working prototype.</p>
    <div class="grid">
    """
    for idea in PROJECT_IDEAS:
        body += f"""
        <div class="card">
            <span class="tag">{escape(idea['category'])}</span>
            <h2>{escape(idea['title'])}</h2>
            <p>{escape(idea['description'])}</p>
            <p><b>Suggested level:</b> {escape(idea['level'])}</p>
            <p><b>Suggested technologies:</b> {escape(idea['technologies'])}</p>
            <a class="btn" href="/project-match">Check Profile Match</a>
        </div>
        """
    body += "</div>"
    return page("Project Ideas", body)


@app.route("/project-match")
def project_match():
    u = user()
    if not u:
        return redirect("/login")

    student_profile = profile()
    ranked_ideas = sorted(
        ((idea_match_score(idea, student_profile), idea) for idea in PROJECT_IDEAS),
        key=lambda item: item[0],
        reverse=True
    )

    body = f"""
    <h1>🎯 Project Match</h1>
    <div class="card">
        <h2>Your matching profile</h2>
        <p><b>Department:</b> {escape(student_profile['department'] or 'Not set')}</p>
        <p><b>Skills:</b> {escape(student_profile['skills'] or 'Not set')}</p>
        <p><b>Career goal:</b> {escape(student_profile['career_goal'] or 'Not set')}</p>
        <p>Update your <a href="/profile">profile</a> to improve the keyword-based matching suggestions.</p>
    </div>
    <div class="grid">
    """
    for score, idea in ranked_ideas:
        body += f"""
        <div class="card">
            <span class="tag">{escape(idea['category'])}</span>
            <h2>{escape(idea['title'])}</h2>
            <div class="score">{score}%</div>
            <p><b>Match estimate</b> — based on words in your profile and the idea description. This is a guide, not an assessment.</p>
            <p>{escape(idea['description'])}</p>
            <p><b>Technologies:</b> {escape(idea['technologies'])}</p>
            <a class="btn" href="/projects">Add a Project</a>
        </div>
        """
    body += "</div>"
    return page("Project Match", body)


# =========================================================
# INDUSTRY / CURRENT AFFAIRS
# =========================================================

@app.route("/industry")
def industry():

    body = """

    <h1>🌐 IT Industry & Current Affairs</h1>

    <div class="card">

        <h2>Artificial Intelligence</h2>

        <p>
        AI, machine learning, AI agents and data-driven
        software are important areas for technology students.
        </p>

    </div>

    <div class="card">

        <h2>Cybersecurity</h2>

        <p>
        Secure coding, networking, privacy and cyber resilience
        are important skills for software careers.
        </p>

    </div>

    <div class="card">

        <h2>Cloud Computing</h2>

        <p>
        Cloud platforms, deployment and distributed systems
        are useful skills for modern software projects.
        </p>

    </div>

    <div class="card">

        <h2>Open Source</h2>

        <p>
        Open-source contributions provide students with
        practical engineering experience.
        </p>

    </div>

    """

    return page("Industry", body)


# =========================================================
# START
# =========================================================

init_db()


if __name__ == "__main__":

    print("=" * 60)
    print("PROJECTPILOT")
    print("Database:", DB)
    print("Open: http://127.0.0.1:5000")
    print("=" * 60)

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
