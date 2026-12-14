"""Provision one official administrator after demo bootstrap (Render only).
No credentials are stored in source or printed. Never run against a real DB
without authorization and a backup.
"""
import os
import re
import secrets
from werkzeug.security import generate_password_hash, check_password_hash


def provision(db, email, password):
    email = email.strip().lower()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email) or email.endswith('@example.com'):
        raise ValueError('ADMIN_EMAIL must be a non-demo email address.')
    if not 16 <= len(password) <= 128 or password == 'CertiFlowDemo123!':
        raise ValueError('ADMIN_PASSWORD must be a new password of 16–128 characters.')
    db.execute('BEGIN IMMEDIATE')
    try:
        cols = {r[1] for r in db.execute('PRAGMA table_info(users)')}
        if not {'id','full_name','email','role','password_hash','is_active'} <= cols:
            raise ValueError('Unexpected users schema; review before deployment.')
        target = db.execute('SELECT id, role, password_hash FROM users WHERE email=? COLLATE NOCASE', (email,)).fetchone()
        if target and target[1] != 'admin':
            raise ValueError('Official email belongs to a non-admin account; resolve manually.')
        other = db.execute("SELECT email FROM users WHERE role='admin' AND is_active=1 AND email<>? COLLATE NOCASE AND lower(email) NOT LIKE '%@example.com'", (email,)).fetchone()
        if other:
            raise ValueError('Another non-demo administrator exists; review manually.')
        if target:
            if not check_password_hash(target[2], password):
                db.execute('UPDATE users SET password_hash=? WHERE id=?', (generate_password_hash(password), target[0]))
            db.execute('UPDATE users SET is_active=1 WHERE id=?', (target[0],))
        else:
            db.execute("INSERT INTO users(full_name,email,password_hash,role,is_active) VALUES(?,?,?,'admin',1)", ('CertiFlow Administrator', email, generate_password_hash(password)))
        # Keep demo records and foreign keys, but invalidate known demo credentials.
        for row in db.execute("SELECT id,is_active,password_hash FROM users WHERE role='admin' AND lower(email) LIKE '%@example.com'").fetchall():
            if row[1] or check_password_hash(row[2], 'CertiFlowDemo123!'):
                db.execute('UPDATE users SET is_active=0,password_hash=? WHERE id=?', (generate_password_hash(secrets.token_urlsafe(48)), row[0]))
        count = db.execute("SELECT COUNT(*) FROM users WHERE role='admin' AND is_active=1").fetchone()[0]
        if count != 1:
            raise ValueError('Expected exactly one active administrator.')
        db.commit()
    except BaseException:
        db.rollback()
        raise


def main():
    email = os.environ.get('ADMIN_EMAIL', '')
    password = os.environ.get('ADMIN_PASSWORD', '')
    if not email or not password:
        raise SystemExit('Missing ADMIN_EMAIL or ADMIN_PASSWORD; refusing to start with demo administrators.')
    from app import app
    from database.connection import get_db
    with app.app_context():
        provision(get_db(), email, password)
    print('Official administrator provisioned; demo administrator access disabled.')


if __name__ == '__main__':
    main()
