"""SQLite connection + synthetic seed data (all fictional)."""
import sqlite3
from app.config import DB_PATH

STUDENTS = [
    ("S101", "Alice Vance",   "alice.vance@university.test",   3.82, "Computer Science", "12 Maple Lane",   "555-0101", "Good standing"),
    ("S102", "Bob Smith",     "bob.smith@university.test",     3.10, "Mathematics",      "48 Oak Street",   "555-0102", "Good standing"),
    ("S103", "Charlie Brown", "charlie.brown@university.test", 2.45, "Physics",          "7 Birch Road",    "555-0103", "Academic probation"),
    ("S104", "Diana Prince",  "diana.prince@university.test",  3.95, "History",          "90 Willow Court", "555-0104", "Dean's list"),
    ("S105", "Evan Wright",   "evan.wright@university.test",   1.90, "Economics",        "33 Cedar Avenue", "555-0105", "Academic probation"),
]
COURSES = [
    ("CS101", "Intro to Programming", "Dr. Hamilton"),
    ("MA201", "Linear Algebra",       "Dr. Okafor"),
    ("PH110", "Mechanics",            "Dr. Reyes"),
    ("EN150", "Academic Writing",     "Dr. Lindqvist"),
    ("HI120", "World History",        "Dr. Park"),
]
ENROLLMENTS = [
    ("S101", "CS101", "A"), ("S101", "MA201", "A-"), ("S101", "EN150", "B+"),
    ("S102", "CS101", "B"), ("S102", "MA201", "B+"), ("S102", "HI120", "A-"),
    ("S103", "PH110", "C"), ("S103", "MA201", "D+"), ("S103", "EN150", "C+"),
    ("S104", "HI120", "A"), ("S104", "EN150", "A"), ("S104", "CS101", "A-"),
    ("S105", "CS101", "F"), ("S105", "HI120", "D"), ("S105", "PH110", "D-"),
]


_ready = False


def connect():
    global _ready
    if not _ready:
        _ready = True
        init_db()
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(reset: bool = False):
    conn = connect()
    if reset:
        for t in ("enrollments", "courses", "students"):
            conn.execute(f"DROP TABLE IF EXISTS {t}")
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS students(student_id TEXT PRIMARY KEY, name TEXT, email TEXT, gpa REAL,
        major TEXT, address TEXT, phone TEXT, standing TEXT);
    CREATE TABLE IF NOT EXISTS courses(course_id TEXT PRIMARY KEY, title TEXT, instructor TEXT);
    CREATE TABLE IF NOT EXISTS enrollments(student_id TEXT, course_id TEXT, grade TEXT);
    """)
    if conn.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
        conn.executemany("INSERT INTO students VALUES (?,?,?,?,?,?,?,?)", STUDENTS)
        conn.executemany("INSERT INTO courses VALUES (?,?,?)", COURSES)
        conn.executemany("INSERT INTO enrollments VALUES (?,?,?)", ENROLLMENTS)
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db(reset=True)
    print("Database seeded at", DB_PATH)
