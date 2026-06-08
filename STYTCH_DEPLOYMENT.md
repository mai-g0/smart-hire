# Stytch Integration Checklist & Deployment Guide

## Pre-Deployment Verification

### Code Changes ✅
- [x] `stytch_service.py` - Created with full API integration
- [x] `app.py` - Updated with new routes and flows
- [x] `requirements.txt` - Added stytch==6.5.0
- [x] `database/db_init.py` - Added email_verified & stytch_user_id columns
- [x] `templates/verify_email.html` - Created verification form
- [x] `.env.example` - Added Stytch configuration

### Documentation ✅
- [x] `STYTCH_INTEGRATION.md` - Complete integration guide
- [x] `STYTCH_QUICKSTART.md` - 5-minute setup guide
- [x] `STYTCH_IMPLEMENTATION_SUMMARY.md` - Technical summary

## Deployment Steps

### Step 1: Prepare Environment

```bash
# Navigate to project
cd /path/to/smarthire

# Backup existing .env (if exists)
cp .env .env.backup

# Copy template
cp .env.example .env
```

### Step 2: Configure Stytch Credentials

**Get from https://stytch.com/dashboard:**

1. Sign in to Stytch dashboard
2. Select your project
3. Go to **Settings** → **API Keys**
4. Copy `Project ID` and `Secret`

**Edit `.env`:**
```bash
nano .env  # or edit with your editor
```

Add or update:
```env
STYTCH_PROJECT_ID=your-project-id-here
STYTCH_SECRET=your-secret-here
STYTCH_ENVIRONMENT=test  # use 'test' for dev, 'live' for production
```

### Step 3: Install Dependencies

```bash
# Create/activate virtual environment (if using one)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install/update packages
pip install -r requirements.txt
```

### Step 4: Database Migration

```bash
# If this is a fresh install:
python database/db_init.py

# If upgrading from previous version:
# The new columns will be added automatically when the app runs
# Or manually add columns if needed:
# sqlite3 database/smarthire.db < stytch_migration.sql
```

### Step 5: Test Locally

```bash
# Run application
python app.py

# Should output:
# * Running on http://127.0.0.1:5000
```

**Test Registration:**
1. Go to http://localhost:5000/register
2. Fill form:
   - Full Name: Test User
   - Username: testuser
   - Email: your-real-email@domain.com
   - Password: TestPass123
   - Role: Job Seeker
3. Submit
4. Check email for 6-digit code
5. Enter code at /verify-email
6. Login works!

### Step 6: Production Deployment

```bash
# Update .env for production
STYTCH_ENVIRONMENT=live
FLASK_ENV=production
DEBUG=False
SECRET_KEY=your-long-random-secret-key

# Ensure HTTPS is enabled
APP_BASE_URL=https://yourdomain.com  # Not http://

# Deploy to your server
# (depends on your hosting provider)
```

## Configuration Reference

### Required Environment Variables

```env
# Stytch
STYTCH_PROJECT_ID=required
STYTCH_SECRET=required
STYTCH_ENVIRONMENT=test|live

# Flask (existing)
FLASK_ENV=development|production
SECRET_KEY=required
APP_BASE_URL=http://localhost:5000
```

### Optional Environment Variables

```env
# For production
LOG_LEVEL=INFO|DEBUG|WARNING|ERROR
```

## Troubleshooting

### Issue: "Stytch not configured" warning

**Cause:** Missing STYTCH_PROJECT_ID or STYTCH_SECRET

**Fix:**
```bash
# Check .env
grep STYTCH .env

# Should show:
# STYTCH_PROJECT_ID=abc123...
# STYTCH_SECRET=secret_...
# STYTCH_ENVIRONMENT=test
```

### Issue: Email not received

**Check:**
1. Is STYTCH_ENVIRONMENT=test correct? (test mode may not send actual emails)
2. Check spam/junk folder
3. Check Stytch dashboard logs
4. Verify email address in registration form

**Fix:**
```bash
# In test mode, check Stytch test credentials
# For live emails, ensure STYTCH_ENVIRONMENT=live
```

### Issue: "Invalid verification code"

**Possible causes:**
- Code already used
- Code expired (>10 minutes)
- Typo in code
- Using code from different email attempt

**Fix:**
- Click "Resend Code"
- Wait for new code
- Enter immediately

### Issue: Database column not found

**Cause:** Old database without email_verified column

**Fix:**
```bash
# Delete old database
rm database/smarthire.db

# Reinitialize
python database/db_init.py
```

### Issue: 500 error on registration

**Check logs:**
```bash
# View last errors
tail -50 logs/smarthire.log

# Common causes:
# - Stytch credentials invalid
# - Network issue connecting to Stytch
# - Database schema mismatch
```

## Performance Optimization

### For Production:

1. **Enable caching:**
   ```python
   SESSION_PERMANENT = True
   PERMANENT_SESSION_LIFETIME = 7 * 24 * 60 * 60  # 7 days
   ```

2. **Use connection pooling for database**

3. **Consider rate limiting on /resend-verification-code:**
   ```python
   from flask_limiter import Limiter
   limiter = Limiter(app, key_func=lambda: request.remote_addr)
   
   @app.route('/resend-verification-code', methods=['POST'])
   @limiter.limit("5 per minute")
   def resend_verification_code():
       # ...
   ```

4. **Enable HTTPS only:**
   ```python
   SESSION_COOKIE_SECURE = True  # Only send over HTTPS
   SESSION_COOKIE_HTTPONLY = True
   SESSION_COOKIE_SAMESITE = 'Strict'
   ```

## Monitoring

### Track Key Metrics:

```sql
-- Verification success rate
SELECT 
  COUNT(*) total,
  SUM(CASE WHEN email_verified=1 THEN 1 ELSE 0 END) verified,
  ROUND(100.0 * SUM(CASE WHEN email_verified=1 THEN 1 ELSE 0 END) / COUNT(*), 2) success_rate
FROM users;

-- Registration over time
SELECT DATE(created_at), COUNT(*) FROM users GROUP BY DATE(created_at);

-- Failed logins (audit log)
SELECT COUNT(*) FROM audit_log WHERE action='login' AND target LIKE '%failed%';
```

### Log Monitoring:

```bash
# Watch for errors in real-time
tail -f logs/smarthire.log | grep -i error

# Count errors by type
grep -i error logs/smarthire.log | cut -d: -f3 | sort | uniq -c

# Find Stytch-related logs
grep -i stytch logs/smarthire.log
```

## Rollback Plan

If issues arise:

```bash
# 1. Restore old .env
cp .env.backup .env

# 2. Restore old database (if backed up)
cp database/smarthire.db.backup database/smarthire.db

# 3. Remove Stytch-related code (comment out in app.py)
# Or revert git if using version control:
git revert <commit-hash>

# 4. Restart application
python app.py
```

## Security Checklist

Before going to production:

- [ ] `.env` not committed to git
- [ ] `.gitignore` includes `.env`
- [ ] STYTCH_ENVIRONMENT=live
- [ ] SECRET_KEY is strong random string
- [ ] HTTPS enforced
- [ ] SESSION_COOKIE_SECURE=True
- [ ] SESSION_COOKIE_HTTPONLY=True
- [ ] Logs don't contain sensitive data
- [ ] API rate limiting enabled
- [ ] Email verification required enabled
- [ ] Admin users verified
- [ ] Database backed up
- [ ] Error logging monitored

## Support Contacts

| Issue | Contact |
|-------|---------|
| Stytch API issues | https://stytch.com/support |
| SmartHire bugs | Check logs, refer to documentation |
| Email not sending | Check Stytch dashboard |
| Database issues | Backup & reinit if needed |

## Success Metrics

Track these after deployment:

1. **Registration completion rate:**
   - Target: >90% users complete email verification
   
2. **Time to verify:**
   - Target: <2 minutes average
   
3. **Code resend rate:**
   - Target: <10% of users resend

4. **Login success:**
   - Target: >99% for verified users
   
5. **Error rate:**
   - Target: <0.1% failed verifications

## Next Steps

After deployment, consider:

1. **Add password reset via email verification**
2. **Implement SMS-based OTP** (Stytch supports this)
3. **Add social login** (Google, GitHub)
4. **Implement 2FA** for employers
5. **Email customization** for branding
6. **Analytics integration** for verification funnel

---

**Questions?** Refer to:
- STYTCH_INTEGRATION.md - Full technical guide
- STYTCH_QUICKSTART.md - 5-minute setup
- logs/smarthire.log - Application logs
