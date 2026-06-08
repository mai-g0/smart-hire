# SmartHire Stytch Integration — Architecture & Data Flow

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         CLIENT BROWSER                           │
│                    (User Registration/Login)                     │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ↓
        ┌──────────────────────────────────────┐
        │      Flask Web Application            │
        │                                       │
        │  ├─ /register (POST)                 │
        │  ├─ /verify-email (GET/POST)         │
        │  ├─ /resend-verification-code (POST) │
        │  ├─ /login (POST)                    │
        │  └─ /logout (GET)                    │
        │                                       │
        │  + Authentication Middleware         │
        │  + Session Management                │
        │  + Audit Logging                     │
        └──────┬─────────────────┬─────────────┘
               │                 │
               ↓                 ↓
    ┌──────────────────┐  ┌──────────────────┐
    │  stytch_service  │  │  SQLite Database │
    │      (Wrapper)   │  │  (User Storage)  │
    │                  │  │                  │
    │ ├─ send_OTP()    │  │ ├─ users table   │
    │ ├─ verify_OTP()  │  │ ├─ sessions      │
    │ ├─ resend_OTP()  │  │ ├─ audit logs    │
    │ └─ manage_user() │  │ └─ subscriptions │
    └─────────┬────────┘  └──────────────────┘
              │
              ↓
    ┌─────────────────────────────────────┐
    │  Stytch Python SDK                  │
    │  (Official Authentication Library)  │
    └─────────────┬───────────────────────┘
                  │
                  ↓
    ┌─────────────────────────────────────┐
    │  Stytch API (Cloud)                 │
    │  https://api.stytch.com             │
    │                                     │
    │  ├─ Email OTP Service              │
    │  ├─ User Management                │
    │  ├─ Code Verification              │
    │  └─ Session Management             │
    └─────────────┬───────────────────────┘
                  │
                  ↓
    ┌─────────────────────────────────────┐
    │  Email Service                      │
    │  (SMTP/Email Infrastructure)        │
    └─────────────────────────────────────┘
```

## Data Flow Diagrams

### 1. Registration Flow (Detailed)

```
User
  │
  ├─→ Browser: GET /register
  │   ↓
  │   HTML Form displayed
  │
  ├─→ Browser: POST /register
  │   │
  │   ├─ full_name, username, email, password, role
  │   │
  │   ↓
  │   Flask validates input
  │   ├─ Check all fields present
  │   ├─ Check password >= 6 chars
  │   ├─ Check role in (jobseeker, employer)
  │   │
  │   ├─ If validation fails → Flash error, redirect /register
  │   │
  │   ├─ Hash password with werkzeug
  │   │
  │   ├─ Save to SQLite:
  │   │  INSERT INTO users(
  │   │    username, email, password, role, full_name,
  │   │    email_verified  ← Default: 0
  │   │  )
  │   │
  │   ├─ Call stytch_service.send_signup_email_otp(email)
  │   │  │
  │   │  ├─→ Stytch SDK → Stytch API
  │   │  │
  │   │  ├─→ Stytch generates 6-digit code
  │   │  │
  │   │  ├─→ Stytch sends email (async)
  │   │  │   │
  │   │  │   └─→ User receives email: "Your verification code: 123456"
  │   │  │
  │   │  └─ Returns: email_id, success flag
  │   │
  │   ├─ Store pending verification in session:
  │   │  session['pending_email_verification'] = {
  │   │    'user_id': 123,
  │   │    'email': 'user@example.com',
  │   │    'username': 'johndoe',
  │   │    'full_name': 'John Doe',
  │   │    'role': 'jobseeker'
  │   │  }
  │   │
  │   └─→ Redirect to /verify-email
  │
  ├─→ Browser: GET /verify-email
  │   │
  │   ├─ Display form:
  │   │  - Input field for 6-digit code
  │   │  - Email address shown
  │   │  - Resend button
  │   │  - Back link
  │   │
  │   └─ User checks email → finds code
  │
  ├─→ Browser: POST /verify-email
  │   │
  │   ├─ User enters: verification_code = "123456"
  │   │
  │   ├─ Flask calls: stytch_service.verify_email_otp(email, code)
  │   │  │
  │   │  ├─→ Stytch SDK → Stytch API
  │   │  │
  │   │  ├─→ Stytch verifies:
  │   │  │  ├─ Code matches email
  │   │  │  ├─ Code not expired (>10 min)
  │   │  │  └─ Code not already used
  │   │  │
  │   │  └─ Returns: success flag, Stytch user_id
  │   │
  │   ├─ If failed → Flash error, stay on /verify-email
  │   │
  │   ├─ If success:
  │   │  │
  │   │  ├─ Update database:
  │   │  │  UPDATE users SET
  │   │  │    email_verified = 1,
  │   │  │    stytch_user_id = 'user_abc123'
  │   │  │  WHERE id = 123
  │   │  │
  │   │  ├─ Log audit event: 'email_verified'
  │   │  │
  │   │  ├─ Clear session['pending_email_verification']
  │   │  │
  │   │  └─→ Redirect to /login with success flash
  │
  ├─→ Browser: GET /login
  │   │
  │   ├─ Display login form
  │   │ ├─ Username input
  │   │ └─ Password input
  │   │
  │   └─ User enters credentials
  │
  └─→ Browser: POST /login
      │
      ├─ User submits: username, password
      │
      ├─ Flask queries database:
      │  SELECT * FROM users WHERE username = 'johndoe'
      │
      ├─ Check password matches hash
      │
      ├─ Check email_verified = 1 ✅
      │  (If not verified → Flash error, redirect /verify-email)
      │
      ├─ Create session:
      │  session['user_id'] = 123
      │  session['username'] = 'johndoe'
      │  session['role'] = 'jobseeker'
      │  session['full_name'] = 'John Doe'
      │
      ├─ Update last_login timestamp
      │
      ├─ Log audit event: 'login'
      │
      └─→ Redirect to /jobseeker_dashboard ✅
```

### 2. Login Flow (Verified Email)

```
User
  │
  ├─→ Browser: GET /login
  │   ↓
  │   HTML Form displayed
  │
  ├─→ Browser: POST /login
  │   │
  │   ├─ Retrieve: username, password
  │   │
  │   ├─ Query database:
  │   │  SELECT * FROM users WHERE username = ?
  │   │
  │   ├─ Validate password:
  │   │  check_password_hash(password_from_db, password_from_form)
  │   │
  │   ├─ Check user status = 'active'
  │   │  ├─ If suspended → Flash error, redirect /login
  │   │
  │   ├─ Check email_verified = 1  ← NEW CHECK
  │   │  ├─ If NOT verified:
  │   │  │  ├─ Store in session['pending_email_verification']
  │   │  │  └─→ Redirect to /verify-email
  │   │  │
  │   │  └─ If verified:
  │   │     ├─ Create session
  │   │     ├─ Update last_login
  │   │     ├─ Log audit: 'login'
  │   │     └─→ Redirect to dashboard ✅
```

### 3. Resend Verification Code

```
User (already on /verify-email)
  │
  ├─→ Click "Resend Code" button
  │   │
  │   ├─ AJAX POST to /resend-verification-code
  │   │
  │   ├─ Flask retrieves pending email from session
  │   │
  │   ├─ Calls: stytch_service.resend_signup_email_otp(email)
  │   │  │
  │   │  ├─→ Stytch generates NEW 6-digit code
  │   │  │
  │   │  ├─→ Stytch sends NEW email
  │   │  │   └─→ User receives: "Your new verification code: 654321"
  │   │  │
  │   │  └─ Returns: success flag, email_id
  │   │
  │   ├─ Browser shows:
  │   │  ✓ Code resent successfully!
  │   │  Try again in 60s
  │   │
  │   └─ User checks email → finds NEW code
  │
  └─→ Enter new code on /verify-email
      └─→ Submit as normal verification flow
```

## Database Schema

```sql
-- Users Table
CREATE TABLE users (
    id                INTEGER PRIMARY KEY,
    username          TEXT UNIQUE NOT NULL,
    email             TEXT UNIQUE NOT NULL,
    password          TEXT NOT NULL,  -- Hashed with werkzeug
    role              TEXT DEFAULT 'jobseeker',
    
    -- NEW STYTCH FIELDS
    email_verified    BOOLEAN DEFAULT 0,  -- 0=unverified, 1=verified
    stytch_user_id    TEXT,               -- Stytch user ID
    
    admin_role        TEXT,
    full_name         TEXT,
    phone             TEXT,
    status            TEXT DEFAULT 'active',
    last_login        TIMESTAMP,
    created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Other existing tables: cvs, jobs, applications, payments, subscriptions
-- (unchanged)
```

## API Interactions

### Stytch API Call 1: Send OTP

```
POST /api/v1/email/send_signup_email
Host: api.stytch.com

Headers:
  Authorization: Bearer <PROJECT_ID>
  Content-Type: application/json

Body:
{
  "email": "user@example.com",
  "attributes": {
    "preferred_language": "en",
    "email_address": "user@example.com"
  }
}

Response:
{
  "request_id": "req_...",
  "email_id": "email_...",
  "email_address": "user@example.com"
}
```

### Stytch API Call 2: Verify OTP

```
POST /api/v1/email/authenticate
Host: api.stytch.com

Headers:
  Authorization: Bearer <PROJECT_ID>
  Content-Type: application/json

Body:
{
  "email": "user@example.com",
  "code": "123456"
}

Response:
{
  "request_id": "req_...",
  "user_id": "user_abc123...",
  "user": {
    "user_id": "user_abc123...",
    "created_at": "2026-02-20T10:30:00Z",
    "emails": [
      {
        "email": "user@example.com",
        "verified": true
      }
    ]
  },
  "session_token": "ST..."
}
```

## State Transitions

```
User State Machine:

                    UNREGISTERED
                         │
                         ├─→ POST /register
                         │
                         ↓
                   REGISTERED
                   (email_verified = 0)
                         │
                         ├─→ Cannot login
                         ├─→ GET /verify-email (form)
                         ├─→ POST /verify-email (with code)
                         │
                         ├─ Wrong code? → Stay in REGISTERED
                         │
                         ├─ Correct code? → Mark email_verified = 1
                         │
                         ↓
              EMAIL_VERIFIED
              (email_verified = 1)
                         │
                         ├─→ Can login ✅
                         ├─→ Creates session
                         ├─→ Access dashboard
                         │
                         ├─→ POST /logout
                         │
                         ↓
                    LOGGED_OUT
                 (still email_verified = 1)
                         │
                         └─→ Can login again ✅
```

## Error Flows

```
REGISTRATION ERROR
  ├─ Invalid input → Flash error → Redirect /register
  ├─ Duplicate email → Flash error → Redirect /register
  ├─ Stytch API down → Flash error → Redirect /register
  └─ Database error → Flash error → Redirect /register

VERIFICATION ERROR
  ├─ Wrong code → Flash error → Reload /verify-email
  ├─ Expired code → Flash error → Reload /verify-email
  ├─ Network error → Flash error → Reload /verify-email
  └─ DB update fail → Flash error → Reload /verify-email

LOGIN ERROR
  ├─ Wrong password → Flash error → Redirect /login
  ├─ Suspended account → Flash error → Redirect /login
  ├─ Email unverified → Flash info → Redirect /verify-email
  └─ Account not found → Flash error → Redirect /login
```

## Session Management

```
Session Timeline:

1. User registers
   └─ session['pending_email_verification'] = {...}

2. User verifies email
   └─ session['pending_email_verification'] = None

3. User logs in
   ├─ session['user_id'] = 123
   ├─ session['username'] = 'johndoe'
   ├─ session['role'] = 'jobseeker'
   ├─ session['full_name'] = 'John Doe'
   └─ session['admin_role'] = None

4. User logs out
   └─ session.clear()

5. Session timeout (inactive)
   └─ session expires
```

## Security Flow

```
Password Security:
  Plain password → werkzeug.generate_password_hash() → Stored hash
  Login password → werkzeug.check_password_hash() → Compare

OTP Security:
  Stytch generates → Stytch sends via email → User enters
  → Stytch verifies → Returns success/failure
  (OTP never stored in our database)

Session Security:
  ├─ SESSION_COOKIE_HTTPONLY = True  (No JS access)
  ├─ SESSION_COOKIE_SAMESITE = 'Lax' (CSRF protection)
  ├─ SESSION_COOKIE_SECURE = True    (HTTPS only)
  └─ Timeout after inactivity
```

## Performance Metrics

```
Expected Response Times:

Registration (without email wait):
  Form display: <100ms
  Form submit + validation: <50ms
  User creation + Stytch call: 500-1000ms
  Total: ~1.5 seconds

Email OTP Arrival:
  Test environment: 1-2 minutes
  Live environment: <1 minute

Verification Submit:
  Form submit + validation: <50ms
  Stytch API call: 500-1000ms
  Database update: <50ms
  Total: ~1.5 seconds

Login:
  Form submit + password check: <100ms
  Database query + verification check: <50ms
  Session creation: <50ms
  Total: <200ms
```

---

This architecture provides:
- ✅ Secure email verification
- ✅ Clean separation of concerns
- ✅ Reliable user authentication
- ✅ Enterprise-grade security
- ✅ Audit logging
- ✅ Error handling
