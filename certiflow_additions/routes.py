"""Registration and gallery routes using existing CertiFlow session/CSRF rules."""
from flask import Blueprint, abort, g, render_template, request, redirect, url_for, flash, Response, jsonify
from database.connection import get_db
from routes.auth import csrf_token, validate_csrf, role_required
from .designs import catalog, DESIGNS, PALETTES, preview_svg
from .storage import ensure_tables, selected_design, allowed_seminar
from .approvals import request_account, review_account, review_list, review_status, assign_seminar
import re

additions_bp=Blueprint('cf_additions',__name__,template_folder='templates')

@additions_bp.get('/certificate-designs')
@role_required('organizer')
def gallery():
    db=get_db(); category=request.args.get('category','classic')
    if category not in PALETTES: abort(404)
    seminars=db.execute('SELECT id,title FROM seminars WHERE organizer_id=? ORDER BY id DESC',(g.user['id'],)).fetchall()
    seminar_id=request.args.get('seminar_id',type=int)
    if seminar_id is None and seminars: seminar_id=seminars[0]['id']
    if seminar_id is not None and not allowed_seminar(db,seminar_id,g.user): abort(403)
    chosen=selected_design(db,seminar_id) if seminar_id is not None else None
    return render_template('cf_gallery.html',designs=catalog(category),category=category,seminars=seminars,seminar_id=seminar_id,chosen=chosen,csrf=csrf_token())

@additions_bp.get('/certificate-designs/preview/<design_id>.svg')
@role_required('organizer')
def preview(design_id):
    if design_id not in DESIGNS: abort(404)
    sid=request.args.get("seminar_id",type=int); seminar=None
    if sid is not None:
        db=get_db()
        if not allowed_seminar(db,sid,g.user):abort(403)
        seminar=dict(db.execute("SELECT title,seminar_date,venue FROM seminars WHERE id=?",(sid,)).fetchone())
    return Response(preview_svg(design_id,seminar),mimetype='image/svg+xml',headers={'X-Content-Type-Options':'nosniff','Cache-Control':'private, max-age=3600'})

@additions_bp.post('/certificate-designs/select')
@role_required('organizer')
def select_design():
    validate_csrf(); db=get_db(); seminar_id=request.form.get('seminar_id',type=int); design=request.form.get('design_id',''); category=request.form.get('category','classic')
    if seminar_id is None or not allowed_seminar(db,seminar_id,g.user): abort(403)
    if design!='classic' and design not in DESIGNS: abort(400)
    if category not in PALETTES: abort(400)
    ensure_tables(db)
    from .premium import request_payment
    try:
        if not request_payment(db,seminar_id,design,request.form):
            flash('Payment pending admin verification. Select the design again after approval.','success')
            return redirect(url_for('cf_additions.gallery',category=category,seminar_id=seminar_id))
    except ValueError as exc:
        db.rollback();flash(str(exc),'error');return redirect(url_for('cf_additions.gallery',category=category,seminar_id=seminar_id))
    if design=='classic': db.execute('DELETE FROM certiflow_template_preferences WHERE seminar_id=?',(seminar_id,))
    else: db.execute('INSERT INTO certiflow_template_preferences(seminar_id,design_id) VALUES(?,?) ON CONFLICT(seminar_id) DO UPDATE SET design_id=excluded.design_id',(seminar_id,design))
    db.commit(); flash('Design saved. It will apply to future certificates for this seminar.','success')
    return redirect(url_for('cf_additions.gallery',category=category,seminar_id=seminar_id))

@additions_bp.route('/registration-invites',methods=['GET','POST'])
@role_required('admin')
def invites():
    # Existing bookmarks remain usable; new registrations no longer require invitations.
    return redirect(url_for('cf_additions.approvals'),code=303)

@additions_bp.route('/account-approvals',methods=['GET','POST'])
@role_required('admin')
def approvals():
    db=get_db()
    if request.method=='POST':
        validate_csrf()
        uid=request.form.get('user_id',type=int)
        try:
            if uid is None:raise ValueError('Select a registration request.')
            decision=request.form.get('decision','')
            review_account(db,uid,g.user['id'],decision,request.form.get('identity_checked')=='yes')
            flash('Registration '+decision+'.','success')
            try:
                from .auto_delivery import after_approval
                notice=after_approval(db,uid,decision)
                if notice:flash('Account notification email: '+notice+'.','success' if notice=='sent' else 'error')
            except Exception:
                db.rollback();flash('Account review saved; notification email could not be confirmed.','error')
        except ValueError as exc:flash(str(exc),'error')
        return redirect(url_for('cf_additions.approvals'),code=303)
    response=Response(render_template('cf_approvals.html',rows=review_list(db),csrf=csrf_token()))
    response.headers['Cache-Control']='no-store';return response

@additions_bp.route('/seminar-assignments',methods=['GET','POST'])
@role_required('admin')
def assignments():
    db=get_db()
    if request.method=='POST':
        validate_csrf()
        try:
            sid=request.form.get('seminar_id',type=int);oid=request.form.get('organizer_id',type=int)
            if sid is None or oid is None or request.form.get('confirm_assignment')!='yes':raise ValueError('Select a seminar and organizer and confirm assignment.')
            assign_seminar(db,sid,oid,g.user['id']);flash('Seminar assignment saved. Existing certificates are unchanged.','success')
        except ValueError as exc:flash(str(exc),'error')
        return redirect(url_for('cf_additions.assignments'),code=303)
    seminars=db.execute('SELECT s.id,s.title,u.full_name AS organizer_name FROM seminars s LEFT JOIN users u ON u.id=s.organizer_id ORDER BY s.id DESC').fetchall()
    organizers=db.execute("SELECT id,full_name,email FROM users WHERE role='organizer' AND is_active=1 ORDER BY full_name").fetchall()
    response=Response(render_template('cf_assignments.html',seminars=seminars,organizers=organizers,csrf=csrf_token()))
    response.headers['Cache-Control']='no-store';return response

@additions_bp.route('/register',methods=['GET','POST'])
def register():
    if g.user is not None:return redirect(url_for('home'))
    error=None
    if request.method=='POST':
        validate_csrf()
        try:
            request_account(get_db(),request.form.get('full_name',''),request.form.get('email',''),request.form.get('role',''),request.form.get('password',''),request.form.get('confirm',''))
            return redirect(url_for('cf_additions.register',submitted=1),code=303)
        except ValueError as exc:error=str(exc)
    response=Response(render_template('cf_register.html',csrf=csrf_token(),error=error,submitted=request.method=='GET' and request.args.get('submitted')=='1'))
    response.headers['Cache-Control']='no-store';return response

@additions_bp.before_app_request
def prevent_unapproved_activation():
    # The existing status endpoint must not bypass the review workflow.
    if request.method in ('PATCH','PUT','POST') and g.get('user') is not None and g.user['role']=='admin':
        match=re.fullmatch(r'/api/users/(\d+)/status/?',request.path)
        if match and review_status(get_db(),int(match.group(1))) in ('pending','rejected'):
            return jsonify(error='Use Account Approvals for self-registered accounts. Rejected accounts remain inactive.'),409

# Certificate Studio routes (registered on the same blueprint).
from . import studio

from . import notify_routes

@additions_bp.route('/premium-payments',methods=['GET','POST'])
@role_required('admin')
def premium_payments():
    from .premium import ensure_payments
    db=get_db();ensure_payments(db)
    if request.method=='POST':
        validate_csrf()
        decision=request.form.get('decision')
        if decision not in ('approved','rejected'):abort(400)
        db.execute("UPDATE cf_design_payments SET status=? WHERE seminar_id=? AND design_id=? AND status='pending'",(decision,request.form.get('seminar_id',type=int),request.form.get('design_id')))
        db.commit();return redirect(url_for('cf_additions.premium_payments'))
    rows=db.execute('SELECT p.*,s.title FROM cf_design_payments p JOIN seminars s ON s.id=p.seminar_id ORDER BY p.status').fetchall()
    return render_template('cf_payments.html',rows=rows,csrf=csrf_token())
