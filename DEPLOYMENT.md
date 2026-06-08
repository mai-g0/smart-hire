# SmartHire — Production Deployment Guide

## 📋 Pre-Deployment Checklist

### 1. Environment Setup
```bash
# Create .env file (copy from .env.example)
cp .env.example .env

# Edit .env with production values:
# - Change SECRET_KEY to a long random string
# - Set FLASK_ENV=production
# - Add real Paystack keys from dashboard.paystack.com
# - Set APP_BASE_URL to your actual domain
# - Configure admin credentials
```

### 2. Database Migration
```bash
# Initialize database with all tables
python database/db_init.py

# This creates:
# - users (with admin roles)
# - cvs, jobs, applications
# - payments, subscriptions
# - ai_test_log, audit_log, settings
# - Default superadmin account
```

### 3. Dependencies
```bash
# Install all requirements
pip install -r requirements.txt --break-system-packages

# Or use virtual environment (recommended for production)
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

## 🚀 Deployment Options

### Option A: Gunicorn (Linux/Mac Production Server)
```bash
# Install gunicorn
pip install gunicorn

# Run with 4 workers
gunicorn --bind 0.0.0.0:5000 --workers 4 app:app

# Or with systemd service (create /etc/systemd/system/smarthire.service):
[Unit]
Description=SmartHire Flask App
After=network.target

[Service]
User=www-data
WorkingDirectory=/var/www/smarthire
Environment="PATH=/var/www/smarthire/venv/bin"
ExecStart=/var/www/smarthire/venv/bin/gunicorn --bind 0.0.0.0:5000 --workers 4 app:app

[Install]
WantedBy=multi-user.target

# Enable and start:
sudo systemctl enable smarthire
sudo systemctl start smarthire
```

### Option B: Nginx Reverse Proxy
```nginx
# /etc/nginx/sites-available/smarthire
server {
    listen 80;
    server_name yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /static {
        alias /var/www/smarthire/static;
        expires 30d;
    }
}

# Enable site:
sudo ln -s /etc/nginx/sites-available/smarthire /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### Option C: Docker (Recommended)
```dockerfile
# Dockerfile (create this in project root)
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "app:app"]
```

```yaml
# docker-compose.yml
version: '3.8'
services:
  web:
    build: .
    ports:
      - "5000:5000"
    volumes:
      - ./database:/app/database
      - ./uploads:/app/uploads
      - ./logs:/app/logs
    env_file:
      - .env
    restart: unless-stopped
```

```bash
# Deploy with Docker
docker-compose up -d
```

## 🔐 Security Hardening

### 1. Environment Variables
```bash
# Generate strong secret key:
python -c "import secrets; print(secrets.token_hex(32))"

# Never commit .env to version control
echo ".env" >> .gitignore
```

### 2. HTTPS/SSL Setup
```bash
# Install certbot (Let's Encrypt)
sudo apt install certbot python3-certbot-nginx

# Get SSL certificate
sudo certbot --nginx -d yourdomain.com

# Auto-renewal is configured by default
```

### 3. Firewall Configuration
```bash
# UFW (Ubuntu)
sudo ufw allow 22/tcp   # SSH
sudo ufw allow 80/tcp   # HTTP
sudo ufw allow 443/tcp  # HTTPS
sudo ufw enable

# Disable direct access to Flask port from outside
sudo ufw deny 5000/tcp
```

### 4. Database Security
```bash
# For SQLite, ensure proper permissions:
chmod 660 database/smarthire.db
chown www-data:www-data database/smarthire.db

# For production, consider PostgreSQL or MySQL:
# 1. Install database server
# 2. Create database and user
# 3. Update DATABASE_URL in .env
# 4. Migrate from SQLite if needed
```

## 💳 Paystack Configuration

### 1. Get API Keys
- Sign up at https://dashboard.paystack.com
- Go to Settings → API Keys & Webhooks
- Copy your **Secret Key** (starts with `sk_live_`)
- Copy your **Public Key** (starts with `pk_live_`)
- Add both to `.env`

### 2. Configure Webhooks
- In Paystack dashboard, go to Settings → Webhooks
- Add webhook URL: `https://yourdomain.com/payment/webhook`
- Copy the **Webhook Secret** to `.env` as `PAYSTACK_WEBHOOK_SECRET`
- Select events to listen for:
  - ✅ charge.success
  - ✅ charge.failed
  - ✅ transfer.failed

### 3. Test M-Pesa
- M-Pesa is available in Kenya
- Test with Paystack test cards in development
- Use real numbers in production
- Format: +254712345678

## 🧪 Testing Before Go-Live

### 1. Run AI Tests
```bash
# Via admin panel: /admin/ai-monitor → "Run All Tests"
# Or programmatically:
python -c "from app import _run_ai_tests; print(_run_ai_tests())"
```

### 2. End-to-End Testing
```bash
# 1. Register as job seeker
# 2. Upload CV
# 3. Apply to job
# 4. Register as employer
# 5. Post job
# 6. View ranked candidates
# 7. Test payment flow (use Paystack test keys first!)
# 8. Login to admin panel (superadmin/Admin@1234!)
# 9. Verify all admin functions
```

### 3. Performance Testing
```bash
# Install locust
pip install locust

# Create locustfile.py:
from locust import HttpUser, task
class SmartHireUser(HttpUser):
    @task
    def index(self):
        self.client.get("/")

# Run load test:
locust -f locustfile.py --host=http://localhost:5000
```

## 📊 Monitoring & Logging

### 1. Log Files
```bash
# Logs are in logs/smarthire.log
# Rotate logs with logrotate:

# /etc/logrotate.d/smarthire
/var/www/smarthire/logs/*.log {
    daily
    rotate 14
    compress
    delaycompress
    missingok
    notifempty
}
```

### 2. Monitoring Tools (Optional)
- **Sentry**: Error tracking (`pip install sentry-sdk[flask]`)
- **NewRelic**: Performance monitoring
- **Uptime Robot**: Downtime alerts
- **Prometheus + Grafana**: Custom metrics

### 3. Database Backups
```bash
# Backup SQLite database daily
0 2 * * * cp /var/www/smarthire/database/smarthire.db /backups/smarthire_$(date +\%Y\%m\%d).db

# Keep only last 30 days
find /backups -name "smarthire_*.db" -mtime +30 -delete
```

## 🔧 Post-Deployment

### 1. Change Default Admin Password
```bash
# Login to /admin with superadmin/Admin@1234!
# Go to Settings → Add Admin → Create new superadmin
# Then delete or disable the default one
```

### 2. Configure Settings
- Site name, tagline, contact email
- Premium pricing (default: KES 999)
- Registration open/closed
- Maintenance mode toggle

### 3. Test Webhook Delivery
```bash
# Send test webhook from Paystack dashboard
# Check logs: tail -f logs/smarthire.log
# Verify signature validation works
```

## 🚨 Troubleshooting

### Common Issues

**1. "Module not found" errors**
```bash
# Ensure all deps installed
pip install -r requirements.txt --break-system-packages
```

**2. Database locked errors**
```bash
# SQLite doesn't handle high concurrency well
# Solution: Migrate to PostgreSQL for production
```

**3. NLTK download issues**
```bash
# Pre-download NLTK data:
python -c "import nltk; nltk.download('stopwords'); nltk.download('punkt')"
```

**4. Payment webhook not working**
```bash
# Check webhook URL is publicly accessible
# Verify PAYSTACK_WEBHOOK_SECRET is correct
# Test signature verification: see logs for "Webhook signature mismatch"
```

**5. AI tests failing**
```bash
# Check matcher.py can import scikit-learn
# Verify TF-IDF vectorizer initializes correctly
# Run individual tests from admin panel
```

## 📈 Scaling Considerations

### For High Traffic
1. **Use PostgreSQL/MySQL** instead of SQLite
2. **Add Redis** for caching and session storage
3. **Use Celery** for background tasks (email, AI processing)
4. **CDN** for static assets (CloudFlare, AWS CloudFront)
5. **Load Balancer** with multiple app instances
6. **Database Read Replicas** for queries

### Example Architecture
```
Internet → CloudFlare (CDN + DDoS)
  → Nginx (SSL + Load Balancer)
    → Gunicorn Instance 1 (app.py)
    → Gunicorn Instance 2 (app.py)
    → Gunicorn Instance 3 (app.py)
  → PostgreSQL (Primary + Replica)
  → Redis (Cache + Sessions)
  → Celery Workers (Background Jobs)
```

## 🎯 Performance Optimization

### 1. Enable Caching
```python
# Install Flask-Caching
pip install Flask-Caching

# In app.py:
from flask_caching import Cache
cache = Cache(app, config={'CACHE_TYPE': 'simple'})

@cache.cached(timeout=300)
def expensive_function():
    pass
```

### 2. Database Indexes
```sql
-- Add indexes for frequently queried columns
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_jobs_status ON jobs(status);
CREATE INDEX idx_applications_job ON applications(job_id);
CREATE INDEX idx_payments_user ON payments(user_id);
```

### 3. Static File Compression
```nginx
# In nginx.conf
gzip on;
gzip_types text/css application/javascript application/json;
gzip_min_length 1000;
```

## 📞 Support & Maintenance

### Regular Tasks
- **Daily**: Check error logs
- **Weekly**: Review AI test results
- **Monthly**: Database backups verification
- **Quarterly**: Security updates (`pip list --outdated`)

### Updating Code
```bash
git pull origin main
pip install -r requirements.txt --upgrade
python database/db_init.py  # Run migrations (safe, uses IF NOT EXISTS)
sudo systemctl restart smarthire
```

---

## 🎉 You're Ready!

Your SmartHire platform is production-ready with:
- ✅ Complete admin panel
- ✅ Paystack payment integration (M-Pesa + Cards)
- ✅ AI model monitoring & testing
- ✅ Security hardening
- ✅ Audit logging
- ✅ Role-based access control
- ✅ Modern, calm UI design

**Default Login:**
- Admin: http://yourdomain.com/admin
- Username: `superadmin`
- Password: `Admin@1234!` (CHANGE THIS IMMEDIATELY!)

**Support:** For issues, check logs/smarthire.log first, then review this guide.
