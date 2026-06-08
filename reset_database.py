"""
SmartHire Database Reset/Migration Tool
Use this if you have database errors or want to start fresh.
"""
import os
import sys

DB_PATH = os.path.join(os.path.dirname(__file__), 'database', 'smarthire.db')

def reset_database():
    """Delete old database and create fresh one."""
    if os.path.exists(DB_PATH):
        backup = DB_PATH + '.backup'
        print(f"[!] Backing up old database to: {backup}")
        if os.path.exists(backup):
            os.remove(backup)
        os.rename(DB_PATH, backup)
        print("[✓] Old database backed up")
    
    print("[→] Creating fresh database...")
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'database'))
    from db_init import init_database, seed_defaults
    
    init_database()
    seed_defaults()
    
    print("\n" + "="*60)
    print("  DATABASE RESET COMPLETE!")
    print("="*60)
    print("  Default admin account:")
    print("  Username: superadmin")
    print("  Password: Admin@1234!")
    print("  Login at: http://127.0.0.1:5000/admin")
    print("="*60)

if __name__ == '__main__':
    print("\n⚠️  WARNING: This will reset your database!")
    print("All users, jobs, and data will be lost.")
    print("A backup will be saved as smarthire.db.backup\n")
    
    response = input("Continue? (yes/no): ").strip().lower()
    if response in ('yes', 'y'):
        reset_database()
    else:
        print("Cancelled.")
