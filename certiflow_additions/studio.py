"""One workspace for selecting designs, attendance and existing pipeline execution."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from flask import abort, current_app, flash, g, redirect, render_template, request, url_for
from database.connection import get_db
from routes.auth import csrf_token, validate_csrf, role_required
from .routes import additions_bp
from .signatures import get_signature
from .designs import catalog, DESIGNS, PALETTES
from .storage import allowed_seminar, ensure_tables, selected_design
from .studio_helpers import (MAX_BATCH,MAX_CSV_BYTES,parse_roster,manual_roster,add_pending,roster,selected_ids,eligible_rows)

@additions_bp.route('/certificate-studio',methods=['GET','POST'])
@role_required('organizer')
def studio():
    db=get_db()
    seminars=db.execute("SELECT id,title,seminar_date,venue,status FROM seminars WHERE organizer_id=? AND status!='cancelled' ORDER BY id DESC",(g.user['id'],)).fetchall()
    values=request.form if request.method=='POST' else request.args
    seminar_id=values.get('seminar_id',type=int)
    category=values.get('category','classic')
    if category not in PALETTES:abort(400)
    if seminar_id is None and seminars and request.method=='GET':seminar_id=seminars[0]['id']
    if seminar_id is not None and not allowed_seminar(db,seminar_id,g.user):abort(403)
    seminar=next((s for s in seminars if s['id']==seminar_id),None)
    if seminar_id is not None and seminar is None:abort(400)
    if request.method=='POST':
        validate_csrf()
        if seminar is None:abort(400)
        action=values.get('action')
        try:
            if action=='design':
                design=values.get('design_id','')
                if design not in DESIGNS or DESIGNS[design].category!=category:raise ValueError('Choose a design in this theme.')
                from .premium import begin, unlocked
                if not unlocked(db,seminar_id,design):
                    payment=begin(db,seminar_id,design,g.user)
                    return redirect(url_for('cf_additions.payment_order',ref=payment['reference']),code=303)
                ensure_tables(db)
                db.execute('INSERT INTO certiflow_template_preferences(seminar_id,design_id) VALUES(?,?) ON CONFLICT(seminar_id) DO UPDATE SET design_id=excluded.design_id',(seminar_id,design))
                db.commit();flash('Design saved. It applies to new certificates only.','success')
            elif action in ('manual','import'):
                if action=='manual':rows,duplicates=manual_roster(values.get('name',''),values.get('email',''))
                else:
                    upload=request.files.get('file')
                    if not upload or not (upload.filename or '').lower().endswith('.csv'):raise ValueError('Choose a CSV file.')
                    rows,duplicates=parse_roster(upload.stream.read(MAX_CSV_BYTES+1))
                count=add_pending(db,seminar_id,rows);db.commit()
                flash(f'Added {count} pending participant(s); skipped {len(rows)-count+duplicates} duplicate(s). Confirm actual attendance before generation.','success')
            elif action=='confirm':
                ids=selected_ids(values.getlist('participant_ids'))
                if values.get('confirm_attendance')!='yes':raise ValueError('Confirm that the selected participants actually attended.')
                db.execute('BEGIN IMMEDIATE')
                eligible_rows(db,seminar_id,ids,'confirm')
                for pid in ids:db.execute("UPDATE participants SET attendance_status='attended' WHERE id=? AND seminar_id=? AND attendance_status='pending'",(pid,seminar_id))
                db.commit();flash(f'Confirmed attendance for {len(ids)} participant(s).','success')
            elif action=='generate':
                ids=selected_ids(values.getlist('participant_ids'))
                chosen=selected_design(db,seminar_id)
                if chosen not in DESIGNS:raise ValueError('Save a certificate design first.')
                if values.get('design_snapshot')!=chosen:raise ValueError('The seminar design changed. Review the current design first.')
                from .premium import unlocked
                if not unlocked(db,seminar_id,chosen):raise ValueError('Unlock this premium design before generating.')
                rows=eligible_rows(db,seminar_id,ids,'generate')
                # The real runner validates, deduplicates and checks eligibility again.
                from pipeline.runner import run_pipeline
                output_dir=Path(current_app.config['CERTIFICATE_DIR'])
                with TemporaryDirectory(prefix='certiflow-studio-') as tmp:
                    path=Path(tmp)/'studio-participants.csv'
                    with path.open('w',encoding='utf-8',newline='') as f:
                        writer=csv.writer(f);writer.writerow(['name','email']);writer.writerows((p['full_name'],p['email']) for p in rows)
                    result=run_pipeline(db,seminar_id,path,output_dir)
                flash(f"Pipeline run #{result.get('run_id','?')}: {result.get('certificates_generated',0)} new certificate(s), {result.get('skipped_records',0)} skipped. Check results and Pipeline Monitoring.",'success' if result.get('status')=='completed' else 'error')
                if result.get('automatic_email'):
                    m=result['automatic_email'];flash(f"Automatic email: {m['sent']} accepted, {m['failed']} failed, {m['skipped']} skipped. Check Email Delivery logs and recipient inbox.",'success' if not m['failed'] else 'error')
                if result.get('automatic_email_error'):flash(result['automatic_email_error'],'error')
            else:abort(400)
        except ValueError as exc:
            db.rollback();flash(str(exc),'error')
        except Exception:
            db.rollback();current_app.logger.exception('Certificate Studio operation failed');flash('Operation failed. Check the server log and Pipeline Monitoring before retrying.','error')
        return redirect(url_for('cf_additions.studio',seminar_id=seminar_id,category=category),code=303)
    records=roster(db,seminar_id) if seminar else []
    chosen=selected_design(db,seminar_id) if seminar else None
    from .premium import licenses, PRICE, mode, unlocked
    from .seminar_brand import brand_key
    response=current_app.make_response(render_template('cf_studio.html',seminars=seminars,seminar=seminar,category=category,designs=catalog(category),chosen=chosen,chosen_design=DESIGNS.get(chosen),records=records,owned=licenses(db,seminar_id),price=PRICE,payment_mode=mode(),brand_key=brand_key,can_generate=bool(chosen and unlocked(db,seminar_id,chosen)),csrf=csrf_token(),max_batch=MAX_BATCH,signature_exists=bool(get_signature(db,seminar_id)) if seminar else False))
    response.headers['Cache-Control']='no-store'
    return response
