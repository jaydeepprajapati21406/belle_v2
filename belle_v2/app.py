from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, g, session
import sqlite3, os, hashlib
from datetime import datetime, date

app = Flask(__name__)
app.secret_key = 'belle_studio_secret_2026'
DB = os.path.join(os.path.dirname(__file__), 'beauty_parlour.db')

# ─── DB HELPERS ───
def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def close_db(e=None):
    db = g.pop('db', None)
    if db: db.close()

def query(sql, args=(), one=False):
    cur = get_db().execute(sql, args)
    rv = cur.fetchall()
    return (rv[0] if rv else None) if one else rv

def execute(sql, args=()):
    db = get_db()
    cur = db.execute(sql, args)
    db.commit()
    return cur.lastrowid

def hash_pw(pw): return hashlib.sha256(pw.encode()).hexdigest()

# ─── AUTH HELPERS ───
def owner_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('role') != 'owner':
            flash('Please login as Owner.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def customer_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('role') != 'customer':
            flash('Please login as Customer.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

# ─── INIT DB ───
def init_db():
    db = sqlite3.connect(DB)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL, role TEXT DEFAULT 'customer',
        phone TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS service (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, category TEXT, duration INTEGER, price REAL, description TEXT, is_active INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS staff (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, role TEXT, phone TEXT, email TEXT, rating REAL DEFAULT 5.0, is_available INTEGER DEFAULT 1, joined_date TEXT DEFAULT CURRENT_DATE);
    CREATE TABLE IF NOT EXISTS customer (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, name TEXT NOT NULL, phone TEXT, email TEXT, address TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS appointment (id INTEGER PRIMARY KEY AUTOINCREMENT, customer_id INTEGER, service_id INTEGER, staff_id INTEGER, appt_date TEXT NOT NULL, appt_time TEXT, status TEXT DEFAULT 'pending', amount REAL, notes TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(customer_id) REFERENCES customer(id), FOREIGN KEY(service_id) REFERENCES service(id), FOREIGN KEY(staff_id) REFERENCES staff(id));
    CREATE TABLE IF NOT EXISTS inventory (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, category TEXT, stock INTEGER DEFAULT 0, unit TEXT, min_stock INTEGER DEFAULT 5, cost_price REAL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS payment (id INTEGER PRIMARY KEY AUTOINCREMENT, appointment_id INTEGER, amount REAL, method TEXT, status TEXT DEFAULT 'pending', paid_at TEXT, FOREIGN KEY(appointment_id) REFERENCES appointment(id));
    CREATE TABLE IF NOT EXISTS review (id INTEGER PRIMARY KEY AUTOINCREMENT, customer_id INTEGER, service_id INTEGER, rating INTEGER, comment TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    """)
    db.commit()
    # Seed users
    if db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        db.execute("INSERT INTO users(name,email,password,role,phone) VALUES(?,?,?,?,?)",
            ("Owner Admin","owner@belle.com", hash_pw("owner123"), "owner","9999999999"))
        db.execute("INSERT INTO users(name,email,password,role,phone) VALUES(?,?,?,?,?)",
            ("Anjali Mehta","anjali@gmail.com", hash_pw("customer123"), "customer","9000000001"))
        db.execute("INSERT INTO users(name,email,password,role,phone) VALUES(?,?,?,?,?)",
            ("Sneha Roy","sneha@gmail.com", hash_pw("customer123"), "customer","9000000002"))
        db.commit()
    if db.execute("SELECT COUNT(*) FROM service").fetchone()[0] == 0:
        db.executemany("INSERT INTO service(name,category,duration,price,description) VALUES(?,?,?,?,?)", [
            ("Haircut & Styling","Hair",45,599,"Professional cut and style"),
            ("Hair Color","Hair",90,1499,"Full hair coloring"),
            ("Hair Spa","Hair",60,999,"Deep conditioning treatment"),
            ("Facial","Skin",60,799,"Deep cleansing facial"),
            ("Cleanup","Skin",30,399,"Basic skin cleanup"),
            ("Manicure","Nails",30,399,"Nail care and polish"),
            ("Pedicure","Nails",45,499,"Foot care and polish"),
            ("Waxing (Full)","Waxing",60,799,"Full body waxing"),
            ("Eyebrow Threading","Brows",15,99,"Precision threading"),
            ("Bridal Makeup","Makeup",120,4999,"Complete bridal look"),
        ])
        db.executemany("INSERT INTO staff(name,role,phone,email,rating,is_available) VALUES(?,?,?,?,?,?)", [
            ("Priya Sharma","Senior Stylist","9876543210","priya@belle.com",4.9,1),
            ("Meena Patel","Skin Specialist","9876543211","meena@belle.com",4.7,1),
            ("Ritu Verma","Nail Artist","9876543212","ritu@belle.com",4.8,0),
            ("Kavya Singh","Makeup Artist","9876543213","kavya@belle.com",4.9,1),
        ])
        db.executemany("INSERT INTO inventory(name,category,stock,unit,min_stock,cost_price) VALUES(?,?,?,?,?,?)", [
            ("Hair Color Kit","Hair",12,"pcs",5,250),
            ("Facial Cream","Skin",3,"bottles",5,180),
            ("Nail Polish Set","Nails",24,"pcs",10,120),
            ("Wax Strips","Waxing",8,"packs",5,80),
            ("Shampoo (Professional)","Hair",15,"bottles",8,300),
            ("Threading Thread","Brows",4,"rolls",10,30),
        ])
        # Seed customer records linked to users
        db.execute("INSERT INTO customer(user_id,name,phone,email) VALUES(2,'Anjali Mehta','9000000001','anjali@gmail.com')")
        db.execute("INSERT INTO customer(user_id,name,phone,email) VALUES(3,'Sneha Roy','9000000002','sneha@gmail.com')")
        today = date.today().isoformat()
        db.executemany("INSERT INTO appointment(customer_id,service_id,staff_id,appt_date,appt_time,status,amount) VALUES(?,?,?,?,?,?,?)", [
            (1,4,2,today,"10:00","confirmed",799),
            (2,2,1,today,"11:30","in-progress",1499),
            (1,6,3,today,"14:00","pending",399),
            (2,10,4,today,"16:00","completed",4999),
        ])
        db.execute("INSERT INTO payment(appointment_id,amount,method,status,paid_at) VALUES(4,4999,'cash','paid',CURRENT_TIMESTAMP)")
        db.executemany("INSERT INTO review(customer_id,service_id,rating,comment) VALUES(?,?,?,?)", [
            (1,4,5,"Amazing facial! My skin feels so refreshed. Highly recommended!"),
            (2,2,4,"Beautiful hair color, exactly what I wanted. Will come back!"),
            (1,10,5,"Perfect bridal makeup. I looked stunning on my big day!"),
        ])
        db.commit()
    db.close()

@app.context_processor
def inject_globals():
    return {'now': datetime.now(), 'today': date.today(), 'session': session}

def get_appt_full(rows):
    result = []
    for r in rows:
        a = dict(r)
        a['customer'] = query("SELECT * FROM customer WHERE id=?", (a['customer_id'],), one=True)
        a['service']  = query("SELECT * FROM service  WHERE id=?", (a['service_id'],),  one=True)
        a['staff']    = query("SELECT * FROM staff    WHERE id=?", (a['staff_id'],),    one=True)
        result.append(a)
    return result

# ═══════════════════════════════════════
#  AUTH ROUTES
# ═══════════════════════════════════════
@app.route('/')
def index():
    if session.get('role') == 'owner': return redirect(url_for('owner_dashboard'))
    if session.get('role') == 'customer': return redirect(url_for('customer_home'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email','').strip()
        pw    = request.form.get('password','')
        user  = query("SELECT * FROM users WHERE email=? AND password=?", (email, hash_pw(pw)), one=True)
        if user:
            session['user_id']   = user['id']
            session['user_name'] = user['name']
            session['role']      = user['role']
            session['email']     = user['email']
            if user['role'] == 'owner':
                return redirect(url_for('owner_dashboard'))
            else:
                cust = query("SELECT * FROM customer WHERE user_id=?", (user['id'],), one=True)
                if cust: session['customer_id'] = cust['id']
                return redirect(url_for('customer_home'))
        flash('Invalid email or password.', 'danger')
    return render_template('auth/login.html')

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name  = request.form.get('name','').strip()
        email = request.form.get('email','').strip()
        phone = request.form.get('phone','').strip()
        pw    = request.form.get('password','')
        if query("SELECT id FROM users WHERE email=?", (email,), one=True):
            flash('Email already registered.', 'danger')
            return render_template('auth/register.html')
        uid = execute("INSERT INTO users(name,email,password,role,phone) VALUES(?,?,?,?,?)",
            (name, email, hash_pw(pw), 'customer', phone))
        cid = execute("INSERT INTO customer(user_id,name,phone,email) VALUES(?,?,?,?)",
            (uid, name, phone, email))
        session['user_id'] = uid; session['user_name'] = name
        session['role'] = 'customer'; session['email'] = email; session['customer_id'] = cid
        flash(f'Welcome, {name}! Your account is ready.', 'success')
        return redirect(url_for('customer_home'))
    return render_template('auth/register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ═══════════════════════════════════════
#  OWNER ROUTES
# ═══════════════════════════════════════
@app.route('/owner/dashboard')
@owner_required
def owner_dashboard():
    today = date.today().isoformat()
    today_appts = get_appt_full(query("SELECT * FROM appointment WHERE appt_date=? ORDER BY appt_time", (today,)))
    stats = {
        'total_appts':  query("SELECT COUNT(*) as c FROM appointment", one=True)['c'],
        'today_appts':  len(today_appts),
        'pending':      query("SELECT COUNT(*) as c FROM appointment WHERE status='pending'", one=True)['c'],
        'completed':    query("SELECT COUNT(*) as c FROM appointment WHERE status='completed'", one=True)['c'],
        'revenue':      query("SELECT SUM(amount) as s FROM payment WHERE status='paid'", one=True)['s'] or 0,
        'low_stock':    query("SELECT COUNT(*) as c FROM inventory WHERE stock < min_stock", one=True)['c'],
        'total_customers': query("SELECT COUNT(*) as c FROM customer", one=True)['c'],
        'total_staff':  query("SELECT COUNT(*) as c FROM staff", one=True)['c'],
    }
    staff_list = query("SELECT * FROM staff")
    recent_reviews = query("SELECT r.*,c.name as cname,s.name as sname FROM review r JOIN customer c ON r.customer_id=c.id JOIN service s ON r.service_id=s.id ORDER BY r.created_at DESC LIMIT 5")
    return render_template('owner/dashboard.html', today_appts=today_appts, stats=stats, staff_list=staff_list, recent_reviews=recent_reviews)

@app.route('/owner/appointments')
@owner_required
def owner_appointments():
    sf = request.args.get('status',''); search = request.args.get('search',''); date_f = request.args.get('date','')
    sql = "SELECT a.* FROM appointment a JOIN customer c ON a.customer_id=c.id WHERE 1=1"
    args = []
    if sf: sql += " AND a.status=?"; args.append(sf)
    if search: sql += " AND c.name LIKE ?"; args.append(f'%{search}%')
    if date_f: sql += " AND a.appt_date=?"; args.append(date_f)
    sql += " ORDER BY a.appt_date DESC, a.appt_time"
    appts = get_appt_full(query(sql, args))
    services  = query("SELECT * FROM service WHERE is_active=1")
    staff     = query("SELECT * FROM staff")
    customers = query("SELECT * FROM customer ORDER BY name")
    return render_template('owner/appointments.html', appts=appts, services=services,
        staff=staff, customers=customers, status_filter=sf, search=search, date_filter=date_f)

@app.route('/owner/appointments/add', methods=['POST'])
@owner_required
def owner_add_appointment():
    d = request.form
    cust = query("SELECT * FROM customer WHERE phone=?", (d.get('phone',''),), one=True)
    cid = cust['id'] if cust else execute("INSERT INTO customer(name,phone,email) VALUES(?,?,?)",
        (d['client_name'], d.get('phone',''), d.get('email','')))
    svc = query("SELECT * FROM service WHERE id=?", (d['service_id'],), one=True)
    execute("INSERT INTO appointment(customer_id,service_id,staff_id,appt_date,appt_time,status,amount,notes) VALUES(?,?,?,?,?,'pending',?,?)",
        (cid, d['service_id'], d['staff_id'], d['appt_date'], d['appt_time'], svc['price'] if svc else 0, d.get('notes','')))
    flash('Appointment booked!', 'success')
    return redirect(url_for('owner_appointments'))

@app.route('/owner/appointments/status/<int:id>', methods=['POST'])
@owner_required
def owner_update_status(id):
    ns = request.form.get('status')
    execute("UPDATE appointment SET status=? WHERE id=?", (ns, id))
    if ns == 'completed':
        appt = query("SELECT * FROM appointment WHERE id=?", (id,), one=True)
        execute("INSERT INTO payment(appointment_id,amount,method,status,paid_at) VALUES(?,?,?,'paid',CURRENT_TIMESTAMP)",
            (id, appt['amount'], request.form.get('method','cash')))
    return redirect(url_for('owner_appointments'))

@app.route('/owner/appointments/delete/<int:id>', methods=['POST'])
@owner_required
def owner_delete_appointment(id):
    execute("DELETE FROM appointment WHERE id=?", (id,))
    flash('Appointment deleted.', 'info')
    return redirect(url_for('owner_appointments'))

@app.route('/owner/services')
@owner_required
def owner_services():
    return render_template('owner/services.html', services=query("SELECT * FROM service ORDER BY category,name"))

@app.route('/owner/services/add', methods=['POST'])
@owner_required
def owner_add_service():
    d = request.form
    execute("INSERT INTO service(name,category,duration,price,description) VALUES(?,?,?,?,?)",
        (d['name'],d['category'],d['duration'],d['price'],d.get('description','')))
    flash('Service added!','success'); return redirect(url_for('owner_services'))

@app.route('/owner/services/edit/<int:id>', methods=['POST'])
@owner_required
def owner_edit_service(id):
    d = request.form
    execute("UPDATE service SET name=?,category=?,duration=?,price=?,description=? WHERE id=?",
        (d['name'],d['category'],d['duration'],d['price'],d.get('description',''),id))
    flash('Service updated!','success'); return redirect(url_for('owner_services'))

@app.route('/owner/services/delete/<int:id>', methods=['POST'])
@owner_required
def owner_delete_service(id):
    execute("DELETE FROM service WHERE id=?", (id,))
    flash('Service deleted.','info'); return redirect(url_for('owner_services'))

@app.route('/owner/staff')
@owner_required
def owner_staff():
    return render_template('owner/staff.html', staff_list=query("SELECT * FROM staff ORDER BY name"))

@app.route('/owner/staff/add', methods=['POST'])
@owner_required
def owner_add_staff():
    d = request.form
    execute("INSERT INTO staff(name,role,phone,email) VALUES(?,?,?,?)",
        (d['name'],d['role'],d['phone'],d.get('email','')))
    flash('Staff added!','success'); return redirect(url_for('owner_staff'))

@app.route('/owner/staff/toggle/<int:id>', methods=['POST'])
@owner_required
def owner_toggle_staff(id):
    execute("UPDATE staff SET is_available=CASE WHEN is_available=1 THEN 0 ELSE 1 END WHERE id=?", (id,))
    return redirect(url_for('owner_staff'))

@app.route('/owner/staff/delete/<int:id>', methods=['POST'])
@owner_required
def owner_delete_staff(id):
    execute("DELETE FROM staff WHERE id=?", (id,))
    flash('Staff removed.','info'); return redirect(url_for('owner_staff'))

@app.route('/owner/customers')
@owner_required
def owner_customers():
    custs = query("SELECT c.*,(SELECT COUNT(*) FROM appointment WHERE customer_id=c.id) as visit_count FROM customer c ORDER BY c.name")
    return render_template('owner/customers.html', customers=custs)

@app.route('/owner/inventory')
@owner_required
def owner_inventory():
    items = query("SELECT * FROM inventory ORDER BY category,name")
    low_items = [i for i in items if i['stock'] < i['min_stock']]
    return render_template('owner/inventory.html', items=items, low_items=low_items)

@app.route('/owner/inventory/add', methods=['POST'])
@owner_required
def owner_add_inventory():
    d = request.form
    execute("INSERT INTO inventory(name,category,stock,unit,min_stock,cost_price) VALUES(?,?,?,?,?,?)",
        (d['name'],d['category'],d['stock'],d['unit'],d['min_stock'],d.get('cost_price',0)))
    flash('Item added!','success'); return redirect(url_for('owner_inventory'))

@app.route('/owner/inventory/update/<int:id>', methods=['POST'])
@owner_required
def owner_update_inventory(id):
    execute("UPDATE inventory SET stock=?,min_stock=? WHERE id=?",
        (request.form['stock'],request.form['min_stock'],id))
    flash('Stock updated!','success'); return redirect(url_for('owner_inventory'))

@app.route('/owner/inventory/delete/<int:id>', methods=['POST'])
@owner_required
def owner_delete_inventory(id):
    execute("DELETE FROM inventory WHERE id=?", (id,))
    flash('Item removed.','info'); return redirect(url_for('owner_inventory'))

@app.route('/owner/billing')
@owner_required
def owner_billing():
    payments = query("""SELECT p.*,c.name as client_name,s.name as service_name
        FROM payment p JOIN appointment a ON p.appointment_id=a.id
        JOIN customer c ON a.customer_id=c.id JOIN service s ON a.service_id=s.id
        ORDER BY p.paid_at DESC""")
    total_rev = query("SELECT SUM(amount) as s FROM payment WHERE status='paid'",one=True)['s'] or 0
    today_rev = query("SELECT SUM(amount) as s FROM payment WHERE status='paid' AND DATE(paid_at)=DATE('now')",one=True)['s'] or 0
    pend_amt  = query("SELECT SUM(amount) as s FROM appointment WHERE status IN ('pending','confirmed','in-progress')",one=True)['s'] or 0
    monthly = query("""SELECT strftime('%Y-%m', paid_at) as month, SUM(amount) as total
        FROM payment WHERE status='paid' GROUP BY month ORDER BY month DESC LIMIT 6""")
    return render_template('owner/billing.html', payments=payments, total_revenue=total_rev,
        today_rev=today_rev, pending_amount=pend_amt, monthly=monthly)

@app.route('/owner/reviews')
@owner_required
def owner_reviews():
    reviews = query("""SELECT r.*,c.name as cname,s.name as sname
        FROM review r JOIN customer c ON r.customer_id=c.id JOIN service s ON r.service_id=s.id
        ORDER BY r.created_at DESC""")
    avg = query("SELECT AVG(rating) as a FROM review", one=True)['a'] or 0
    return render_template('owner/reviews.html', reviews=reviews, avg_rating=round(avg,1))

# ═══════════════════════════════════════
#  CUSTOMER ROUTES
# ═══════════════════════════════════════
@app.route('/customer/home')
@customer_required
def customer_home():
    services = query("SELECT * FROM service WHERE is_active=1 ORDER BY category,name")
    reviews  = query("""SELECT r.*,c.name as cname,s.name as sname
        FROM review r JOIN customer c ON r.customer_id=c.id JOIN service s ON r.service_id=s.id
        ORDER BY r.created_at DESC LIMIT 6""")
    staff    = query("SELECT * FROM staff WHERE is_available=1")
    return render_template('customer/home.html', services=services, reviews=reviews, staff=staff)

@app.route('/customer/book', methods=['GET','POST'])
@customer_required
def customer_book():
    if request.method == 'POST':
        d = request.form
        cid = session.get('customer_id')
        if not cid:
            cid = execute("INSERT INTO customer(user_id,name,phone,email) VALUES(?,?,?,?)",
                (session['user_id'], session['user_name'], d.get('phone',''), session['email']))
            session['customer_id'] = cid
        svc = query("SELECT * FROM service WHERE id=?", (d['service_id'],), one=True)
        execute("INSERT INTO appointment(customer_id,service_id,staff_id,appt_date,appt_time,status,amount,notes) VALUES(?,?,?,?,?,'pending',?,?)",
            (cid, d['service_id'], d['staff_id'], d['appt_date'], d['appt_time'], svc['price'] if svc else 0, d.get('notes','')))
        flash('🎉 Appointment booked! We will confirm shortly.', 'success')
        return redirect(url_for('customer_appointments'))
    services = query("SELECT * FROM service WHERE is_active=1 ORDER BY category,name")
    staff    = query("SELECT * FROM staff WHERE is_available=1")
    preselect = request.args.get('service_id','')
    return render_template('customer/book.html', services=services, staff=staff, preselect=preselect)

@app.route('/customer/appointments')
@customer_required
def customer_appointments():
    cid = session.get('customer_id')
    appts = get_appt_full(query("SELECT * FROM appointment WHERE customer_id=? ORDER BY appt_date DESC, appt_time", (cid,))) if cid else []
    return render_template('customer/appointments.html', appts=appts)

@app.route('/customer/appointments/cancel/<int:id>', methods=['POST'])
@customer_required
def customer_cancel_appointment(id):
    cid = session.get('customer_id')
    appt = query("SELECT * FROM appointment WHERE id=? AND customer_id=?", (id, cid), one=True)
    if appt and appt['status'] in ('pending','confirmed'):
        execute("UPDATE appointment SET status='cancelled' WHERE id=?", (id,))
        flash('Appointment cancelled.', 'info')
    else:
        flash('Cannot cancel this appointment.', 'danger')
    return redirect(url_for('customer_appointments'))

@app.route('/customer/services')
@customer_required
def customer_services():
    services = query("SELECT * FROM service WHERE is_active=1 ORDER BY category,name")
    return render_template('customer/services.html', services=services)

@app.route('/customer/profile', methods=['GET','POST'])
@customer_required
def customer_profile():
    if request.method == 'POST':
        d = request.form
        execute("UPDATE users SET name=?,phone=? WHERE id=?",
            (d['name'], d['phone'], session['user_id']))
        execute("UPDATE customer SET name=?,phone=? WHERE user_id=?",
            (d['name'], d['phone'], session['user_id']))
        session['user_name'] = d['name']
        flash('Profile updated!', 'success')
        return redirect(url_for('customer_profile'))
    user = query("SELECT * FROM users WHERE id=?", (session['user_id'],), one=True)
    cid  = session.get('customer_id')
    total_visits = query("SELECT COUNT(*) as c FROM appointment WHERE customer_id=? AND status='completed'", (cid,), one=True)['c'] if cid else 0
    total_spent  = query("SELECT SUM(a.amount) as s FROM appointment a JOIN payment p ON a.id=p.appointment_id WHERE a.customer_id=? AND p.status='paid'", (cid,), one=True)['s'] or 0
    return render_template('customer/profile.html', user=user, total_visits=total_visits, total_spent=total_spent)

@app.route('/customer/review/add', methods=['POST'])
@customer_required
def customer_add_review():
    d = request.form
    cid = session.get('customer_id')
    execute("INSERT INTO review(customer_id,service_id,rating,comment) VALUES(?,?,?,?)",
        (cid, d['service_id'], d['rating'], d.get('comment','')))
    flash('Thank you for your review! ⭐', 'success')
    return redirect(url_for('customer_home'))

# ─── API ───
@app.route('/api/customer_lookup')
def customer_lookup():
    c = query("SELECT * FROM customer WHERE phone=?", (request.args.get('phone',''),), one=True)
    return jsonify({'found': True, 'name': c['name'], 'email': c['email'] or ''} if c else {'found': False})

@app.route('/api/service_price/<int:id>')
def service_price(id):
    s = query("SELECT price,duration FROM service WHERE id=?", (id,), one=True)
    return jsonify(dict(s) if s else {})

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
