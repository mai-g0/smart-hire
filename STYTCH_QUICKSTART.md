# Quick Start — Stytch Integration

## 5-Minute Setup

### Step 1: Get Stytch Credentials (2 minutes)

1. Go to [stytch.com/sign-up](https://stytch.com/sign-up)
2. Create account and verify email
3. Create a new project
4. Go to **API Keys** section
5. Copy:
   - `Project ID`
   - `Secret`

### Step 2: Configure Environment (1 minute)

```bash
# Copy template
cp .env.example .env

# Edit .env and add:
STYTCH_PROJECT_ID=your-project-id
STYTCH_SECRET=your-secret
STYTCH_ENVIRONMENT=test
```

### Step 3: Install Dependencies (1 minute)

```bash
pip install -r requirements.txt
```

### Step 4: Reset Database (1 minute)

```bash
# If upgrading from old version, delete old database
rm database/smarthire.db

# Initialize new database with Stytch fields
python database/db_init.py
```

### Step 5: Run Application

```bash
python app.py
```

## Test Registration

1. **Register:** Go to http://localhost:5000/register
2. **Fill form** with test data
3. **Check email** for 6-digit code
4. **Enter code** on verification page
5. **Login** with credentials

## Done! 🎉

Your app now has:
- ✅ Email-based OTP verification
- ✅ Automatic signup confirmation
- ✅ Secure email verification
- ✅ Login protection (must verify email first)

## Need Help?

- Full guide: See [STYTCH_INTEGRATION.md](STYTCH_INTEGRATION.md)
- Issues: Check [logs/smarthire.log](logs/smarthire.log)
- Stytch docs: https://stytch.com/docs

## Environment Variables Reference

```env
# Required for Stytch
STYTCH_PROJECT_ID=your-project-id-from-stytch
STYTCH_SECRET=your-secret-from-stytch
STYTCH_ENVIRONMENT=test    # 'test' for dev, 'live' for production

# Also needed (from existing config)
SECRET_KEY=your-secret-key
FLASK_ENV=development
APP_BASE_URL=http://127.0.0.1:5000
```

## What Changed?

### New Files
- `stytch_service.py` - Stytch API integration
- `templates/verify_email.html` - Email verification form
- `STYTCH_INTEGRATION.md` - Full documentation

### Modified Files
- `app.py` - Updated registration and login routes
- `requirements.txt` - Added `stytch==6.5.0`
- `.env.example` - Added Stytch credentials
- `database/db_init.py` - Added `email_verified` and `stytch_user_id` fields

## Architecture

```
User Registration
    ↓
Stytch sends OTP email
    ↓
User enters code
    ↓
Stytch verifies code
    ↓
User marked as verified
    ↓
Can now login
```

## API Endpoints

| Method | Route | Purpose |
|--------|-------|---------|
| POST | `/register` | Create account, trigger email OTP |
| GET | `/verify-email` | Show verification form |
| POST | `/verify-email` | Verify OTP code |
| POST | `/resend-verification-code` | Resend code via AJAX |
| POST | `/login` | Login (checks email verified) |

## Database Changes

New columns in `users` table:
- `email_verified` (0 = unverified, 1 = verified)
- `stytch_user_id` (Stytch user ID)

Query to check:
```sql
SELECT id, username, email, email_verified FROM users;
```

## Disable Stytch (Optional)

If you want to disable Stytch without removing code:

1. Don't set `STYTCH_PROJECT_ID` and `STYTCH_SECRET` in `.env`
2. App will log warning and auto-verify emails
3. All new users get `email_verified = 1`

⚠️ **Not recommended for production!**

---

**Questions?** Check [STYTCH_INTEGRATION.md](STYTCH_INTEGRATION.md) for detailed documentation.
