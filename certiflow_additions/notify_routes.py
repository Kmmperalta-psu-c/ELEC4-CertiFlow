"""Authenticated notifications and scoped signature upload endpoints."""
from flask import abort, g, jsonify, request, redirect, url_for, flash, Response, render_template
from database.connection import get_db
from routes.auth import csrf_token, validate_csrf, role_required
from .routes import additions_bp
from .notification_service import feed
from .signatures import normalize,ensure,get_signature,MAX_BYTES
from .storage import allowed_seminar

@additions_bp.get('/api/cf-notifications')
@role_required('admin','organizer','participant')
def notification_feed():
    response=jsonify(feed(get_db(),g.user));response.headers['Cache-Control']='no-store';return response

@additions_bp.route('/notifications',methods=['GET','POST'])
@role_required('admin','organizer','participant')
def notifications():
    db=get_db();items=feed(db,g.user)
    if request.method=='POST':
        validate_csrf();db.executemany('INSERT OR IGNORE INTO cf_notification_reads(user_id,event_key) VALUES(?,?)',[(g.user['id'],e['key']) for e in items]);db.commit();return redirect(url_for('cf_additions.notifications'),code=303)
    return Response(render_template('cf_notifications.html',items=items,csrf=csrf_token()),headers={'Cache-Control':'no-store'})

@additions_bp.route('/certificate-studio/signature/<int:sid>',methods=['GET','POST'])
@role_required('organizer')
def signature(sid):
    db=get_db()
    if not allowed_seminar(db,sid,g.user):abort(403)
    if request.method=='GET':
        data=get_signature(db,sid)
        if not data:abort(404)
        return Response(data,mimetype='image/png',headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
    validate_csrf()
    try:
        ensure(db)
        if request.form.get('remove')=='yes':db.execute('DELETE FROM cf_seminar_signatures WHERE seminar_id=?',(sid,));flash('Signature removed for future certificates.','success')
        else:
            if request.form.get('authorized')!='yes':raise ValueError('Confirm permission to use the coordinator signature.')
            upload=request.files.get('signature');data=normalize(upload.stream.read(MAX_BYTES+1) if upload else b'')
            db.execute('INSERT INTO cf_seminar_signatures VALUES(?,?) ON CONFLICT(seminar_id) DO UPDATE SET image=excluded.image',(sid,data));flash('Signature saved for future certificates.','success')
        db.commit()
    except ValueError as exc:db.rollback();flash(str(exc),'error')
    return redirect(url_for('cf_additions.studio',seminar_id=sid),code=303)
