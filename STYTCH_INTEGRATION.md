# SmartHire — Stytch API Integration Guide

## Overview

SmartHire now includes integrated email verification and authentication using **Stytch**, a modern authentication platform. This provides:

- ✅ **Email-based OTP verification** - Secure one-time password authentication
- ✅ **Automatic email verification** - All new registrations require email confirmation
- ✅ **Enterprise-grade security** - Stytch handles all security complexities
- ✅ **Easy account recovery** - Users can reset passwords via verified email
- ✅ **Session management** - Secure token-based session handling

## Setup Instructions

### 1. Create a Stytch Account

1. Visit [stytch.com](https://stytch.com)
2. Sign up for a free account
3. Create a new project
4. Go to **Settings** → **API Keys** to get your credentials

You'll need:
- **Project ID** - Unique identifier for your project
- **Secret** - Private API key (keep this secure!)

### 2. Configure Environment Variables

Copy `.env.example` to `.env` and add your Stytch credentials:

```bash
cp .env.example .env
```

Edit `.env` and fill in:

```env
STYTCH_PROJECT_ID=your-stytch-project-id-here
STYTCH_SECRET=your-stytch-secret-here
STYTCH_ENVIRONMENT=test  # Use 'test' for development, 'live' for production
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

This installs the official Stytch Python SDK:
```
stytch==6.5.0
```

### 4. Initialize/Migrate Database

If you have an existing database, Stytch will automatically add the required columns on next run:

```bash
python database/db_init.py
```

New columns added to `users` table:
- `email_verified` (BOOLEAN) - Whether email is verified
- `stytch_user_id` (TEXT) - Stytch user ID for integration

## How It Works

### Registration Flow

1. **User submits registration form**
   - Provides: Full name, username, email, password, role
   - Application validates and stores user with `email_verified = 0`

2. **Stytch sends OTP to email**
   - Automatic 6-digit code sent to user's email
   - Code valid for 10 minutes
   - User redirected to `/verify-email`

3. **User enters verification code**
   - Enters 6-digit code from email
   - Application sends code to Stytch API for verification
   - Stytch confirms user identity

4. **Email verified, login enabled**
   - User marked as `email_verified = 1`
   - Stytch user ID stored in database
   - User can now login

### Login Flow

1. **User enters credentials**
   - Username and password validated

2. **Email verification check**
   - If `email_verified = 0`, user is sent to `/verify-email`
   - If `email_verified = 1`, login proceeds normally

3. **Session created**
   - User logged in and redirected to dashboard
   - Last login timestamp recorded

### Resend Code Flow

- Users can resend verification codes on `/verify-email` page
- Resend button has 60-second cooldown
- Unlimited resends available

## API Routes

### Registration Endpoints

#### `POST /register`
User registration with email verification

**Form Parameters:**
```
full_name    : string (required)
username     : string (required, unique)
email        : string (required, unique)
password     : string (required, min 6 chars)
role         : string (required, 'jobseeker' or 'employer')
```

**Response:**
- Success: Redirects to `/verify-email` with session data
- Error: Redirects to `/register` with error message

#### `GET /verify-email`
Shows email verification form

**Query Parameters:** None

**Response:**
- Shows OTP input form
- Email address displayed
- Resend code option available

#### `POST /verify-email`
Verify OTP code

**Form Parameters:**
```
verification_code : string (6 digits)
```

**Response:**
- Success: Redirects to `/login`, user can login
- Error: Redirects to `/verify-email` with error message

#### `POST /resend-verification-code`
Resend OTP code to email (AJAX)

**Response (JSON):**
```json
{
  "success": true,
  "message": "Verification code resent"
}
```

### Existing Endpoints Modified

#### `POST /login`
Modified to check email verification status

- If email not verified: redirects to `/verify-email`
- If email verified: proceeds with login

## File Structure

```
smarthire/
├── stytch_service.py          ← NEW: Stytch integration module
├── app.py                      ← UPDATED: Integrated Stytch routes
├── requirements.txt            ← UPDATED: Added stytch==6.5.0
├── .env.example               ← UPDATED: Added Stytch credentials
├── database/
│   └── db_init.py             ← UPDATED: Added email_verified, stytch_user_id
└── templates/
    └── verify_email.html      ← NEW: Email verification form
```

## Stytch Service Module

The `stytch_service.py` module provides:

### StytchService Class

**Methods:**

```python
# Send OTP to new email
send_signup_email_otp(email: str) -> (bool, str, str)

# Verify OTP code
verify_email_otp(email: str, code: str) -> (bool, dict, str)

# Resend OTP
resend_signup_email_otp(email: str) -> (bool, str, str)

# Check if configured
is_configured() -> bool

# Create user in Stytch
create_user(email: str, attributes: dict) -> (bool, str, str)

# Get user from Stytch
get_user(user_id: str) -> (bool, dict, str)

# Delete user from Stytch
delete_user(user_id: str) -> (bool, str)
```

**Usage:**

```python
from stytch_service import get_stytch_service

stytch_svc = get_stytch_service()

# Send verification email
success, email_id, error = stytch_svc.send_signup_email_otp("user@example.com")

# Verify code
success, user_data, error = stytch_svc.verify_email_otp("user@example.com", "123456")

# Check configuration
if stytch_svc.is_configured():
    print("Stytch is ready!")
```

## Error Handling

### Configuration Issues

If Stytch credentials are missing:
- Application continues without email verification
- All users marked as email verified automatically
- Warning logged to console

### Verification Failures

- Invalid/expired code: "Invalid or expired verification code"
- Network error: Specific error message from Stytch
- Server error: "Verification failed"

### User Feedback

All errors displayed via Flask flash messages on UI

## Security Best Practices

✅ **Do:**
- Store `STYTCH_SECRET` in environment variables only
- Use `STYTCH_ENVIRONMENT=test` during development
- Switch to `STYTCH_ENVIRONMENT=live` in production
- Regularly rotate API keys
- Monitor failed verification attempts in logs

❌ **Don't:**
- Commit `.env` with real credentials to version control
- Share `STYTCH_SECRET` in code or logs
- Use hardcoded credentials
- Disable email verification requirement

## Testing

### Test Email Addresses (Stytch Test Environment)

Use test credentials in test environment:
```
test-user@example.com
Code: 000000 (in test mode, any code works)
```

### Manual Testing

1. **Register new user:**
   - Go to `/register`
   - Fill form with test data
   - Submit

2. **Check email:**
   - Check email inbox for verification code
   - (In test environment, check Stytch dashboard)

3. **Verify email:**
   - Go to `/verify-email`
   - Enter code
   - Verify success

4. **Login:**
   - Go to `/login`
   - Use username and password
   - Should login successfully

## Logging

All Stytch operations logged to `logs/smarthire.log`:

```
2026-02-20 14:32:15 [INFO] stytch_service: Verification OTP sent to user@example.com
2026-02-20 14:35:22 [INFO] stytch_service: Email OTP verified for user@example.com
2026-02-20 14:36:01 [WARNING] stytch_service: Stytch not configured - proceeding without email verification
```

## FAQ

### Q: Can users login without verifying email?
**A:** No. If email is not verified, they're sent to the verification page.

### Q: What if user loses/doesn't receive code?
**A:** They can click "Resend Code" button (60-second cooldown).

### Q: What if Stytch API is down?
**A:** The application will log a warning and allow registration without email verification.

### Q: Can I disable email verification?
**A:** Not recommended for production. Remove Stytch credentials to disable, but this reduces security.

### Q: How long is code valid?
**A:** 10 minutes (set by Stytch)

### Q: Can users change email after registration?
**A:** Currently, no. This would require additional feature development.

### Q: How do I migrate existing users?
**A:** Set `email_verified = 1` for existing users:
```sql
UPDATE users SET email_verified = 1 WHERE email_verified = 0;
```

## Troubleshooting

### "Email service not configured"
- Check `.env` has correct `STYTCH_PROJECT_ID` and `STYTCH_SECRET`
- Verify `stytch` package installed: `pip install stytch==6.5.0`
- Check logs for initialization errors

### "Invalid or expired verification code"
- Code already used
- Code expired (>10 minutes)
- Code entered incorrectly
- User clicking resend while code not yet received

### Application starts but emails not sending
- Check Stytch API keys are correct
- Verify email address format is valid
- Check Stytch dashboard for rate limiting
- Review application logs for specific error

### Users can't login after email verification
- Check database: `SELECT email_verified FROM users WHERE id=X;`
- Verify `email_verified` column exists: `PRAGMA table_info(users);`
- Check user record: `email_verified` should be 1

## Support

- **Stytch Documentation:** https://stytch.com/docs
- **Stytch Dashboard:** https://stytch.com/dashboard
- **Application Logs:** Check `logs/smarthire.log`

## Future Enhancements

Possible future integrations:

- SMS-based authentication
- Magic links (passwordless login)
- Social login (Google, GitHub, etc.)
- Email verification reminders
- Re-verification for dormant accounts
- Webhook integration for user events
