-- ============================================
-- Smart Attendance System - PostgreSQL Setup
-- Run this in pgAdmin Query Tool
-- ============================================

-- Create the database (run this separately if needed)
-- CREATE DATABASE attendance_db;

-- Connect to attendance_db, then run below:

-- Students table (known faces registry)
CREATE TABLE IF NOT EXISTS students (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    roll_number VARCHAR(50),
    email VARCHAR(150),
    phone VARCHAR(20),
    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Attendance records table
CREATE TABLE IF NOT EXISTS attendance (
    id SERIAL PRIMARY KEY,
    student_name VARCHAR(100) NOT NULL,
    date DATE NOT NULL,
    time TIME NOT NULL,
    status VARCHAR(20) DEFAULT 'Present',
    UNIQUE(student_name, date)  -- Prevent duplicate entries per day
);

-- Alerts log table
CREATE TABLE IF NOT EXISTS alerts (
    id SERIAL PRIMARY KEY,
    student_name VARCHAR(100),
    message TEXT,
    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Index for faster queries
CREATE INDEX IF NOT EXISTS idx_attendance_date ON attendance(date);
CREATE INDEX IF NOT EXISTS idx_attendance_name ON attendance(student_name);

-- Sample data (optional - remove in production)
INSERT INTO students (name, roll_number, email) VALUES
    ('Demo Student', 'CS001', 'demo@example.com')
ON CONFLICT (name) DO NOTHING;

SELECT 'Database setup complete!' AS status;
