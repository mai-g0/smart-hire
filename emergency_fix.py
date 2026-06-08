"""
Emergency Fix Script for SmartHire
Run this to temporarily remove the Browse Jobs link until you update app.py
"""

import os
import sys

# Find base.html
base_html_path = os.path.join(os.path.dirname(__file__), 'templates', 'base.html')

if not os.path.exists(base_html_path):
    print("❌ Could not find templates/base.html")
    sys.exit(1)

print("Reading base.html...")
with open(base_html_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Remove the Browse Jobs link temporarily
if "url_for('browse_jobs')" in content:
    print("⚠️  Found Browse Jobs link - commenting it out...")
    
    # Replace the line with a comment
    content = content.replace(
        '<a href="{{ url_for(\'browse_jobs\') }}">Browse Jobs</a>',
        '<!-- <a href="{{ url_for(\'browse_jobs\') }}">Browse Jobs</a> -->'
    )
    
    # Write back
    with open(base_html_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ Temporary fix applied!")
    print("\nYour site should now load without errors.")
    print("\n⚠️  To get Browse Jobs working:")
    print("   1. Extract the NEW smarthire_v2_FIXED.zip")
    print("   2. Replace your app.py with the one from the ZIP")
    print("   3. Run: python database/db_enhanced.py")
    print("   4. Restart app.py")
else:
    print("✅ No Browse Jobs link found - already fixed or not present")

print("\nDone!")
