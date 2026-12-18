"""Manual payment review; no money is collected by this application."""
from .designs import DESIGNS
PRICE=99
METHODS=('GCash','Maya','Bank Transfer')
def ensure_payments(db):
    db.execute('''CREATE TABLE IF NOT EXISTS cf_design_payments (seminar_id INTEGER NOT NULL REFERENCES seminars(id), design_id TEXT NOT NULL, method TEXT NOT NULL, reference TEXT NOT NULL UNIQUE, status TEXT NOT NULL DEFAULT 'pending', PRIMARY KEY(seminar_id,design_id))''')
def unlocked(db,sid,design):
    if design not in DESIGNS or not DESIGNS[design].premium:return True
    ensure_payments(db)
    return bool(db.execute("SELECT 1 FROM cf_design_payments WHERE seminar_id=? AND design_id=? AND status='approved'",(sid,design)).fetchone())
def request_payment(db,sid,design,form):
    if unlocked(db,sid,design):return True
    existing=db.execute('SELECT status FROM cf_design_payments WHERE seminar_id=? AND design_id=?',(sid,design)).fetchone()
    if existing and existing[0]=='pending':return False
    method=form.get('payment_method',''); ref=form.get('payment_reference','').strip().upper()
    if method not in METHODS or not 4<=len(ref)<=100:raise ValueError('Premium design costs PHP 99. Choose a payment method and enter a valid reference after paying the organizer-approved account.')
    if db.execute('SELECT 1 FROM cf_design_payments WHERE reference=?',(ref,)).fetchone():raise ValueError('Payment reference already used.')
    db.execute("INSERT INTO cf_design_payments(seminar_id,design_id,method,reference,status) VALUES(?,?,?,?,'pending') ON CONFLICT(seminar_id,design_id) DO UPDATE SET method=excluded.method,reference=excluded.reference,status='pending'",(sid,design,method,ref))
    db.commit();return False
