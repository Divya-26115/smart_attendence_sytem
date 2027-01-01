# ============================================
# db.py - PostgreSQL Database Helper
# ============================================

import psycopg2
import psycopg2.extras
from config import DB_CONFIG

def get_connection():
    """Get a fresh PostgreSQL connection."""
    return psycopg2.connect(**DB_CONFIG)


def mark_attendance(name: str, status: str = "Present") -> bool:
    """
    Mark attendance for a student. Returns True if newly marked,
    False if already marked today.
    """
    from datetime import date, datetime
    today = date.today()
    now = datetime.now().strftime("%H:%M:%S")

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT id FROM attendance WHERE student_name = %s AND date = %s",
            (name, today)
        )
        if cursor.fetchone():
            return False  # Already marked

        cursor.execute(
            "INSERT INTO attendance (student_name, date, time, status) VALUES (%s, %s, %s, %s)",
            (name, today, now, status)
        )
        conn.commit()
        return True
    except Exception as e:
        conn.rollback()
        print(f"[DB ERROR] mark_attendance: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


def get_all_attendance():
    """Return all attendance records as list of dicts."""
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        cursor.execute(
            "SELECT * FROM attendance ORDER BY date DESC, time DESC"
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_attendance_by_name(name: str):
    """Return attendance records for a specific student."""
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        cursor.execute(
            "SELECT * FROM attendance WHERE student_name = %s ORDER BY date DESC",
            (name,)
        )
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_attendance_summary():
    """Return per-student attendance count summary."""
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        cursor.execute("""
            SELECT
                student_name,
                COUNT(*) AS total_days,
                MIN(date) AS first_date,
                MAX(date) AS last_date
            FROM attendance
            GROUP BY student_name
            ORDER BY total_days DESC
        """)
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_daily_count(days: int = 7):
    """Return daily attendance count for the last N days."""
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        cursor.execute("""
            SELECT date, COUNT(*) AS count
            FROM attendance
            WHERE date >= CURRENT_DATE - INTERVAL '%s days'
            GROUP BY date
            ORDER BY date ASC
        """, (days,))
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_students():
    """Return all registered students."""
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        cursor.execute("SELECT * FROM students ORDER BY name")
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def register_student(name: str, roll_number: str = "", email: str = "", phone: str = "") -> bool:
    """Register a new student in the database."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO students (name, roll_number, email, phone) VALUES (%s, %s, %s, %s)",
            (name, roll_number, email, phone)
        )
        conn.commit()
        return True
    except psycopg2.errors.UniqueViolation:
        return False
    except Exception as e:
        conn.rollback()
        print(f"[DB ERROR] register_student: {e}")
        return False
    finally:
        cursor.close()
        conn.close()


def log_alert(name: str, message: str):
    """Log an alert sent to a student."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO alerts (student_name, message) VALUES (%s, %s)",
            (name, message)
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def get_low_attendance_students(min_percent: float = 75.0, days: int = 30):
    """Return students with attendance below threshold."""
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        cursor.execute("""
            SELECT
                s.name,
                s.phone,
                COUNT(a.id) AS attended,
                %s AS total_days,
                ROUND(COUNT(a.id) * 100.0 / %s, 2) AS percentage
            FROM students s
            LEFT JOIN attendance a
                ON a.student_name = s.name
                AND a.date >= CURRENT_DATE - INTERVAL '%s days'
            GROUP BY s.name, s.phone
            HAVING ROUND(COUNT(a.id) * 100.0 / %s, 2) < %s
        """, (days, days, days, days, min_percent))
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()
