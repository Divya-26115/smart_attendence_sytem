# ============================================
# config.py - Database & System Configuration
# ============================================

# PostgreSQL Connection Settings
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "attendance_db",
    "user": "postgres",
    "password": "dd@2004"   
}

# Face Recognition Settings
EMBEDDINGS_FILE = r"C:\Users\Divya\embeddings.pt"
KNOWN_FACES_DIR = "known_faces"
RECOGNITION_THRESHOLD = 0.9       # Lower = stricter match
FACE_IMAGE_SIZE = 160

# Attendance Settings
MIN_ATTENDANCE_PERCENT = 75       # Alert below this %
ALERT_CHECK_DAYS = 30             # Check last N days

# Twilio SMS Alert Settings (optional)
TWILIO_ENABLED = True            # Set True to enable SMS
TWILIO_ACCOUNT_SID = ""
TWILIO_AUTH_TOKEN = ""
TWILIO_FROM_NUMBER = "+15076074993"
TWILIO_TO_NUMBER = "+91XXXXXXXXXX"

# Camera Settings
CAMERA_INDEX = 0                  # 0 = default webcam
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
