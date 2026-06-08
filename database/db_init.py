"""
SmartHire — Database Initialization & Migration
Handles all table creation with safe IF NOT EXISTS guards.
Run: python database/db_init.py
"""
import sqlite3, os, logging
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'smarthire.db')
logger = logging.getLogger(__name__)


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_database():
    """Create all tables with IF NOT EXISTS."""
    conn = get_db_connection()
    c = conn.cursor()

    # ── Users (extended with admin_role + status) ─────────────────────────
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        username     TEXT UNIQUE NOT NULL,
        email        TEXT UNIQUE NOT NULL,
        password     TEXT NOT NULL,
        role         TEXT NOT NULL DEFAULT 'jobseeker',
        admin_role   TEXT DEFAULT NULL,
        full_name    TEXT,
        phone        TEXT,
        status       TEXT NOT NULL DEFAULT 'active',
        last_login   TIMESTAMP,
        created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # ── CVs ───────────────────────────────────────────────────────────────
    c.execute('''CREATE TABLE IF NOT EXISTS cvs (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id          INTEGER NOT NULL,
        filename         TEXT NOT NULL,
        raw_text         TEXT NOT NULL,
        extracted_skills TEXT,
        uploaded_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )''')

    # ── Jobs ──────────────────────────────────────────────────────────────
    c.execute('''CREATE TABLE IF NOT EXISTS jobs (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        employer_id     INTEGER NOT NULL,
        title           TEXT NOT NULL,
        description     TEXT NOT NULL,
        required_skills TEXT NOT NULL,
        location        TEXT,
        salary_range    TEXT,
        job_type        TEXT,
        status          TEXT NOT NULL DEFAULT 'active',
        posted_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (employer_id) REFERENCES users(id) ON DELETE CASCADE
    )''')

    # ── Applications ──────────────────────────────────────────────────────
    c.execute('''CREATE TABLE IF NOT EXISTS applications (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id        INTEGER NOT NULL,
        jobseeker_id  INTEGER NOT NULL,
        cv_id         INTEGER NOT NULL,
        match_score   REAL NOT NULL DEFAULT 0,
        status        TEXT NOT NULL DEFAULT 'pending',
        applied_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (job_id)       REFERENCES jobs(id)  ON DELETE CASCADE,
        FOREIGN KEY (jobseeker_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (cv_id)        REFERENCES cvs(id)   ON DELETE CASCADE,
        UNIQUE(job_id, jobseeker_id)
    )''')

    # ── Payments ──────────────────────────────────────────────────────────
    c.execute('''CREATE TABLE IF NOT EXISTS payments (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id          INTEGER NOT NULL,
        reference        TEXT UNIQUE NOT NULL,
        paystack_ref     TEXT,
        amount           REAL NOT NULL,
        currency         TEXT NOT NULL DEFAULT 'KES',
        channel          TEXT,
        phone            TEXT,
        plan             TEXT,
        status           TEXT NOT NULL DEFAULT 'pending',
        paid_at          TIMESTAMP,
        metadata         TEXT,
        created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )''')

    # ── Subscriptions ─────────────────────────────────────────────────────
    c.execute('''CREATE TABLE IF NOT EXISTS subscriptions (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id      INTEGER NOT NULL UNIQUE,
        plan         TEXT NOT NULL DEFAULT 'free',
        starts_at    TIMESTAMP,
        expires_at   TIMESTAMP,
        payment_id   INTEGER,
        status       TEXT NOT NULL DEFAULT 'inactive',
        FOREIGN KEY (user_id)    REFERENCES users(id)    ON DELETE CASCADE,
        FOREIGN KEY (payment_id) REFERENCES payments(id)
    )''')

    # ── AI test log ───────────────────────────────────────────────────────
    c.execute('''CREATE TABLE IF NOT EXISTS ai_test_log (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        test_name    TEXT NOT NULL,
        status       TEXT NOT NULL,
        score        REAL,
        duration_ms  REAL,
        details      TEXT,
        triggered_by TEXT DEFAULT 'system',
        created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # ── System settings ───────────────────────────────────────────────────
    c.execute('''CREATE TABLE IF NOT EXISTS settings (
        key   TEXT PRIMARY KEY,
        value TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # ── Audit log ─────────────────────────────────────────────────────────
    c.execute('''CREATE TABLE IF NOT EXISTS audit_log (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER,
        action     TEXT NOT NULL,
        target     TEXT,
        ip_address TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    conn.commit()
    
    # ── Migrate existing users table if needed ────────────────────────────
    try:
        # Check if admin_role column exists
        c.execute("SELECT admin_role FROM users LIMIT 1")
    except sqlite3.OperationalError:
        # Column doesn't exist - add it
        print("[DB] Migrating users table: adding admin_role, phone, status columns...")
        try:
            c.execute("ALTER TABLE users ADD COLUMN admin_role TEXT DEFAULT NULL")
        except sqlite3.OperationalError:
            pass  # Column already exists
        try:
            c.execute("ALTER TABLE users ADD COLUMN phone TEXT")
        except sqlite3.OperationalError:
            pass
        try:
            c.execute("ALTER TABLE users ADD COLUMN status TEXT NOT NULL DEFAULT 'active'")
        except sqlite3.OperationalError:
            pass
        try:
            c.execute("ALTER TABLE users ADD COLUMN last_login TIMESTAMP")
        except sqlite3.OperationalError:
            pass
        conn.commit()
        print("[DB] Migration complete!")
    
    conn.close()
    print(f"[DB] Initialized: {DB_PATH}")


def seed_defaults():
    """Insert default settings and a superadmin if none exists."""
    import os
    from werkzeug.security import generate_password_hash

    conn = get_db_connection()

    # Default settings
    defaults = [
        ('site_name',        'SmartHire'),
        ('site_tagline',     'AI-Powered Job Matching'),
        ('contact_email',    'admin@smarthire.co.ke'),
        ('maintenance_mode', '0'),
        ('registration_open','1'),
        ('premium_price',    '999'),
        ('currency',         'KES'),
    ]
    for k, v in defaults:
        conn.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?,?)", (k, v))

    # Bootstrap superadmin from env or defaults
    admin_user  = os.getenv('ADMIN_USERNAME', 'superadmin')
    admin_email = os.getenv('ADMIN_EMAIL',    'admin@smarthire.co.ke')
    admin_pass  = os.getenv('ADMIN_PASSWORD', 'Admin@1234!')

    existing = conn.execute(
        "SELECT id FROM users WHERE admin_role='superadmin' LIMIT 1"
    ).fetchone()

    if not existing:
        conn.execute(
            """INSERT OR IGNORE INTO users
               (username,email,password,role,admin_role,full_name,status)
               VALUES (?,?,?,?,?,?,?)""",
            (admin_user, admin_email,
             generate_password_hash(admin_pass),
             'admin', 'superadmin', 'Super Admin', 'active')
        )
        print(f"[DB] Superadmin created: {admin_user} / {admin_pass}")

    conn.commit()
    conn.close()


if __name__ == '__main__':
    init_database()
    seed_defaults()
