"""Checkout, authenticated refresh, and independently verified webhooks."""
import hmac
from flask import abort, current_app, flash, g, redirect, render_template, request, url_for
from database.connection import get_db
from routes.auth import role_required, csrf_token, validate_csrf
from .routes import additions_bp
from .storage import allowed_seminar
from .designs import DESIGNS
from .premium import order, refresh, settings, ensure_payments, mode, SESSION_RE

@additions_bp.route('/premium-orders/<ref>',methods=['GET','POST'])
@role_required('organizer')
def payment_order(ref):
    db=get_db(); row=order(db,ref)
    if not row or not allowed_seminar(db,row['seminar_id'],g.user):abort(404)
    if request.method=='POST':
        validate_csrf()
        if row['status'] in ('pending','creating'):
            try:refresh(db,row)
            except ValueError as exc:flash(str(exc),'error')
        return redirect(url_for('cf_additions.payment_order',ref=ref),code=303)
    seminar=db.execute('SELECT title FROM seminars WHERE id=?',(row['seminar_id'],)).fetchone()
    response=current_app.make_response(render_template('cf_checkout.html',payment=row,seminar=seminar,design=DESIGNS[row['design_id']],csrf=csrf_token()))
    response.headers['Cache-Control']='no-store'
    return response

@additions_bp.post('/webhooks/xendit')
def xendit_webhook():
    try: _,token,_=settings()
    except ValueError:return 'Not configured',503
    if not hmac.compare_digest(request.headers.get('x-callback-token','').encode(),token.encode()):abort(401)
    payload=request.get_json(silent=True)
    if not isinstance(payload,dict):abort(400)
    if payload.get('event') not in ('payment_session.completed','payment_session.expired','payment_session.canceled','payment_session.cancelled'):return '',204
    data=payload.get('data')
    if not isinstance(data,dict) or not isinstance(data.get('reference_id'),str):abort(400)
    sid=data.get('payment_session_id') or data.get('id')
    if not isinstance(sid,str) or not SESSION_RE.fullmatch(sid):abort(400)
    db=get_db(); row=order(db,data['reference_id'])
    if not row:return '',204
    if row['status']=='paid':return '',204
    # Webhook content is only a notification; independently fetch via the authenticated API.
    try:
        confirmed=refresh(db,row,sid)
        if payload['event']=='payment_session.completed' and confirmed['status']!='paid':
            return 'Payment still awaiting confirmation',503
    except ValueError:
        current_app.logger.warning('Xendit verification failed for order %s',row['reference'])
        return 'Verification not completed',503
    return '',204

@additions_bp.route('/premium-payments',methods=['GET','POST'])
@role_required('admin')
def premium_payments():
    db=get_db();ensure_payments(db)
    if request.method=='POST':
        validate_csrf(); row=order(db,request.form.get('reference',''))
        if not row:abort(404)
        if row['status'] in ('creating','pending'):
            try:
                refresh(db,row,row['session_id'] or request.form.get('session_id','').strip())
                flash('Order checked against Xendit.','success')
            except ValueError as exc:flash(str(exc),'error')
        return redirect(url_for('cf_additions.premium_payments'),code=303)
    rows=db.execute('SELECT p.*,s.title FROM cf_xendit_orders p JOIN seminars s ON s.id=p.seminar_id WHERE mode=? ORDER BY p.created_at DESC',(mode(),)).fetchall()
    response=current_app.make_response(render_template('cf_payments.html',rows=rows,csrf=csrf_token(),payment_mode=mode()))
    response.headers['Cache-Control']='no-store'
    return response
