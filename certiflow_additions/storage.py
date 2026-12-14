"""Additive SQLite tables. Never rewrite existing user/certificate records."""
import hashlib
import re
import secrets
import sqlite3
import time

SCHEMA = '''
CREATE TABLE IF NOT EXISTS certiflow_template_preferences (
    seminar_id INTEGER PRIMARY KEY REFERENCES seminars(id) ON DELETE CASCADE,
    design_id TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS certiflow_registration_invites (
    token_hash TEXT PRIMARY KEY,
    email TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('organizer','participant')),
    issued_by INTEGER NOT NULL REFERENCES users(id),
    expires_at INTEGER NOT NULL,
    used_at INTEGER
);
'''

def ensure_tables(db):
    # execute one statement at a time; avoid executescript's implicit commit
    for statement in SCHEMA.split(';'):
        if statement.strip(): db.execute(statement)

def selected_design(db, seminar_id):
    exists=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='certiflow_template_preferences'").fetchone()
    if not exists: return None
    row=db.execute('SELECT design_id FROM certiflow_template_preferences WHERE seminar_id=?',(seminar_id,)).fetchone()
    from .designs import canonical_design_id
    return canonical_design_id(row[0]) if row else None

def allowed_seminar(db, seminar_id, user):
    if user['role']=='admin':
        return db.execute('SELECT 1 FROM seminars WHERE id=?',(seminar_id,)).fetchone() is not None
    if user['role']=='organizer':
        return db.execute('SELECT 1 FROM seminars WHERE id=? AND organizer_id=?',(seminar_id,user['id'])).fetchone() is not None
    return False

def valid_email(email):
    return 3<=len(email)<=254 and re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) is not None

def digest(code):
    return hashlib.sha256(code.encode('utf-8')).hexdigest()

def issue_invite(db, issuer_id, email, role, now=None):
    email=email.strip().lower(); now=int(time.time()) if now is None else now
    if role not in ('organizer','participant') or not valid_email(email):
        raise ValueError('Enter a valid email and permitted role.')
    if db.execute('SELECT 1 FROM users WHERE email=? COLLATE NOCASE',(email,)).fetchone():
        raise ValueError('An account already exists for this email.')
    token=secrets.token_urlsafe(32)
    ensure_tables(db)
    db.execute('UPDATE certiflow_registration_invites SET expires_at=? WHERE email=? AND used_at IS NULL',(now,email))
    db.execute('INSERT INTO certiflow_registration_invites(token_hash,email,role,issued_by,expires_at) VALUES(?,?,?,?,?)',(digest(token),email,role,issuer_id,now+86400))
    db.commit()
    return token

def redeem_invite(db, code, full_name, password_hash, now=None):
    now=int(time.time()) if now is None else now
    if not 20<=len(code)<=128 or not 2<=len(full_name)<=120:
        raise ValueError('Enter a valid invitation code and full name.')
    ensure_tables(db); db.commit()
    try:
        db.execute('BEGIN IMMEDIATE')
        invite=db.execute('SELECT email,role FROM certiflow_registration_invites WHERE token_hash=? AND used_at IS NULL AND expires_at>?',(digest(code),now)).fetchone()
        if invite is None: raise ValueError('Invitation is invalid, expired, or already used.')
        email,role=invite[0],invite[1]
        if role not in ('organizer','participant'): raise ValueError('Invalid registration role.')
        cursor=db.execute('INSERT INTO users(full_name,email,password_hash,role,is_active) VALUES(?,?,?,?,1)',(full_name,email,password_hash,role))
        db.execute('UPDATE certiflow_registration_invites SET used_at=? WHERE token_hash=?',(now,digest(code)))
        db.commit()
        return cursor.lastrowid, role
    except sqlite3.IntegrityError as exc:
        db.rollback(); raise ValueError('This account already exists.') from exc
    except Exception:
        db.rollback(); raise
