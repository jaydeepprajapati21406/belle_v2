# 🌸 Belle Studio v2 — Dual Portal Beauty Parlour System

## TWO SEPARATE PORTALS

### 👑 OWNER PORTAL  →  http://localhost:5000/owner/dashboard
Full admin control:
- Dashboard (stats, today's schedule, staff, reviews)
- Appointments (book, confirm, start, complete with invoice, cancel)
- Services (add/edit/delete by category)
- Staff (add, toggle availability, remove)
- Customers (view all registered clients)
- Inventory (stock tracking, low-stock alerts)
- Billing (revenue tracking, payment records)
- Reviews (view all customer feedback)

### 💄 CUSTOMER PORTAL  →  http://localhost:5000/customer/home
Customer self-service:
- Home (services gallery, staff, reviews)
- Book Appointment (choose service/staff/date/time)
- My Bookings (track status, cancel pending)
- Services (browse all services)
- Profile (edit details, view visit history)
- Leave Reviews

---

## 🔑 Login Credentials

| Role | Email | Password |
|------|-------|----------|
| Owner | owner@belle.com | owner123 |
| Customer | anjali@gmail.com | customer123 |
| Customer | sneha@gmail.com | customer123 |

Register new customers at: http://localhost:5000/register

---

## 🚀 How to Run

```bash
pip install flask
cd belle_studio_v2
python app.py
# Open: http://localhost:5000
```

---

## 📁 Structure
```
belle_studio_v2/
├── app.py                    # Flask backend with auth + dual portal routes
├── beauty_parlour.db         # SQLite (auto-created)
├── templates/
│   ├── auth/
│   │   ├── login.html        # Unified login page
│   │   └── register.html     # Customer registration
│   ├── owner/
│   │   ├── base.html         # Owner sidebar layout
│   │   ├── dashboard.html
│   │   ├── appointments.html
│   │   ├── services.html
│   │   ├── staff.html
│   │   ├── customers.html
│   │   ├── inventory.html
│   │   ├── billing.html
│   │   └── reviews.html
│   └── customer/
│       ├── base.html         # Customer navbar layout
│       ├── home.html
│       ├── book.html
│       ├── appointments.html
│       ├── services.html
│       └── profile.html
└── static/
    ├── css/style.css
    └── js/main.js
```
