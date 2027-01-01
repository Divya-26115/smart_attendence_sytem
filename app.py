# ============================================
# app.py - Streamlit Dashboard
# ============================================
# Usage:
#   streamlit run app.py
# ============================================

import streamlit as st
import pandas as pd
import psycopg2
import os
from datetime import date, timedelta
import subprocess
import sys

from config import DB_CONFIG, MIN_ATTENDANCE_PERCENT, KNOWN_FACES_DIR
from db import (
    get_connection, get_all_attendance, get_attendance_summary,
    get_daily_count, get_students, register_student,
    get_low_attendance_students
)

# ── Page Config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Smart Attendance System",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Space Grotesk', sans-serif; }
    .metric-card {
        background: linear-gradient(135deg, #1e3a5f, #0f2040);
        border: 1px solid #2a4a7f;
        border-radius: 12px;
        padding: 20px;
        text-align: center;
    }
    .metric-num { font-size: 2.5rem; font-weight: 700; color: #4fc3f7; }
    .metric-label { font-size: 0.85rem; color: #90caf9; letter-spacing: 1px; text-transform: uppercase; }
    .status-present {
        background: #1b5e20; color: #a5d6a7;
        padding: 2px 10px; border-radius: 20px; font-size: 0.8rem;
    }
    .status-absent {
        background: #b71c1c; color: #ef9a9a;
        padding: 2px 10px; border-radius: 20px; font-size: 0.8rem;
    }
    .section-header {
        font-size: 1.3rem; font-weight: 700;
        border-left: 4px solid #4fc3f7;
        padding-left: 12px; margin: 20px 0 10px 0;
        color: #e3f2fd;
    }
    [data-testid="stSidebar"] { background: #0d1b2e; }
    .stButton>button {
        background: linear-gradient(135deg, #1565c0, #0d47a1);
        color: white; border: none; border-radius: 8px;
        padding: 8px 20px; font-weight: 600;
        transition: all 0.2s;
    }
    .stButton>button:hover { transform: translateY(-1px); box-shadow: 0 4px 15px rgba(21,101,192,0.4); }
</style>
""", unsafe_allow_html=True)


# ── Sidebar Navigation ───────────────────────────────────────────────────────
st.sidebar.markdown("## 🎓 Smart Attendance")
st.sidebar.markdown("---")
page = st.sidebar.radio("Navigation", [
    "📊 Dashboard",
    "📋 Attendance Records",
    "👤 Students",
    "⚠️ Low Attendance",
    "🔧 Settings & Tools"
])
st.sidebar.markdown("---")
st.sidebar.caption("Powered by FaceNet + PostgreSQL")


# ── Helper ───────────────────────────────────────────────────────────────────
def safe_df(records):
    if not records:
        return pd.DataFrame()
    return pd.DataFrame([dict(r) for r in records])


# ════════════════════════════════════════════════════════════════════════════
# PAGE 1 — DASHBOARD
# ════════════════════════════════════════════════════════════════════════════
if page == "📊 Dashboard":
    st.markdown("# 📊 Attendance Dashboard")
    st.markdown(f"**Today:** {date.today().strftime('%A, %d %B %Y')}")

    # ── Top Metrics ─────────────────────────────────────────────────────────
    try:
        conn = get_connection()
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) FROM attendance WHERE date = CURRENT_DATE")
        today_count = cur.fetchone()[0]

        cur.execute("SELECT COUNT(DISTINCT student_name) FROM attendance")
        total_students = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM attendance")
        total_records = cur.fetchone()[0]

        cur.execute("""
            SELECT COUNT(*) FROM students s
            WHERE NOT EXISTS (
                SELECT 1 FROM attendance a
                WHERE a.student_name = s.name AND a.date = CURRENT_DATE
            )
        """)
        absent_today = cur.fetchone()[0]

        cur.close()
        conn.close()
    except Exception as e:
        st.error(f"Database error: {e}")
        st.stop()

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("✅ Present Today", today_count)
    with c2:
        st.metric("❌ Absent Today", absent_today)
    with c3:
        st.metric("👥 Total Students", total_students)
    with c4:
        st.metric("📝 Total Records", total_records)

    st.markdown("---")

    # ── Charts ──────────────────────────────────────────────────────────────
    col1, col2 = st.columns(2)

    with col1:
        st.markdown('<div class="section-header">📈 Last 14 Days Attendance</div>', unsafe_allow_html=True)
        daily = get_daily_count(14)
        if daily:
            df_daily = safe_df(daily)
            df_daily['date'] = pd.to_datetime(df_daily['date'])
            df_daily = df_daily.set_index('date')
            st.bar_chart(df_daily['count'])
        else:
            st.info("No data yet.")

    with col2:
        st.markdown('<div class="section-header">🏆 Top Attendees (All Time)</div>', unsafe_allow_html=True)
        summary = get_attendance_summary()
        if summary:
            df_sum = safe_df(summary)
            df_sum = df_sum[['student_name', 'total_days']].head(10)
            df_sum.columns = ['Student', 'Days Present']
            st.dataframe(df_sum, use_container_width=True, hide_index=True)
        else:
            st.info("No attendance data yet.")

    # ── Today's Attendance ───────────────────────────────────────────────────
    st.markdown('<div class="section-header">📅 Today\'s Attendance</div>', unsafe_allow_html=True)
    try:
        conn = get_connection()
        df_today = pd.read_sql(
            "SELECT student_name AS Student, time AS Time, status AS Status "
            "FROM attendance WHERE date = CURRENT_DATE ORDER BY time",
            conn
        )
        conn.close()
        if df_today.empty:
            st.info("No attendance recorded today yet.")
        else:
            st.dataframe(df_today, use_container_width=True, hide_index=True)
    except Exception as e:
        st.error(f"Error: {e}")


# ════════════════════════════════════════════════════════════════════════════
# PAGE 2 — ATTENDANCE RECORDS
# ════════════════════════════════════════════════════════════════════════════
elif page == "📋 Attendance Records":
    st.markdown("# 📋 Attendance Records")

    col1, col2, col3 = st.columns(3)
    with col1:
        filter_name = st.text_input("🔍 Filter by student name", "")
    with col2:
        start_date = st.date_input("From date", date.today() - timedelta(days=30))
    with col3:
        end_date = st.date_input("To date", date.today())

    try:
        conn = get_connection()
        query = """
            SELECT student_name AS "Student", date AS "Date",
                   time AS "Time", status AS "Status"
            FROM attendance
            WHERE date BETWEEN %s AND %s
        """
        params = [start_date, end_date]
        if filter_name:
            query += " AND LOWER(student_name) LIKE %s"
            params.append(f"%{filter_name.lower()}%")
        query += " ORDER BY date DESC, time DESC"

        df = pd.read_sql(query, conn, params=params)
        conn.close()
    except Exception as e:
        st.error(f"Error: {e}")
        df = pd.DataFrame()

    if df.empty:
        st.info("No records found for the selected filters.")
    else:
        st.success(f"Found **{len(df)}** record(s)")
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Download button
        csv = df.to_csv(index=False)
        st.download_button(
            "⬇️ Download as CSV",
            data=csv,
            file_name=f"attendance_{start_date}_to_{end_date}.csv",
            mime="text/csv"
        )


# ════════════════════════════════════════════════════════════════════════════
# PAGE 3 — STUDENTS
# ════════════════════════════════════════════════════════════════════════════
elif page == "👤 Students":
    st.markdown("# 👤 Student Management")

    tab1, tab2 = st.tabs(["Registered Students", "Add New Student"])

    with tab1:
        students = get_students()
        if students:
            df_s = safe_df(students)
            st.dataframe(df_s, use_container_width=True, hide_index=True)
        else:
            st.info("No students registered yet.")

    with tab2:
        st.markdown("### Register New Student")
        st.caption("After registering, add photos to `known_faces/<Name>/` and re-run `generate_embeddings.py`")

        with st.form("register_form"):
            name = st.text_input("Full Name *", placeholder="e.g. Ravi Kumar")
            roll = st.text_input("Roll Number", placeholder="e.g. CS2024001")
            email = st.text_input("Email", placeholder="student@example.com")
            phone = st.text_input("Phone (for alerts)", placeholder="+91XXXXXXXXXX")
            submitted = st.form_submit_button("Register Student")

            if submitted:
                if not name.strip():
                    st.error("Name is required.")
                else:
                    if register_student(name.strip(), roll, email, phone):
                        st.success(f"✅ **{name}** registered! Now add photos to `known_faces/{name}/`")
                    else:
                        st.warning(f"Student '{name}' already exists.")


# ════════════════════════════════════════════════════════════════════════════
# PAGE 4 — LOW ATTENDANCE
# ════════════════════════════════════════════════════════════════════════════
elif page == "⚠️ Low Attendance":
    st.markdown("# ⚠️ Low Attendance Report")

    col1, col2 = st.columns(2)
    with col1:
        threshold = st.slider("Minimum Attendance %", 50, 90, MIN_ATTENDANCE_PERCENT)
    with col2:
        days = st.number_input("Check last N days", min_value=7, max_value=180, value=30)

    if st.button("🔍 Check Now"):
        low = get_low_attendance_students(threshold, days)
        if not low:
            st.success(f"✅ All students have ≥ {threshold}% attendance in the last {days} days.")
        else:
            st.warning(f"⚠️ **{len(low)}** student(s) below {threshold}%")
            df_low = safe_df(low)
            st.dataframe(df_low, use_container_width=True, hide_index=True)

            if st.button("📨 Send Alerts (run alerts.py)"):
                st.info("Run `python alerts.py` from the terminal to send SMS alerts.")


# ════════════════════════════════════════════════════════════════════════════
# PAGE 5 — SETTINGS & TOOLS
# ════════════════════════════════════════════════════════════════════════════
elif page == "🔧 Settings & Tools":
    st.markdown("# 🔧 Settings & Tools")

    st.markdown("### 📁 Known Faces Directory")
    if os.path.exists(KNOWN_FACES_DIR):
        persons = [p for p in os.listdir(KNOWN_FACES_DIR)
                   if os.path.isdir(os.path.join(KNOWN_FACES_DIR, p))]
        if persons:
            st.success(f"Found **{len(persons)}** person(s): {', '.join(persons)}")
            for person in persons:
                imgs = os.listdir(os.path.join(KNOWN_FACES_DIR, person))
                st.markdown(f"- **{person}**: {len(imgs)} image(s)")
        else:
            st.warning("No subfolders found in `known_faces/`. Add face images.")
    else:
        st.error(f"`{KNOWN_FACES_DIR}/` directory not found.")

    st.markdown("---")
    st.markdown("### 🔄 Regenerate Embeddings")
    st.caption("Run this after adding new face images.")
    if st.button("▶ Run generate_embeddings.py"):
        with st.spinner("Generating embeddings..."):
            result = subprocess.run(
                [sys.executable, "generate_embeddings.py"],
                capture_output=True, text=True
            )
        if result.returncode == 0:
            st.success("✅ Embeddings generated!")
            st.code(result.stdout)
        else:
            st.error("❌ Error generating embeddings")
            st.code(result.stderr)

    st.markdown("---")
    st.markdown("### 🗄️ Database Info")
    st.json({
        "host": DB_CONFIG["host"],
        "port": DB_CONFIG["port"],
        "database": DB_CONFIG["database"],
        "user": DB_CONFIG["user"]
    })

    st.markdown("---")
    st.markdown("### 📖 Quick Start Guide")
    st.markdown("""
    1. **Setup DB** → Run `database_setup.sql` in pgAdmin
    2. **Add faces** → Create `known_faces/PersonName/photo.jpg`
    3. **Register student** → Use the Students page in this dashboard
    4. **Generate embeddings** → Run `python generate_embeddings.py`
    5. **Start recognition** → Run `python attendance.py`
    6. **View dashboard** → `streamlit run app.py`
    7. **Send alerts** → Run `python alerts.py`
    """)
