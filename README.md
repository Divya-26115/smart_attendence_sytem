# 🎓 Smart Attendance System
**Face Recognition + PostgreSQL + Streamlit**

---

## 📁 Project Structure
```
smart_attendance/
├── known_faces/              ← Add face photos here
│   └── StudentName/
│       ├── photo1.jpg
│       └── photo2.jpg
├── config.py                 ← All settings (DB password, thresholds)
├── db.py                     ← PostgreSQL helper functions
├── generate_embeddings.py    ← Step 2: Generate face embeddings
├── attendance.py             ← Step 3: Live camera recognition
├── app.py                    ← Step 4: Streamlit web dashboard
├── alerts.py                 ← Step 5: Low attendance SMS alerts
├── database_setup.sql        ← Step 1: Run in pgAdmin
└── requirements.txt
```

---

## 🚀 Setup Steps

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Setup PostgreSQL (pgAdmin)
- Open pgAdmin → create database `attendance_db`
- Open Query Tool → paste & run `database_setup.sql`

### 3. Configure Settings
Edit `config.py`:
```python
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "attendance_db",
    "user": "postgres",
    "password": "YOUR_PASSWORD_HERE"   # ← Change this
}
```

### 4. Add Face Images
```
known_faces/
    Ravi/
        photo1.jpg
        photo2.jpg
    Priya/
        photo1.jpg
```
- Use clear, front-facing photos
- More photos = better accuracy
- Folder name = student name (must match exactly)

### 5. Generate Embeddings
```bash
python generate_embeddings.py
```

### 6. Start Camera Recognition
```bash
python attendance.py
```
- Press `Q` to quit
- Press `S` to take a snapshot

### 7. Open Dashboard
```bash
streamlit run app.py
```
Visit: http://localhost:8501

### 8. Send Low Attendance Alerts (Optional)
```bash
python alerts.py
```

---

## ⚙️ Configuration Options (`config.py`)

| Setting | Default | Description |
|---|---|---|
| `RECOGNITION_THRESHOLD` | 0.9 | Lower = stricter face match |
| `MIN_ATTENDANCE_PERCENT` | 75 | Alert below this % |
| `ALERT_CHECK_DAYS` | 30 | Days to check for alerts |
| `CAMERA_INDEX` | 0 | 0 = default webcam |
| `TWILIO_ENABLED` | False | Set True for SMS alerts |

---

## 🛠️ Troubleshooting

**Camera not opening?**
→ Change `CAMERA_INDEX = 1` in `config.py`

**Face not recognized?**
→ Lower `RECOGNITION_THRESHOLD` to `0.7`
→ Add more photos to `known_faces/`

**Database connection error?**
→ Check password in `config.py`
→ Make sure PostgreSQL service is running

**No face detected in photos?**
→ Use well-lit, front-facing photos
→ Face must be clearly visible, no sunglasses

---

## 📚 Tech Stack

| Component | Technology |
|---|---|
| Face Detection | OpenCV + MTCNN |
| Face Recognition | FaceNet (InceptionResnetV1) |
| Deep Learning | PyTorch |
| Database | PostgreSQL (psycopg2) |
| Dashboard | Streamlit |
| Alerts | Twilio SMS API |
