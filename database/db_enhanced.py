"""
SmartHire Enhanced Database Schema
Adds: Categories, Companies, Saved Jobs, Job Alerts, Application Status
Run AFTER db_init.py to add new tables
"""
import sqlite3, os

DB_PATH = os.path.join(os.path.dirname(__file__), 'smarthire.db')

def enhance_database():
    """Add new tables for enhanced features"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # ── Companies (for employer branding) ─────────────────────────────────
    c.execute('''CREATE TABLE IF NOT EXISTS companies (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT NOT NULL UNIQUE,
        slug        TEXT NOT NULL UNIQUE,
        description TEXT,
        industry    TEXT,
        logo_url    TEXT,
        website     TEXT,
        size        TEXT,
        location    TEXT,
        created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # ── Job categories ────────────────────────────────────────────────────
    c.execute('''CREATE TABLE IF NOT EXISTS job_categories (
        id    INTEGER PRIMARY KEY AUTOINCREMENT,
        name  TEXT NOT NULL UNIQUE,
        slug  TEXT NOT NULL UNIQUE,
        icon  TEXT,
        count INTEGER DEFAULT 0
    )''')
    
    # ── Saved jobs (bookmarks) ────────────────────────────────────────────
    c.execute('''CREATE TABLE IF NOT EXISTS saved_jobs (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER NOT NULL,
        job_id     INTEGER NOT NULL,
        saved_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (job_id)  REFERENCES jobs(id)  ON DELETE CASCADE,
        UNIQUE(user_id, job_id)
    )''')
    
    # ── Job alerts (email notifications) ──────────────────────────────────
    c.execute('''CREATE TABLE IF NOT EXISTS job_alerts (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id      INTEGER NOT NULL,
        keywords     TEXT,
        location     TEXT,
        category     TEXT,
        job_type     TEXT,
        min_salary   REAL,
        frequency    TEXT DEFAULT 'daily',
        is_active    INTEGER DEFAULT 1,
        last_sent    TIMESTAMP,
        created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )''')
    
    # ── Company followers ─────────────────────────────────────────────────
    c.execute('''CREATE TABLE IF NOT EXISTS company_followers (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER NOT NULL,
        company_id  INTEGER NOT NULL,
        followed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id)    REFERENCES users(id)     ON DELETE CASCADE,
        FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE,
        UNIQUE(user_id, company_id)
    )''')
    
    # ── Add columns to existing jobs table ────────────────────────────────
    try:
        c.execute("ALTER TABLE jobs ADD COLUMN category TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE jobs ADD COLUMN company_id INTEGER REFERENCES companies(id)")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE jobs ADD COLUMN experience_level TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE jobs ADD COLUMN application_deadline TIMESTAMP")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE jobs ADD COLUMN min_salary REAL")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE jobs ADD COLUMN max_salary REAL")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE jobs ADD COLUMN is_featured INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE jobs ADD COLUMN view_count INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE jobs ADD COLUMN application_count INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    
    # ── Enhanced applications table ───────────────────────────────────────
    try:
        c.execute("ALTER TABLE applications ADD COLUMN cover_letter TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE applications ADD COLUMN status_updated_at TIMESTAMP")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE applications ADD COLUMN employer_notes TEXT")
    except sqlite3.OperationalError:
        pass
    
    conn.commit()
    
    # ── Seed job categories ───────────────────────────────────────────────
    categories = [
        ('IT & Technology', 'it-technology', 'fa-laptop-code'),
        ('Banking & Finance', 'banking-finance', 'fa-building-columns'),
        ('Sales & Marketing', 'sales-marketing', 'fa-bullhorn'),
        ('Healthcare', 'healthcare', 'fa-heart-pulse'),
        ('Education & Training', 'education', 'fa-graduation-cap'),
        ('Engineering', 'engineering', 'fa-gears'),
        ('Hospitality & Tourism', 'hospitality', 'fa-hotel'),
        ('NGO & Development', 'ngo-development', 'fa-hands-holding-circle'),
        ('Customer Service', 'customer-service', 'fa-headset'),
        ('Construction & Real Estate', 'construction', 'fa-building'),
        ('Agriculture', 'agriculture', 'fa-seedling'),
        ('Admin & Office', 'admin-office', 'fa-briefcase'),
        ('Legal', 'legal', 'fa-scale-balanced'),
        ('Manufacturing', 'manufacturing', 'fa-industry'),
        ('Media & Communications', 'media', 'fa-newspaper'),
        ('Transport & Logistics', 'transport', 'fa-truck'),
        ('Retail', 'retail', 'fa-cart-shopping'),
        ('Security', 'security', 'fa-shield'),
    ]
    
    for name, slug, icon in categories:
        try:
            c.execute("INSERT OR IGNORE INTO job_categories (name, slug, icon) VALUES (?,?,?)",
                      (name, slug, icon))
        except Exception:
            pass
    
    conn.commit()
    conn.close()
    print("[✓] Enhanced database schema applied!")
    print("[✓] 18 job categories seeded")

if __name__ == '__main__':
    enhance_database()
