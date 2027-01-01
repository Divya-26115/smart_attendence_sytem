# ============================================
# alerts.py - SMS & Low Attendance Alerts
# ============================================
# Usage:
#   python alerts.py
# ============================================

from config import (
    TWILIO_ENABLED, TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN,
    TWILIO_FROM_NUMBER, TWILIO_TO_NUMBER,
    MIN_ATTENDANCE_PERCENT, ALERT_CHECK_DAYS
)
from db import get_low_attendance_students, log_alert


def send_sms(to_number: str, message: str) -> bool:
    """Send an SMS via Twilio. Returns True on success."""
    if not TWILIO_ENABLED:
        print(f"  [SMS DISABLED] Would send to {to_number}: {message}")
        return False
    try:
        from twilio.rest import Client
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        msg = client.messages.create(
            body=message,
            from_=TWILIO_FROM_NUMBER,
            to=to_number
        )
        print(f"  [SMS SENT] SID: {msg.sid}")
        return True
    except Exception as e:
        print(f"  [SMS ERROR] {e}")
        return False


def check_and_send_alerts():
    """
    Check all students with low attendance and send alerts.
    """
    print("=" * 50)
    print("  Smart Attendance — Alert Checker")
    print("=" * 50)
    print(f"\n[INFO] Checking last {ALERT_CHECK_DAYS} days...")
    print(f"[INFO] Threshold: {MIN_ATTENDANCE_PERCENT}%\n")

    low_students = get_low_attendance_students(
        min_percent=MIN_ATTENDANCE_PERCENT,
        days=ALERT_CHECK_DAYS
    )

    if not low_students:
        print("[OK] All students have attendance above threshold.")
        return

    print(f"[WARN] {len(low_students)} student(s) below threshold:\n")

    for student in low_students:
        name = student['name']
        attended = student['attended']
        total = student['total_days']
        pct = student['percentage']

        message = (
            f"Dear {name}, your attendance is {pct}% "
            f"({attended}/{total} days). "
            f"Please maintain at least {MIN_ATTENDANCE_PERCENT}% attendance."
        )

        print(f"  Student : {name}")
        print(f"  Attended: {attended}/{total} days ({pct}%)")

        # Send SMS if phone available
        if student.get('phone'):
            send_sms(student['phone'], message)
        else:
            print(f"  [SMS SKIP] No phone number on record")

        # Log the alert
        log_alert(name, message)
        print(f"  [LOGGED] Alert recorded in database\n")

    print("=" * 50)
    print(f"  Done. {len(low_students)} alert(s) processed.")
    print("=" * 50)


if __name__ == "__main__":
    check_and_send_alerts()
