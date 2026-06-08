"""
SmartHire — Production Flask Application  |  python app.py
"""
import os, sys, json, hashlib, hmac, logging, time, re
from datetime import datetime, timedelta
from functools import wraps
from logging.handlers import RotatingFileHandler

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR,'models'))
sys.path.insert(0, os.path.join(BASE_DIR,'database'))

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BASE_DIR,'.env'))
except ImportError:
    pass

from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, jsonify, abort)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import requests as http_req

from matcher     import JobMatcher
from cv_extractor import extract_text_from_file
from db_init     import init_database, seed_defaults, get_db_connection

# ── Config ────────────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY','dev-secret-CHANGE-IN-PROD')
app.config.update(
    ENV                   = os.getenv('FLASK_ENV','development'),
    DEBUG                 = os.getenv('FLASK_ENV','development') == 'development',
    UPLOAD_FOLDER         = os.path.join(BASE_DIR,'uploads'),
    MAX_CONTENT_LENGTH    = 16*1024*1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
)
PAYSTACK_SECRET = os.getenv('PAYSTACK_SECRET_KEY','')
PAYSTACK_PUBLIC = os.getenv('PAYSTACK_PUBLIC_KEY','')
APP_BASE_URL    = os.getenv('APP_BASE_URL','http://127.0.0.1:5000')
ALLOWED_EXT     = {'pdf','txt'}

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(os.path.join(BASE_DIR,'logs'), exist_ok=True)

# ── Logging ───────────────────────────────────────────────────────────────────
_fh = RotatingFileHandler(os.path.join(BASE_DIR,'logs','smarthire.log'),
                          maxBytes=5*1024*1024, backupCount=3)
_fh.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(name)s: %(message)s'))
logging.basicConfig(level=logging.INFO, handlers=[_fh, logging.StreamHandler()])
logger = logging.getLogger('smarthire')

# ── Bootstrap ─────────────────────────────────────────────────────────────────
init_database(); seed_defaults()
matcher = JobMatcher()

PLANS = {
    'free':       {'name':'Free',       'price':0,    'label':'Free'},
    'premium':    {'name':'Premium',    'price':999,  'label':'KES 999/mo'},
    'enterprise': {'name':'Enterprise', 'price':4999, 'label':'KES 4,999/mo'},
}

# ── Helpers ───────────────────────────────────────────────────────────────────
def allowed_file(fn):
    return '.' in fn and fn.rsplit('.',1)[1].lower() in ALLOWED_EXT

def clean(s, n=500):
    if not isinstance(s,str): return ''
    return re.sub(r'[<>"\']','',s).strip()[:n]

def audit(action, target=None):
    try:
        conn=get_db_connection()
        conn.execute("INSERT INTO audit_log(user_id,action,target,ip_address) VALUES(?,?,?,?)",
            (session.get('user_id'),action,target,
             request.headers.get('X-Forwarded-For',request.remote_addr)))
        conn.commit(); conn.close()
    except Exception as e: logger.warning(f"Audit fail: {e}")

def get_setting(k, default=''):
    try:
        conn=get_db_connection()
        r=conn.execute("SELECT value FROM settings WHERE key=?",(k,)).fetchone()
        conn.close(); return r['value'] if r else default
    except: return default

# ── Decorators ────────────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def d(*a,**kw):
        if not session.get('user_id'):
            flash('Please log in.','error'); return redirect(url_for('login'))
        return f(*a,**kw)
    return d

def role_required(*roles):
    def dec(f):
        @wraps(f)
        def d(*a,**kw):
            if session.get('role') not in roles:
                flash('Access denied.','error'); return redirect(url_for('index'))
            return f(*a,**kw)
        return d
    return dec

RANK={'moderator':1,'admin':2,'superadmin':3}
def admin_required(min_role='moderator'):
    def dec(f):
        @wraps(f)
        def d(*a,**kw):
            ar=session.get('admin_role')
            if not ar or RANK.get(ar,0)<RANK.get(min_role,1):
                flash('Admin access required.','error'); return redirect(url_for('admin_login'))
            return f(*a,**kw)
        return d
    return dec

# ── Security headers ──────────────────────────────────────────────────────────
@app.after_request
def sec_headers(r):
    r.headers['X-Content-Type-Options']='nosniff'
    r.headers['X-Frame-Options']='SAMEORIGIN'
    r.headers['X-XSS-Protection']='1; mode=block'
    return r

@app.context_processor
def globals():
    return {'site_name':get_setting('site_name','SmartHire'),
            'paystack_pub':PAYSTACK_PUBLIC}

# ═══════════════════════════════════════════════════════════════════════════════
# PUBLIC ROUTES
# ═══════════════════════════════════════════════════════════════════════════════
@app.route('/')
def index(): return render_template('index.html')

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        fn=clean(request.form.get('full_name',''),100)
        un=clean(request.form.get('username',''),50)
        em=clean(request.form.get('email',''),120)
        pw=request.form.get('password','')
        rl=request.form.get('role','')
        if not all([fn,un,em,pw,rl]):
            flash('All fields required.','error'); return redirect(url_for('register'))
        if rl not in('jobseeker','employer'):
            flash('Invalid role.','error'); return redirect(url_for('register'))
        if len(pw)<6:
            flash('Password ≥ 6 characters.','error'); return redirect(url_for('register'))
        try:
            conn=get_db_connection()
            conn.execute("INSERT INTO users(username,email,password,role,full_name) VALUES(?,?,?,?,?)",
                (un,em,generate_password_hash(pw),rl,fn))
            conn.commit(); conn.close()
            audit('register',f'user:{un}')
            flash('Account created! Please log in.','success')
            return redirect(url_for('login'))
        except:
            flash('Username or email already exists.','error')
            return redirect(url_for('register'))
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        un=clean(request.form.get('username',''),50)
        pw=request.form.get('password','')
        conn=get_db_connection()
        u=conn.execute("SELECT * FROM users WHERE username=?",(un,)).fetchone()
        conn.close()
        if u and check_password_hash(u['password'],pw):
            if u['status']!='active':
                flash('Account suspended. Contact support.','error')
                return redirect(url_for('login'))
            session.update({'user_id':u['id'],'username':u['username'],
                            'role':u['role'],'full_name':u['full_name'],
                            'admin_role':u['admin_role']})
            conn=get_db_connection()
            conn.execute("UPDATE users SET last_login=? WHERE id=?",
                (datetime.now().isoformat(),u['id']))
            conn.commit(); conn.close()
            audit('login')
            flash(f"Welcome back, {u['full_name']}!",'success')
            if u['admin_role']: return redirect(url_for('admin_dashboard'))
            return redirect(url_for('jobseeker_dashboard') if u['role']=='jobseeker'
                            else url_for('employer_dashboard'))
        flash('Incorrect credentials.','error')
        return redirect(url_for('login'))
    return render_template('login.html')

@app.route('/logout')
def logout():
    audit('logout'); session.clear()
    flash('Logged out.','success'); return redirect(url_for('index'))

@app.route('/pricing')
def pricing(): return render_template('pricing.html', plans=PLANS)

# ═══════════════════════════════════════════════════════════════════════════════
# JOB SEEKER
# ═══════════════════════════════════════════════════════════════════════════════
@app.route('/jobseeker/dashboard')
@login_required
@role_required('jobseeker')
def jobseeker_dashboard():
    uid=session['user_id']
    conn=get_db_connection()
    cv=conn.execute("SELECT * FROM cvs WHERE user_id=? ORDER BY uploaded_at DESC LIMIT 1",(uid,)).fetchone()
    recommended=[]
    if cv:
        jobs=conn.execute("SELECT * FROM jobs WHERE status='active'").fetchall()
        for job in jobs:
            score=matcher.calculate_match_score(cv['raw_text'],
                job['description']+' '+job['required_skills'])
            recommended.append({'id':job['id'],'title':job['title'],
                'description':job['description'],'location':job['location'] or '',
                'job_type':job['job_type'] or '','salary_range':job['salary_range'] or '',
                'score':score})
        recommended.sort(key=lambda x:x['score'],reverse=True)
    sub=conn.execute("SELECT * FROM subscriptions WHERE user_id=?",(uid,)).fetchone()
    conn.close()
    return render_template('jobseeker_dashboard.html',cv=cv,jobs=recommended[:10],subscription=sub)

@app.route('/jobseeker/upload-cv', methods=['GET','POST'])
@login_required
@role_required('jobseeker')
def upload_cv():
    if request.method=='POST':
        f=request.files.get('cv_file')
        if not f or f.filename=='':
            flash('Select a file.','error'); return redirect(url_for('upload_cv'))
        if not allowed_file(f.filename):
            flash('Only PDF/TXT accepted.','error'); return redirect(url_for('upload_cv'))
        fn=secure_filename(f.filename)
        udir=os.path.join(app.config['UPLOAD_FOLDER'],str(session['user_id']))
        os.makedirs(udir,exist_ok=True)
        fp=os.path.join(udir,fn); f.save(fp)
        try:
            txt=extract_text_from_file(fp)
            skills=', '.join(matcher.extract_skills(txt))
            conn=get_db_connection()
            conn.execute("INSERT INTO cvs(user_id,filename,raw_text,extracted_skills) VALUES(?,?,?,?)",
                (session['user_id'],fn,txt,skills))
            conn.commit(); conn.close()
            flash('CV uploaded and analysed!','success')
            return redirect(url_for('view_cv'))
        except Exception as e:
            flash(f'Could not process: {e}','error')
            return redirect(url_for('upload_cv'))
    return render_template('upload_cv.html')

@app.route('/jobseeker/view-cv')
@login_required
@role_required('jobseeker')
def view_cv():
    conn=get_db_connection()
    cv=conn.execute("SELECT * FROM cvs WHERE user_id=? ORDER BY uploaded_at DESC LIMIT 1",
        (session['user_id'],)).fetchone()
    conn.close(); return render_template('view_cv.html',cv=cv)

@app.route('/jobseeker/apply/<int:job_id>')
@login_required
@role_required('jobseeker')
def apply_job(job_id):
    uid=session['user_id']
    conn=get_db_connection()
    cv=conn.execute("SELECT * FROM cvs WHERE user_id=? ORDER BY uploaded_at DESC LIMIT 1",(uid,)).fetchone()
    job=conn.execute("SELECT * FROM jobs WHERE id=?",(job_id,)).fetchone()
    if not cv: flash('Upload CV first.','error'); conn.close(); return redirect(url_for('upload_cv'))
    if not job: flash('Job not found.','error'); conn.close(); return redirect(url_for('jobseeker_dashboard'))
    existing=conn.execute("SELECT id FROM applications WHERE job_id=? AND jobseeker_id=?",(job_id,uid)).fetchone()
    if existing: flash('Already applied.','info'); conn.close(); return redirect(url_for('jobseeker_dashboard'))
    score=matcher.calculate_match_score(cv['raw_text'],job['description']+' '+job['required_skills'])
    conn.execute("INSERT INTO applications(job_id,jobseeker_id,cv_id,match_score) VALUES(?,?,?,?)",
        (job_id,uid,cv['id'],score))
    conn.commit(); conn.close()
    flash(f'Applied! Match score: {score}%','success')
    return redirect(url_for('jobseeker_dashboard'))

@app.route('/payment/history')
@login_required
def payment_history():
    conn=get_db_connection()
    pays=conn.execute("SELECT * FROM payments WHERE user_id=? ORDER BY created_at DESC",(session['user_id'],)).fetchall()
    sub=conn.execute("SELECT * FROM subscriptions WHERE user_id=?",(session['user_id'],)).fetchone()
    conn.close()
    return render_template('payment_history.html',payments=pays,subscription=sub,plans=PLANS)

# ═══════════════════════════════════════════════════════════════════════════════
# EMPLOYER
# ═══════════════════════════════════════════════════════════════════════════════
@app.route('/employer/dashboard')
@login_required
@role_required('employer')
def employer_dashboard():
    conn=get_db_connection()
    jobs=conn.execute("SELECT * FROM jobs WHERE employer_id=? ORDER BY posted_at DESC",(session['user_id'],)).fetchall()
    jwc=[]
    for job in jobs:
        cnt=conn.execute("SELECT COUNT(*) FROM applications WHERE job_id=?",(job['id'],)).fetchone()[0]
        jwc.append({'job':job,'count':cnt})
    conn.close(); return render_template('employer_dashboard.html',jobs_with_count=jwc)

@app.route('/employer/post-job', methods=['GET','POST'])
@login_required
@role_required('employer')
def post_job():
    if request.method=='POST':
        t=clean(request.form.get('title',''),200)
        d=clean(request.form.get('description',''),5000)
        s=clean(request.form.get('required_skills',''),500)
        l=clean(request.form.get('location',''),100)
        sa=clean(request.form.get('salary_range',''),100)
        jt=clean(request.form.get('job_type',''),50)
        if not all([t,d,s]): flash('Title, description & skills required.','error'); return redirect(url_for('post_job'))
        conn=get_db_connection()
        conn.execute("INSERT INTO jobs(employer_id,title,description,required_skills,location,salary_range,job_type) VALUES(?,?,?,?,?,?,?)",
            (session['user_id'],t,d,s,l,sa,jt))
        conn.commit(); conn.close()
        audit('post_job',f'title:{t}')
        flash('Job posted!','success'); return redirect(url_for('employer_dashboard'))
    return render_template('post_job.html')

@app.route('/employer/candidates/<int:job_id>')
@login_required
@role_required('employer')
def view_candidates(job_id):
    conn=get_db_connection()
    job=conn.execute("SELECT * FROM jobs WHERE id=? AND employer_id=?",(job_id,session['user_id'])).fetchone()
    if not job: flash('Job not found.','error'); conn.close(); return redirect(url_for('employer_dashboard'))
    apps=conn.execute('''SELECT a.*,u.full_name,u.email,c.extracted_skills,c.filename
        FROM applications a JOIN users u ON a.jobseeker_id=u.id JOIN cvs c ON a.cv_id=c.id
        WHERE a.job_id=? ORDER BY a.match_score DESC''',(job_id,)).fetchall()
    conn.close(); return render_template('view_candidates.html',job=job,applications=apps)

# ═══════════════════════════════════════════════════════════════════════════════
# PAYMENTS (Paystack)
# ═══════════════════════════════════════════════════════════════════════════════
@app.route('/payment/initiate', methods=['POST'])
@login_required
def payment_initiate():
    plan=request.form.get('plan','premium')
    channel=request.form.get('channel','card')
    phone=clean(request.form.get('phone',''),20)
    email=clean(request.form.get('email', session.get('username','')+'@smarthire.co.ke'),120)
    if plan not in PLANS or PLANS[plan]['price']==0:
        flash('Invalid plan.','error'); return redirect(url_for('pricing'))
    amount_kes=PLANS[plan]['price']
    reference=f"SH-{session['user_id']}-{int(time.time())}"
    conn=get_db_connection()
    conn.execute("INSERT INTO payments(user_id,reference,amount,currency,channel,phone,plan,status) VALUES(?,?,?,?,?,?,?,?)",
        (session['user_id'],reference,amount_kes,'KES',channel,phone,plan,'pending'))
    conn.commit(); conn.close()
    if not PAYSTACK_SECRET:
        flash('Paystack not configured. Add PAYSTACK_SECRET_KEY to .env','error')
        return redirect(url_for('pricing'))
    headers={"Authorization":f"Bearer {PAYSTACK_SECRET}","Content-Type":"application/json"}
    payload={"email":email,"amount":amount_kes*100,"reference":reference,"currency":"KES",
             "callback_url":f"{APP_BASE_URL}/payment/callback",
             "metadata":{"user_id":session['user_id'],"plan":plan}}
    if channel=='mobile_money' and phone:
        payload["mobile_money"]={"phone":phone,"provider":"mpesa"}
        payload["channels"]=["mobile_money"]
    else:
        payload["channels"]=["card","bank_transfer","mobile_money"]
    try:
        resp=http_req.post("https://api.paystack.co/transaction/initialize",
                           headers=headers,json=payload,timeout=15).json()
        if resp.get('status'): return redirect(resp['data']['authorization_url'])
        flash(f"Payment init failed: {resp.get('message','Unknown')}","error")
    except Exception as e:
        logger.error(f"Paystack init: {e}"); flash('Payment service unavailable.','error')
    return redirect(url_for('pricing'))

@app.route('/payment/callback')
@login_required
def payment_callback():
    ref=request.args.get('reference','')
    if not ref or not PAYSTACK_SECRET:
        flash('Verification failed.','error'); return redirect(url_for('pricing'))
    try:
        headers={"Authorization":f"Bearer {PAYSTACK_SECRET}"}
        data=http_req.get(f"https://api.paystack.co/transaction/verify/{ref}",
                          headers=headers,timeout=15).json()
        conn=get_db_connection()
        if data.get('status') and data['data']['status']=='success':
            paid_at=datetime.now().isoformat()
            conn.execute("UPDATE payments SET status='success',paystack_ref=?,paid_at=? WHERE reference=?",
                (data['data'].get('reference'),paid_at,ref))
            pr=conn.execute("SELECT * FROM payments WHERE reference=?",(ref,)).fetchone()
            if pr:
                exp=(datetime.now()+timedelta(days=30)).isoformat()
                conn.execute("""INSERT INTO subscriptions(user_id,plan,starts_at,expires_at,payment_id,status)
                    VALUES(?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET
                    plan=excluded.plan,starts_at=excluded.starts_at,expires_at=excluded.expires_at,
                    payment_id=excluded.payment_id,status='active'""",
                    (pr['user_id'],pr['plan'],paid_at,exp,pr['id'],'active'))
            conn.commit(); conn.close()
            audit('payment_success',f'ref:{ref}')
            flash('Payment successful! Your plan is active.','success')
            return redirect(url_for('payment_receipt',reference=ref))
        else:
            conn.execute("UPDATE payments SET status='failed' WHERE reference=?",(ref,))
            conn.commit(); conn.close()
            flash('Payment unsuccessful. Try again.','error')
    except Exception as e:
        logger.error(f"Callback error: {e}"); flash('Could not verify payment.','error')
    return redirect(url_for('pricing'))

@app.route('/payment/webhook', methods=['POST'])
def payment_webhook():
    sig=request.headers.get('x-paystack-signature','')
    body=request.get_data()
    expected=hmac.new(PAYSTACK_SECRET.encode(),body,hashlib.sha512).hexdigest()
    if sig!=expected: return jsonify({'status':'invalid'}),400
    try:
        ev=json.loads(body); etype=ev.get('event',''); ref=ev.get('data',{}).get('reference','')
        conn=get_db_connection()
        if etype=='charge.success':
            conn.execute("UPDATE payments SET status='success',paid_at=? WHERE reference=?",
                (datetime.now().isoformat(),ref))
        elif 'failed' in etype:
            conn.execute("UPDATE payments SET status='failed' WHERE reference=?",(ref,))
        conn.commit(); conn.close()
        logger.info(f"Webhook: {etype}/{ref}")
    except Exception as e:
        logger.error(f"Webhook error: {e}"); return jsonify({'status':'error'}),500
    return jsonify({'status':'ok'}),200

@app.route('/payment/receipt/<reference>')
@login_required
def payment_receipt(reference):
    conn=get_db_connection()
    pay=conn.execute(
        "SELECT p.*,u.full_name,u.email FROM payments p JOIN users u ON p.user_id=u.id WHERE p.reference=? AND p.user_id=?",
        (reference,session['user_id'])).fetchone()
    conn.close()
    if not pay: abort(404)
    return render_template('payment_receipt.html',payment=pay,plans=PLANS)

# ═══════════════════════════════════════════════════════════════════════════════
# ADMIN — Auth
# ═══════════════════════════════════════════════════════════════════════════════
@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if session.get('admin_role'): return redirect(url_for('admin_dashboard'))
    if request.method=='POST':
        un=clean(request.form.get('username',''),50)
        pw=request.form.get('password','')
        conn=get_db_connection()
        u=conn.execute("SELECT * FROM users WHERE username=? AND admin_role IS NOT NULL",(un,)).fetchone()
        conn.close()
        if u and check_password_hash(u['password'],pw):
            session.update({'user_id':u['id'],'username':u['username'],'role':u['role'],
                            'full_name':u['full_name'],'admin_role':u['admin_role']})
            audit('admin_login'); return redirect(url_for('admin_dashboard'))
        flash('Invalid admin credentials.','error')
    return render_template('admin/login.html')

# ═══════════════════════════════════════════════════════════════════════════════
# ADMIN — Dashboard
# ═══════════════════════════════════════════════════════════════════════════════
@app.route('/admin')
@admin_required('moderator')
def admin_dashboard():
    conn=get_db_connection()
    stats={
        'users':       conn.execute("SELECT COUNT(*) FROM users WHERE admin_role IS NULL").fetchone()[0],
        'jobs':        conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0],
        'applications':conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0],
        'revenue':     conn.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE status='success'").fetchone()[0],
        'active_subs': conn.execute("SELECT COUNT(*) FROM subscriptions WHERE status='active'").fetchone()[0],
    }
    sc=[]; rc=[]
    for i in range(6,-1,-1):
        d=(datetime.now()-timedelta(days=i)).strftime('%Y-%m-%d')
        sc.append({'date':d,'count':conn.execute("SELECT COUNT(*) FROM users WHERE date(created_at)=?",(d,)).fetchone()[0]})
        rc.append({'date':d,'amount':conn.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE status='success' AND date(created_at)=?",(d,)).fetchone()[0]})
    ru=conn.execute("SELECT * FROM users WHERE admin_role IS NULL ORDER BY created_at DESC LIMIT 8").fetchall()
    rp=conn.execute("SELECT p.*,u.full_name FROM payments p JOIN users u ON p.user_id=u.id ORDER BY p.created_at DESC LIMIT 8").fetchall()
    lat=conn.execute("SELECT * FROM ai_test_log ORDER BY created_at DESC LIMIT 1").fetchone()
    ai_stats=conn.execute("SELECT status,COUNT(*) cnt FROM ai_test_log GROUP BY status").fetchall()
    conn.close()
    return render_template('admin/dashboard.html',stats=stats,
        signups_chart=json.dumps(sc),revenue_chart=json.dumps(rc),
        recent_users=ru,recent_pays=rp,last_ai_test=lat,
        ai_stats=json.dumps([dict(r) for r in ai_stats]))

# ═══════════════════════════════════════════════════════════════════════════════
# ADMIN — Users
# ═══════════════════════════════════════════════════════════════════════════════
@app.route('/admin/users')
@admin_required('moderator')
def admin_users():
    q=request.args.get('q',''); rf=request.args.get('role',''); sf=request.args.get('status','')
    sql="SELECT * FROM users WHERE admin_role IS NULL"; p=[]
    if q:
        sql+=" AND (username LIKE ? OR email LIKE ? OR full_name LIKE ?)"
        p+=[f'%{q}%',f'%{q}%',f'%{q}%']
    if rf: sql+=" AND role=?"; p.append(rf)
    if sf: sql+=" AND status=?"; p.append(sf)
    sql+=" ORDER BY created_at DESC"
    conn=get_db_connection(); users=conn.execute(sql,p).fetchall(); conn.close()
    return render_template('admin/users.html',users=users,search=q,role_f=rf,status_f=sf)

@app.route('/admin/users/<int:uid>', methods=['GET','POST'])
@admin_required('admin')
def admin_user_edit(uid):
    conn=get_db_connection()
    user=conn.execute("SELECT * FROM users WHERE id=?",(uid,)).fetchone()
    if not user: conn.close(); abort(404)
    if request.method=='POST':
        action=request.form.get('action','')
        if action=='update':
            conn.execute("UPDATE users SET full_name=?,status=?,phone=? WHERE id=?",
                (clean(request.form.get('full_name',''),100),
                 request.form.get('status','active'),
                 clean(request.form.get('phone',''),20),uid))
            conn.commit(); audit('user_update',f'uid:{uid}'); flash('User updated.','success')
        elif action=='reset_password':
            np=request.form.get('new_password','')
            if len(np)>=6:
                conn.execute("UPDATE users SET password=? WHERE id=?",(generate_password_hash(np),uid))
                conn.commit(); audit('pw_reset',f'uid:{uid}'); flash('Password reset.','success')
            else: flash('Password too short.','error')
        elif action=='delete' and session.get('admin_role')=='superadmin':
            conn.execute("DELETE FROM users WHERE id=?",(uid,)); conn.commit()
            audit('user_delete',f'uid:{uid}'); conn.close()
            flash('User deleted.','success'); return redirect(url_for('admin_users'))
        conn.close(); return redirect(url_for('admin_user_edit',uid=uid))
    cvs=conn.execute("SELECT * FROM cvs WHERE user_id=? ORDER BY uploaded_at DESC",(uid,)).fetchall()
    apps=conn.execute("SELECT a.*,j.title FROM applications a JOIN jobs j ON a.job_id=j.id WHERE a.jobseeker_id=? ORDER BY a.applied_at DESC",(uid,)).fetchall()
    pays=conn.execute("SELECT * FROM payments WHERE user_id=? ORDER BY created_at DESC",(uid,)).fetchall()
    conn.close()
    return render_template('admin/user_edit.html',user=user,cvs=cvs,apps=apps,pays=pays)

# ═══════════════════════════════════════════════════════════════════════════════
# ADMIN — Jobs
# ═══════════════════════════════════════════════════════════════════════════════
@app.route('/admin/jobs')
@admin_required('moderator')
def admin_jobs():
    q=request.args.get('q',''); sf=request.args.get('status','')
    sql="SELECT j.*,u.full_name employer_name FROM jobs j JOIN users u ON j.employer_id=u.id WHERE 1=1"; p=[]
    if q: sql+=" AND (j.title LIKE ? OR j.description LIKE ?)"; p+=[f'%{q}%',f'%{q}%']
    if sf: sql+=" AND j.status=?"; p.append(sf)
    sql+=" ORDER BY j.posted_at DESC"
    conn=get_db_connection(); jobs=conn.execute(sql,p).fetchall(); conn.close()
    return render_template('admin/jobs.html',jobs=jobs,search=q,status_f=sf)

@app.route('/admin/jobs/<int:jid>/toggle', methods=['POST'])
@admin_required('moderator')
def admin_job_toggle(jid):
    conn=get_db_connection()
    job=conn.execute("SELECT * FROM jobs WHERE id=?",(jid,)).fetchone()
    if job:
        ns='closed' if job['status']=='active' else 'active'
        conn.execute("UPDATE jobs SET status=? WHERE id=?",(ns,jid)); conn.commit()
        audit('job_toggle',f'job:{jid}:{ns}')
    conn.close(); return redirect(url_for('admin_jobs'))

@app.route('/admin/jobs/<int:jid>/delete', methods=['POST'])
@admin_required('admin')
def admin_job_delete(jid):
    conn=get_db_connection()
    conn.execute("DELETE FROM jobs WHERE id=?",(jid,)); conn.commit(); conn.close()
    audit('job_delete',f'job:{jid}'); flash('Job deleted.','success')
    return redirect(url_for('admin_jobs'))

# ═══════════════════════════════════════════════════════════════════════════════
# ADMIN — Payments
# ═══════════════════════════════════════════════════════════════════════════════
@app.route('/admin/payments')
@admin_required('admin')
def admin_payments():
    sf=request.args.get('status','')
    sql="SELECT p.*,u.full_name,u.email FROM payments p JOIN users u ON p.user_id=u.id WHERE 1=1"; p=[]
    if sf: sql+=" AND p.status=?"; p.append(sf)
    sql+=" ORDER BY p.created_at DESC"
    conn=get_db_connection()
    pays=conn.execute(sql,p).fetchall()
    totals=conn.execute("SELECT status,COUNT(*) cnt,COALESCE(SUM(amount),0) total FROM payments GROUP BY status").fetchall()
    conn.close()
    return render_template('admin/payments.html',payments=pays,totals=totals,status_f=sf)

# ═══════════════════════════════════════════════════════════════════════════════
# ADMIN — Settings
# ═══════════════════════════════════════════════════════════════════════════════
@app.route('/admin/settings', methods=['GET','POST'])
@admin_required('superadmin')
def admin_settings():
    conn=get_db_connection()
    if request.method=='POST':
        for k in['site_name','site_tagline','contact_email','maintenance_mode',
                  'registration_open','premium_price','currency']:
            v=clean(request.form.get(k,''),200)
            conn.execute("INSERT INTO settings(key,value,updated_at) VALUES(?,?,?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated_at=excluded.updated_at",
                (k,v,datetime.now().isoformat()))
        conn.commit(); audit('settings_update'); flash('Settings saved.','success')
    settings={r['key']:r['value'] for r in conn.execute("SELECT key,value FROM settings").fetchall()}
    admins=conn.execute("SELECT * FROM users WHERE admin_role IS NOT NULL ORDER BY created_at").fetchall()
    conn.close()
    return render_template('admin/settings.html',settings=settings,admins=admins)

@app.route('/admin/settings/add-admin', methods=['POST'])
@admin_required('superadmin')
def admin_add_admin():
    un=clean(request.form.get('username',''),50); em=clean(request.form.get('email',''),120)
    pw=request.form.get('password',''); ar=request.form.get('admin_role','moderator')
    fn=clean(request.form.get('full_name',''),100)
    if not all([un,em,pw,ar,fn]): flash('All fields required.','error'); return redirect(url_for('admin_settings'))
    try:
        conn=get_db_connection()
        conn.execute("INSERT INTO users(username,email,password,role,admin_role,full_name) VALUES(?,?,?,?,?,?)",
            (un,em,generate_password_hash(pw),'admin',ar,fn))
        conn.commit(); conn.close(); audit('admin_created',f'user:{un}')
        flash(f'Admin "{un}" created.','success')
    except: flash('Username/email exists.','error')
    return redirect(url_for('admin_settings'))

# ═══════════════════════════════════════════════════════════════════════════════
# ADMIN — AI Monitor
# ═══════════════════════════════════════════════════════════════════════════════
@app.route('/admin/ai-monitor')
@admin_required('moderator')
def admin_ai_monitor():
    conn=get_db_connection()
    tests=conn.execute("SELECT * FROM ai_test_log ORDER BY created_at DESC LIMIT 60").fetchall()
    stats=conn.execute("SELECT status,COUNT(*) cnt FROM ai_test_log GROUP BY status").fetchall()
    avg_score=conn.execute("SELECT AVG(score) FROM ai_test_log WHERE status='pass'").fetchone()[0]
    avg_ms=conn.execute("SELECT AVG(duration_ms) FROM ai_test_log").fetchone()[0]
    conn.close()
    return render_template('admin/ai_monitor.html',tests=tests,
        stats=json.dumps([dict(r) for r in stats]),
        avg_score=round(avg_score or 0,1),avg_ms=round(avg_ms or 0,1))

@app.route('/admin/ai-monitor/run', methods=['POST'])
@admin_required('moderator')
def admin_ai_run():
    results=_run_ai_tests(session.get('username','admin'))
    passed=sum(1 for r in results if r['status']=='pass')
    flash(f'AI tests complete: {passed}/{len(results)} passed.','success')
    return redirect(url_for('admin_ai_monitor'))

def _run_ai_tests(triggered_by='system'):
    TESTS=[
        {'name':'High match — Python/Django CV vs Python job','cv':'Python Django Flask PostgreSQL REST API Docker Git AWS','job':'Python Django PostgreSQL REST API Docker Git','min':60.0},
        {'name':'Low match — Java CV vs Python job','cv':'Java Spring Hibernate Oracle Maven JUnit enterprise','job':'Python Django PostgreSQL REST API Docker','max':40.0},
        {'name':'Skill extraction accuracy','cv':'Python React PostgreSQL Docker Kubernetes AWS Git','expected_skills':['Python','React','Postgresql','Docker','Kubernetes','Aws','Git']},
        {'name':'Candidate ranking order','candidates':[{'id':1,'name':'Alice','cv_text':'python django postgresql docker'},{'id':2,'name':'Bob','cv_text':'java spring oracle hibernate'},{'id':3,'name':'Carol','cv_text':'python flask mysql git'}],'job':'python django postgresql docker'},
        {'name':'Performance — 100 matches < 5 s','batch_size':100},
    ]
    results=[]; conn=get_db_connection()
    for t in TESTS:
        t0=time.time(); status='pass'; details=''; score=None
        try:
            if 'min' in t or 'max' in t:
                s=matcher.calculate_match_score(t['cv'],t['job']); score=round(s,2)
                if 'min' in t and s<t['min']: status='fail'; details=f"Score {s:.1f}% < min {t['min']}%"
                elif 'max' in t and s>t['max']: status='fail'; details=f"Score {s:.1f}% > max {t['max']}%"
                else: details=f"Score {s:.1f}% — OK"
            elif 'expected_skills' in t:
                ext=matcher.extract_skills(t['cv']); missing=[sk for sk in t['expected_skills'] if sk not in ext]
                score=round((1-len(missing)/len(t['expected_skills']))*100,1)
                if missing: status='fail'; details=f"Missing: {', '.join(missing)}"
                else: details=f"All {len(t['expected_skills'])} skills found"
            elif 'candidates' in t:
                ranked=matcher.rank_candidates(t['candidates'],t['job'])
                if ranked[0]['name']!='Alice': status='fail'; details=f"Wrong order: {[r['name'] for r in ranked]}"
                else: details=f"Correct: {[r['name'] for r in ranked]}"; score=ranked[0].get('score',0)
            elif 'batch_size' in t:
                cv='python django postgresql docker'; job='python django postgresql'
                for _ in range(t['batch_size']): matcher.calculate_match_score(cv,job)
                ms=(time.time()-t0)*1000
                if ms>5000: status='fail'; details=f"{t['batch_size']} matches took {ms:.0f}ms"
                else: details=f"{t['batch_size']} matches in {ms:.0f}ms"; score=round(ms/t['batch_size'],2)
        except Exception as e:
            status='error'; details=str(e); logger.error(f"AI test '{t['name']}': {e}")
        dur=round((time.time()-t0)*1000,2)
        results.append({'name':t['name'],'status':status,'score':score,'duration_ms':dur,'details':details})
        conn.execute("INSERT INTO ai_test_log(test_name,status,score,duration_ms,details,triggered_by) VALUES(?,?,?,?,?,?)",
            (t['name'],status,score,dur,details,triggered_by))
    conn.commit(); conn.close()
    return results

# ═══════════════════════════════════════════════════════════════════════════════
# ADMIN — Audit Log
# ═══════════════════════════════════════════════════════════════════════════════
@app.route('/admin/audit')
@admin_required('admin')
def admin_audit():
    conn=get_db_connection()
    logs=conn.execute("SELECT a.*,u.username FROM audit_log a LEFT JOIN users u ON a.user_id=u.id ORDER BY a.created_at DESC LIMIT 200").fetchall()
    conn.close(); return render_template('admin/audit.html',logs=logs)

# ═══════════════════════════════════════════════════════════════════════════════
# ERROR HANDLERS
# ═══════════════════════════════════════════════════════════════════════════════
@app.errorhandler(404)
def not_found(e): return render_template('404.html'),404
@app.errorhandler(500)
def server_error(e): logger.error(f"500: {e}"); return render_template('500.html'),500
@app.errorhandler(413)
def too_large(e): flash('File too large (max 16 MB).','error'); return redirect(request.referrer or url_for('index'))


# ═══════════════════════════════════════════════════════════════════════════════
# ENHANCED JOB BROWSING ROUTES (BrighterMonday-style)
# ═══════════════════════════════════════════════════════════════════════════════

@app.route('/jobs')
def browse_jobs():
    """Comprehensive job browse page with search & filters"""
    # Get all query parameters
    query       = request.args.get('q', '').strip()
    location    = request.args.get('location', '').strip()
    category    = request.args.get('category', '').strip()
    job_type    = request.args.get('job_type', '').strip()
    experience  = request.args.get('experience', '').strip()
    min_salary  = request.args.get('min_salary', '').strip()
    max_salary  = request.args.get('max_salary', '').strip()
    sort        = request.args.get('sort', 'date')
    
    conn = get_db_connection()
    
    # Base query
    sql = '''
        SELECT j.*, u.full_name as employer_name, c.name as company_name, c.id as company_id, c.logo_url as company_logo
        FROM jobs j
        LEFT JOIN users u ON j.employer_id = u.id
        LEFT JOIN companies c ON j.company_id = c.id
        WHERE j.status = 'active'
    '''
    params = []
    
    # Apply filters
    if query:
        sql += ' AND (j.title LIKE ? OR j.description LIKE ? OR j.required_skills LIKE ?)'
        params.extend([f'%{query}%', f'%{query}%', f'%{query}%'])
    
    if location:
        sql += ' AND j.location LIKE ?'
        params.append(f'%{location}%')
    
    if category:
        sql += ' AND j.category = ?'
        params.append(category)
    
    if job_type:
        sql += ' AND j.job_type = ?'
        params.append(job_type)
    
    if experience:
        sql += ' AND j.experience_level = ?'
        params.append(experience)
    
    if min_salary:
        sql += ' AND j.min_salary >= ?'
        params.append(float(min_salary))
    
    if max_salary:
        sql += ' AND j.max_salary <= ?'
        params.append(float(max_salary))
    
    # Sorting
    if sort == 'salary':
        sql += ' ORDER BY j.min_salary DESC NULLS LAST'
    elif sort == 'relevance':
        sql += ' ORDER BY j.is_featured DESC, j.posted_at DESC'
    else:  # date
        sql += ' ORDER BY j.is_featured DESC, j.posted_at DESC'
    
    jobs = conn.execute(sql, params).fetchall()
    
    # Get total job count
    total_jobs = conn.execute('SELECT COUNT(*) FROM jobs WHERE status="active"').fetchone()[0]
    
    # Get categories with counts
    categories = conn.execute('''
        SELECT c.*, COUNT(j.id) as count 
        FROM job_categories c
        LEFT JOIN jobs j ON j.category = c.slug AND j.status = 'active'
        GROUP BY c.id
        ORDER BY c.name
    ''').fetchall()
    
    conn.close()
    
    return render_template('browse_jobs.html',
        jobs=jobs,
        total_jobs=total_jobs,
        categories=categories,
        query=query,
        location=location,
        category=category,
        job_type=job_type,
        experience=experience,
        min_salary=min_salary,
        max_salary=max_salary,
    )


@app.route('/jobs/<int:job_id>')
def view_job(job_id):
    """Single job detail page"""
    conn = get_db_connection()
    
    # Increment view count
    conn.execute('UPDATE jobs SET view_count = view_count + 1 WHERE id = ?', (job_id,))
    conn.commit()
    
    job = conn.execute('''
        SELECT j.*, u.full_name as employer_name, c.name as company_name, c.id as company_id, c.logo_url as company_logo, c.description as company_desc
        FROM jobs j
        LEFT JOIN users u ON j.employer_id = u.id
        LEFT JOIN companies c ON j.company_id = c.id
        WHERE j.id = ?
    ''', (job_id,)).fetchone()
    
    if not job:
        abort(404)
    
    # Get similar jobs
    similar_jobs = conn.execute('''
        SELECT * FROM jobs 
        WHERE category = ? AND id != ? AND status = 'active'
        ORDER BY posted_at DESC LIMIT 5
    ''', (job['category'], job_id)).fetchall()
    
    # Check if user has saved this job
    is_saved = False
    if session.get('user_id'):
        is_saved = conn.execute(
            'SELECT 1 FROM saved_jobs WHERE user_id = ? AND job_id = ?',
            (session['user_id'], job_id)
        ).fetchone() is not None
    
    conn.close()
    
    return render_template('job_detail.html', job=job, similar_jobs=similar_jobs, is_saved=is_saved)


@app.route('/companies/<int:company_id>')
def view_company(company_id):
    """Company profile page showing all their jobs"""
    conn = get_db_connection()
    
    company = conn.execute('SELECT * FROM companies WHERE id = ?', (company_id,)).fetchone()
    if not company:
        abort(404)
    
    jobs = conn.execute('''
        SELECT * FROM jobs 
        WHERE company_id = ? AND status = 'active'
        ORDER BY posted_at DESC
    ''', (company_id,)).fetchall()
    
    # Check if user follows this company
    is_following = False
    if session.get('user_id'):
        is_following = conn.execute(
            'SELECT 1 FROM company_followers WHERE user_id = ? AND company_id = ?',
            (session['user_id'], company_id)
        ).fetchone() is not None
    
    conn.close()
    
    return render_template('company_profile.html', company=company, jobs=jobs, is_following=is_following)


@app.route('/api/save-job/<int:job_id>', methods=['POST'])
@login_required
@role_required('jobseeker')
def api_save_job(job_id):
    """Toggle save job (bookmark)"""
    conn = get_db_connection()
    
    existing = conn.execute(
        'SELECT id FROM saved_jobs WHERE user_id = ? AND job_id = ?',
        (session['user_id'], job_id)
    ).fetchone()
    
    if existing:
        # Unsave
        conn.execute('DELETE FROM saved_jobs WHERE user_id = ? AND job_id = ?',
                     (session['user_id'], job_id))
        saved = False
    else:
        # Save
        conn.execute('INSERT INTO saved_jobs (user_id, job_id) VALUES (?, ?)',
                     (session['user_id'], job_id))
        saved = True
    
    conn.commit()
    conn.close()
    
    return jsonify({'saved': saved})


@app.route('/api/follow-company/<int:company_id>', methods=['POST'])
@login_required
def api_follow_company(company_id):
    """Toggle follow company"""
    conn = get_db_connection()
    
    existing = conn.execute(
        'SELECT id FROM company_followers WHERE user_id = ? AND company_id = ?',
        (session['user_id'], company_id)
    ).fetchone()
    
    if existing:
        conn.execute('DELETE FROM company_followers WHERE user_id = ? AND company_id = ?',
                     (session['user_id'], company_id))
        following = False
    else:
        conn.execute('INSERT INTO company_followers (user_id, company_id) VALUES (?, ?)',
                     (session['user_id'], company_id))
        following = True
    
    conn.commit()
    conn.close()
    
    return jsonify({'following': following})


@app.route('/saved-jobs')
@login_required
@role_required('jobseeker')
def saved_jobs():
    """View all saved/bookmarked jobs"""
    conn = get_db_connection()
    
    jobs = conn.execute('''
        SELECT j.*, sj.saved_at, c.name as company_name, c.logo_url as company_logo
        FROM saved_jobs sj
        JOIN jobs j ON sj.job_id = j.id
        LEFT JOIN companies c ON j.company_id = c.id
        WHERE sj.user_id = ?
        ORDER BY sj.saved_at DESC
    ''', (session['user_id'],)).fetchall()
    
    conn.close()
    
    return render_template('saved_jobs.html', jobs=jobs)


@app.route('/categories/<slug>')
def browse_category(slug):
    """Browse jobs in a specific category"""
    return redirect(url_for('browse_jobs', category=slug))


@app.route('/categories')
def all_categories():
    """List all job categories"""
    conn = get_db_connection()
    
    categories = conn.execute('''
        SELECT c.*, COUNT(j.id) as count
        FROM job_categories c
        LEFT JOIN jobs j ON j.category = c.slug AND j.status = 'active'
        GROUP BY c.id
        ORDER BY c.name
    ''').fetchall()
    
    conn.close()
    
    return render_template('categories.html', categories=categories)


if __name__=='__main__':
    print("="*56)
    print("  SmartHire — AI Job Matching Platform")
    print("  Site:  http://127.0.0.1:5000")
    print("  Admin: http://127.0.0.1:5000/admin")
    print("  Creds: superadmin / Admin@1234!")
    print("="*56)
    app.run(debug=app.config['DEBUG'],host='0.0.0.0',port=5000)

