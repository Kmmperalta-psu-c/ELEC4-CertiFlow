"""Public registration and administrator review; no changes to existing active accounts."""
import sqlite3
from werkzeug.security import generate_password_hash
from .storage import valid_email

SCHEMA = '''
CREATE TABLE IF NOT EXISTS certiflow_account_reviews (
 user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),
 requested_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 reviewed_at TEXT,
 reviewed_by INTEGER REFERENCES users(id)
);
CREATE TRIGGER IF NOT EXISTS certiflow_review_activation_guard
BEFORE UPDATE OF is_active ON users
WHEN NEW.is_active=1 AND EXISTS (SELECT 1 FROM certiflow_account_reviews WHERE user_id=NEW.id AND status!='approved')
BEGIN SELECT RAISE(ABORT, 'Account approval required'); END;
'''

def ensure_review_table(db):
    # Complete statements include the trigger's internal semicolon.
    buf=''
    for line in SCHEMA.splitlines(True):
        buf+=line
        if sqlite3.complete_statement(buf):
            db.execute(buf);buf=''


def request_account(db, name, email, role, password, confirm):
    name=' '.join(name.split());email=email.strip().lower()
    if role not in ('organizer','participant'):
        raise ValueError('Choose Organizer or Participant.')
    if not 2<=len(name)<=120 or not valid_email(email):
        raise ValueError('Enter a valid full name and email address.')
    if not 10<=len(password)<=128:
        raise ValueError('Password must contain 10 to 128 characters.')
    if password!=confirm:
        raise ValueError('Passwords do not match.')
    hashed=generate_password_hash(password)
    ensure_review_table(db);db.commit()
    try:
        db.execute('BEGIN IMMEDIATE')
        if db.execute('SELECT 1 FROM users WHERE email=? COLLATE NOCASE',(email,)).fetchone():
            raise ValueError('Unable to register this email. Contact the administrator if you already have an account.')
        uid=db.execute('INSERT INTO users(full_name,email,password_hash,role,is_active) VALUES(?,?,?,?,0)',(name,email,hashed,role)).lastrowid
        db.execute('INSERT INTO certiflow_account_reviews(user_id) VALUES(?)',(uid,))
        db.commit();return uid
    except sqlite3.IntegrityError as exc:
        db.rollback();raise ValueError('Unable to register this email.') from exc
    except Exception:
        db.rollback();raise


def review_status(db,uid):
    exists=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='certiflow_account_reviews'").fetchone()
    if not exists:return None
    row=db.execute('SELECT status FROM certiflow_account_reviews WHERE user_id=?',(uid,)).fetchone()
    return row[0] if row else None


def review_account(db, uid, reviewer_id, decision, identity_checked=False):
    if decision not in ('approved','rejected'):
        raise ValueError('Invalid review decision.')
    if decision=='approved' and not identity_checked:
        raise ValueError('Confirm the requested role and email ownership before approving.')
    ensure_review_table(db);db.commit()
    try:
        db.execute('BEGIN IMMEDIATE')
        reviewer=db.execute("SELECT 1 FROM users WHERE id=? AND role='admin' AND is_active=1",(reviewer_id,)).fetchone()
        if not reviewer:raise ValueError('Administrator approval required.')
        row=db.execute('SELECT u.role,r.status FROM users u JOIN certiflow_account_reviews r ON r.user_id=u.id WHERE u.id=?',(uid,)).fetchone()
        if not row or row[0] not in ('organizer','participant') or row[1]!='pending':
            raise ValueError('This request is no longer pending.')
        db.execute('UPDATE certiflow_account_reviews SET status=?,reviewed_at=CURRENT_TIMESTAMP,reviewed_by=? WHERE user_id=?',(decision,reviewer_id,uid))
        db.execute('UPDATE users SET is_active=? WHERE id=?',(int(decision=='approved'),uid))
        db.commit()
    except Exception:
        db.rollback();raise


def review_list(db):
    ensure_review_table(db);db.commit()
    return db.execute('''SELECT u.id,u.full_name,u.email,u.role,u.is_active,r.status,r.requested_at,r.reviewed_at FROM certiflow_account_reviews r JOIN users u ON u.id=r.user_id ORDER BY CASE r.status WHEN 'pending' THEN 0 ELSE 1 END,r.requested_at DESC,u.id DESC''').fetchall()


def assign_seminar(db, seminar_id, organizer_id, reviewer_id):
    """Explicit administrator assignment; no changes to certificate IDs or PDFs."""
    try:
        db.execute('BEGIN IMMEDIATE')
        if not db.execute("SELECT 1 FROM users WHERE id=? AND role='admin' AND is_active=1",(reviewer_id,)).fetchone():
            raise ValueError('Administrator permission required.')
        if not db.execute("SELECT 1 FROM users WHERE id=? AND role='organizer' AND is_active=1",(organizer_id,)).fetchone():
            raise ValueError('Select an active organizer.')
        if not db.execute('SELECT 1 FROM seminars WHERE id=?',(seminar_id,)).fetchone():
            raise ValueError('Seminar not found.')
        db.execute('UPDATE seminars SET organizer_id=? WHERE id=?',(organizer_id,seminar_id))
        db.commit()
    except Exception:
        db.rollback();raise
