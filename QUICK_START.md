# 🚀 SmartHire v2 - QUICK START GUIDE

## ⚡ INSTANT SETUP (3 Steps)

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Setup Database
```bash
# Initialize main database (creates tables + default admin)
python database/db_init.py

# Add enhanced features (categories, companies, new fields)
python database/db_enhanced.py
```

### Step 3: Run Application
```bash
python app.py
```

**That's it!** Open http://127.0.0.1:5000

---

## 🎨 WHAT YOU'LL SEE

### ✅ Home Page (Vibrant Red Theme)
- Electric red gradient hero
- Liquid blob animations
- Glowing text effects
- "Browse Jobs" button (primary CTA)
- Stats with counter animations
- Feature cards with hover effects

### ✅ Browse Jobs Page (`/jobs`)
- Professional search bar (keyword + location)
- **Sidebar Filters**:
  - 18 job categories
  - Job type, experience, salary
- Job cards with company logos
- Save job bookmarks
- Featured job badges
- Sort by date/salary/relevance

### ✅ Admin Panel (`/admin`)
- Login: `superadmin` / `Admin@1234!`
- Dashboard with charts
- User management
- Job management
- Payment tracking
- AI model monitoring

---

## 🎯 KEY FEATURES ENABLED

✅ **Advanced Job Search** — Multi-filter discovery  
✅ **18 Job Categories** — IT, Banking, Healthcare, etc.  
✅ **Save Jobs** — Bookmark functionality  
✅ **Company Profiles** — Employer branding  
✅ **AI Match Scores** — TF-IDF algorithm  
✅ **M-Pesa Payments** — Paystack integration  
✅ **Vibrant Red Theme** — Liquid CSS animations  

---

## 🐛 TROUBLESHOOTING

### Problem: "No module named 'PyPDF2'"
```bash
pip install PyPDF2
```

### Problem: "No such column: admin_role"
```bash
# Delete old database
del database\smarthire.db  # Windows
rm database/smarthire.db   # Mac/Linux

# Recreate fresh
python database/db_init.py
python database/db_enhanced.py
```

### Problem: "Browse Jobs link not working"
**Solution**: Make sure you ran `python database/db_enhanced.py`  
This creates the required tables and categories.

### Problem: "Page looks different than expected"
**Solution**: Hard refresh your browser  
- Windows: `Ctrl + Shift + R`
- Mac: `Cmd + Shift + R`

---

## 🎨 DESIGN CHANGES

### OLD (Sage Green Theme):
- Calm, professional
- Sage green (#4a7c59)
- Soft pastels
- Subtle animations

### NEW (Vibrant Red Theme):
- Energetic, modern
- Electric red (#FF1744)
- Bold gradients
- Liquid animations
- Glowing effects
- Floating elements

---

## 📍 NAVIGATION STRUCTURE

```
Home (/)
├── Browse Jobs (/jobs) ← NEW!
│   ├── Job Detail (/jobs/<id>)
│   ├── Company Profile (/companies/<id>)
│   └── Saved Jobs (/saved-jobs)
├── Pricing (/pricing)
├── Login (/login)
├── Register (/register)
└── Dashboard (role-based)
    ├── Job Seeker Dashboard
    │   ├── Upload CV
    │   ├── View CV
    │   └── Saved Jobs
    ├── Employer Dashboard
    │   ├── Post Job
    │   └── View Candidates
    └── Admin Panel (/admin)
        ├── Dashboard
        ├── Users
        ├── Jobs
        ├── Payments
        ├── AI Monitor
        ├── Settings
        └── Audit Log
```

---

## 🎯 TESTING CHECKLIST

After setup, test these features:

**Public Pages:**
- [ ] Home page loads with red theme
- [ ] "Browse Jobs" button visible
- [ ] Liquid animations working
- [ ] Stats counter animates

**Browse Jobs:**
- [ ] `/jobs` page loads
- [ ] Search bar functional
- [ ] Filters work (category, type, salary)
- [ ] Job cards display correctly
- [ ] Save job button appears (if logged in)

**Authentication:**
- [ ] Register as job seeker
- [ ] Upload CV
- [ ] Apply to job → see match score
- [ ] Save a job → appears in Saved Jobs

**Admin:**
- [ ] Login at `/admin`
- [ ] Dashboard shows charts
- [ ] Can view users, jobs, payments
- [ ] AI monitor shows tests
- [ ] Can run AI tests manually

---

## 💡 TIPS

1. **Add Sample Jobs**: The browse page looks best with 10+ jobs
2. **Create Companies**: Add company logos for professional look
3. **Feature Jobs**: Set `is_featured=1` for promotional jobs
4. **Test Filters**: Add jobs in different categories to test filtering

---

## 📦 PACKAGE CONTENTS

**47 Files Total:**
- 3 Python modules (app, matcher, extractor)
- 2 Database scripts (init + enhanced)
- 3 CSS files (main + admin + vibrant)
- 2 JS files (main + admin)
- 28 HTML templates
- 8 Documentation files

---

## 🚀 DEPLOY TO PRODUCTION

See `DEPLOYMENT.md` for:
- Gunicorn setup
- Nginx configuration
- SSL certificate
- Paystack webhook setup
- Environment variables

---

**SmartHire v2** — Your vibrant, AI-powered job platform is ready! 🔥
