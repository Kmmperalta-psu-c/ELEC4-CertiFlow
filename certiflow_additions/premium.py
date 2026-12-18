"""Server-controlled, one-time Xendit Payment Sessions for seminar design licenses."""
import os
import re
from uuid import uuid4
from urllib.parse import urlsplit
import requests
from .designs import DESIGNS, canonical_design_id

PRICE = 99
CURRENCY = 'PHP'
API = 'https://api.xendit.co/sessions'
HOSTS = {'checkout.xendit.co','checkout-staging.xendit.co','xen.to','dev.xen.to'}
SESSION_RE = re.compile(r'ps-[A-Za-z0-9-]{8,100}\Z')

def mode():
    value = os.getenv('XENDIT_MODE', 'test').lower()
    if value not in ('test', 'live'):
        raise ValueError('Invalid XENDIT_MODE.')
    return value

def settings():
    key = os.getenv('XENDIT_SECRET_KEY', '').strip()
    token = os.getenv('XENDIT_WEBHOOK_TOKEN', '').strip()
    base = os.getenv('PUBLIC_BASE_URL', '').strip().rstrip('/')
    parsed = urlsplit(base)
    if mode()=='live':
        root=os.getenv('CERTIFLOW_DATA_DIR','').strip()
        if not root or not os.path.isabs(root) or not os.path.isdir(root):
            raise ValueError('Live checkout requires a configured persistent CERTIFLOW_DATA_DIR.')
        if os.getenv('RENDER','').lower()=='true' and not os.path.ismount(root):
            raise ValueError('Live checkout requires a mounted persistent Render disk.')
    prefix = 'xnd_production_' if mode() == 'live' else 'xnd_development_'
    if not key.startswith(prefix) or not token or parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path:
        raise ValueError('Checkout is not configured. Ask your administrator to set the correct Xendit API key, webhook token and HTTPS public URL.')
    return key, token, base

def ensure_payments(db):
    db.execute("""CREATE TABLE IF NOT EXISTS cf_xendit_orders (
        reference TEXT PRIMARY KEY, seminar_id INTEGER NOT NULL REFERENCES seminars(id) ON DELETE CASCADE,
        user_id INTEGER NOT NULL REFERENCES users(id), design_id TEXT NOT NULL,
        amount INTEGER NOT NULL CHECK(amount>0), currency TEXT NOT NULL, mode TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('creating','pending','paid','expired','cancelled','failed')),
        session_id TEXT UNIQUE, checkout_url TEXT, payment_id TEXT UNIQUE,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""")
    db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS cf_xendit_active ON cf_xendit_orders
        (seminar_id, design_id, mode) WHERE status IN ('creating','pending','paid')""")

def order(db, ref):
    ensure_payments(db)
    value = db.execute('SELECT * FROM cf_xendit_orders WHERE reference=? AND mode=?', (ref,mode())).fetchone()
    return dict(value) if value else None

def unlocked(db, sid, design):
    design=canonical_design_id(design)
    if design not in DESIGNS or not DESIGNS[design].premium:
        return True
    ensure_payments(db)
    if db.execute("SELECT 1 FROM cf_xendit_orders WHERE seminar_id=? AND design_id=? AND mode=? AND status='paid'",(sid,design,mode())).fetchone():
        return True
    # Opt-in only for legitimate payment approvals from the previous patch.
    if os.getenv('ALLOW_LEGACY_PREMIUM','false').lower()=='true':
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='cf_design_payments'").fetchone():
            return bool(db.execute("SELECT 1 FROM cf_design_payments WHERE seminar_id=? AND design_id=? AND status='approved'",(sid,design)).fetchone())
    return False

def licenses(db,sid):
    if not sid:return set()
    ensure_payments(db)
    ids={row[0] for row in db.execute("SELECT design_id FROM cf_xendit_orders WHERE seminar_id=? AND mode=? AND status='paid'",(sid,mode()))}
    if os.getenv('ALLOW_LEGACY_PREMIUM','false').lower()=='true' and db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='cf_design_payments'").fetchone():
        ids.update(row[0] for row in db.execute("SELECT design_id FROM cf_design_payments WHERE seminar_id=? AND status='approved'",(sid,)))
    return ids

def checkout_url(value):
    parsed=urlsplit(str(value or ''))
    if parsed.scheme!='https' or parsed.hostname not in HOSTS or parsed.username or parsed.password or parsed.port not in (None,443):
        raise ValueError('Xendit returned an unexpected checkout URL.')
    return value

class GatewayError(ValueError):
    def __init__(self, message, rejected=False):
        super().__init__(message)
        self.rejected=rejected

def gateway(method, session_id=None, payload=None):
    key,_,_=settings()
    if session_id and not SESSION_RE.fullmatch(session_id):
        raise ValueError('Invalid Xendit session ID.')
    try:
        response=requests.request(method,API+('/'+session_id if session_id else ''),auth=(key,''),json=payload,timeout=(5,20),allow_redirects=False)
    except requests.RequestException as exc:
        raise GatewayError('Xendit is temporarily unreachable. Check the order before retrying.') from exc
    if response.status_code not in (200,201):
        raise GatewayError(f'Xendit returned HTTP {response.status_code}. Check the dashboard and API configuration.',response.status_code in (400,401,403,404,422))
    try:
        data=response.json()
    except ValueError as exc:
        raise GatewayError('Unexpected Xendit response. Check the dashboard before retrying.') from exc
    if not isinstance(data,dict):
        raise GatewayError('Unexpected Xendit response.')
    return data

def verify_and_update(db, local, remote, expected_id=None):
    """Only accept matching data read from Xendit using the secret API key."""
    sid=remote.get('payment_session_id')
    if not isinstance(sid,str) or not SESSION_RE.fullmatch(sid):
        raise ValueError('Invalid session identifier.')
    if (expected_id and expected_id!=sid) or (local['session_id'] and local['session_id']!=sid):
        raise ValueError('Session identifier mismatch.')
    if (remote.get('reference_id')!=local['reference'] or remote.get('amount')!=local['amount']
        or remote.get('currency')!=local['currency'] or remote.get('session_type')!='PAY'
        or remote.get('mode')!='PAYMENT_LINK'):
        raise ValueError('Xendit order details do not match.')
    status=remote.get('status')
    payment_id=remote.get('payment_id')
    url=None
    if status=='COMPLETED':
        if not isinstance(payment_id,str) or not payment_id.startswith('py-'):
            raise ValueError('Payment not yet confirmed by Xendit.')
        new='paid'
    elif status=='ACTIVE':
        new='pending'; url=checkout_url(remote.get('payment_link_url'))
        payment_id=None
    elif status in ('EXPIRED','CANCELED','CANCELLED'):
        new='expired' if status=='EXPIRED' else 'cancelled'
        payment_id=None
    else:
        raise ValueError('Unknown Xendit status; no license unlocked.')
    # Paid orders are immutable; terminal states cannot be regressed by a stale response.
    db.execute("""UPDATE cf_xendit_orders SET session_id=?, checkout_url=COALESCE(?,checkout_url),
        status=?, payment_id=?, updated_at=CURRENT_TIMESTAMP WHERE reference=?
        AND status IN ('creating','pending') AND (session_id IS NULL OR session_id=?)""",
        (sid,url,new,payment_id,local['reference'],sid))
    db.commit()
    return order(db,local['reference'])

def refresh(db, local, session_id=None):
    sid=session_id or local['session_id']
    if not sid:
        raise ValueError('Checkout creation is uncertain. Ask the administrator to reconcile the Xendit session before paying again.')
    return verify_and_update(db,local,gateway('GET',sid),sid)

def begin(db,sid,design,user):
    """Return an existing or newly reserved order. Never duplicate uncertain requests."""
    if design not in DESIGNS or not DESIGNS[design].premium:
        raise ValueError('Select a premium design.')
    ensure_payments(db);db.commit()
    _,_,base=settings()
    db.execute('BEGIN IMMEDIATE')
    try:
        row=db.execute("""SELECT * FROM cf_xendit_orders WHERE seminar_id=? AND design_id=? AND mode=?
            AND status IN ('creating','pending','paid')""",(sid,design,mode())).fetchone()
        if row:
            db.commit()
            return dict(row)
        ref='cf-'+uuid4().hex
        db.execute("""INSERT INTO cf_xendit_orders(reference,seminar_id,user_id,design_id,amount,currency,mode,status)
            VALUES(?,?,?,?,?,?,?,'creating')""",(ref,sid,user['id'],design,PRICE,CURRENCY,mode()))
        db.commit()
    except Exception:
        db.rollback();raise
    local=order(db,ref)
    return_url=base+'/premium-orders/'+ref
    payload={'reference_id':ref,'session_type':'PAY','mode':'PAYMENT_LINK','amount':PRICE,
             'currency':CURRENCY,'country':'PH','capture_method':'AUTOMATIC','locale':'en',
             'description':f'CertiFlow premium design {design} for seminar {sid}',
             'success_return_url':return_url,'cancel_return_url':return_url}
    try:
        return verify_and_update(db,local,gateway('POST',payload=payload))
    except GatewayError as exc:
        if exc.rejected:
            db.execute("UPDATE cf_xendit_orders SET status='failed',updated_at=CURRENT_TIMESTAMP WHERE reference=? AND status='creating'",(ref,))
            db.commit()
        else:
            # Timeout may have created a session; preserve order for dashboard reconciliation.
            return order(db,ref)
        raise
