"""Send only newly issued certificates after pipeline commit, bounded live demo mode."""
from .live_mail import setting,addresses,authorized_actor

def after_generation(db,result,generated):
    from flask import has_request_context,current_app,g
    if not has_request_context():return
    cfg=current_app.config
    if setting('MAIL_MODE',cfg,'preview')!='brevo' or setting('AUTO_SEND_CERTIFICATES',cfg).lower()!='true' or not authorized_actor(cfg) or g.user['role']!='organizer':return
    from services.email_service import create_certificate_email,deliver_email
    summary={'sent':0,'failed':0,'skipped':0}
    result['automatic_email']=summary
    allowed=addresses(setting('BREVO_ALLOWED_RECIPIENTS',cfg)); attempted=0
    for item in generated:
        code=item.get('certificate_code')
        if not code:summary['skipped']+=1;continue
        row=db.execute('''SELECT c.id,c.certificate_code,c.file_path,p.full_name,p.email,s.title FROM certificates c JOIN participants p ON p.id=c.participant_id JOIN seminars s ON s.id=p.seminar_id WHERE c.certificate_code=? AND c.status='generated' AND s.organizer_id=?''',(code,g.user['id'])).fetchone()
        if not row or row[4].lower() not in allowed or attempted>=5:summary['skipped']+=1;continue
        if db.execute("SELECT 1 FROM email_logs WHERE certificate_id=? AND status='sent'",(row[0],)).fetchone():summary['skipped']+=1;continue
        # Durable claim prevents duplicate automatic requests; manual retry remains available.
        db.execute('CREATE TABLE IF NOT EXISTS cf_auto_email_claims(certificate_id INTEGER PRIMARY KEY REFERENCES certificates(id) ON DELETE CASCADE)')
        claim=db.execute('INSERT OR IGNORE INTO cf_auto_email_claims VALUES(?)',(row[0],));db.commit()
        if not claim.rowcount:summary['skipped']+=1;continue
        attempted+=1;subject='Certificate of Participation - '+row[5]
        try:
            msg=create_certificate_email({'name':row[3],'email':row[4]},{'title':row[5]},{'certificate_code':row[1],'file_path':row[2]},setting('BREVO_SENDER_EMAIL',cfg))
            response=deliver_email(msg,cfg);status=response['status'];error=None
        except Exception:
            status='failed';error='Automatic email was not confirmed. Check Brevo transactional logs before retrying.'
        db.execute('INSERT INTO email_logs(certificate_id,recipient_email,subject,status,error_message,sent_at) VALUES(?,?,?,?,?,CASE WHEN ?=\'sent\' THEN CURRENT_TIMESTAMP ELSE NULL END)',(row[0],row[4],subject,status,error,status));db.commit()
        summary['sent' if status=='sent' else 'failed']+=1

def after_approval(db,uid,decision):
    """One attempt after administrator review, never on public unverified signup."""
    from flask import current_app
    from email.message import EmailMessage
    from .live_mail import send_brevo
    cfg=current_app.config
    if setting('MAIL_MODE',cfg,'preview')!='brevo' or not authorized_actor(cfg):return None
    row=db.execute('SELECT full_name,email,role FROM users WHERE id=?',(uid,)).fetchone()
    if not row or row[1].lower() not in addresses(setting('BREVO_ALLOWED_RECIPIENTS',cfg)):return None
    db.execute('CREATE TABLE IF NOT EXISTS cf_account_mail_attempts(user_id INTEGER NOT NULL REFERENCES users(id),decision TEXT NOT NULL,status TEXT NOT NULL,PRIMARY KEY(user_id,decision))')
    claim=db.execute("INSERT OR IGNORE INTO cf_account_mail_attempts VALUES(?,?,'pending')",(uid,decision));db.commit()
    if not claim.rowcount:return None
    msg=EmailMessage();msg['To']=row[1];msg['From']=setting('BREVO_SENDER_EMAIL',cfg);msg['Subject']='CertiFlow account '+decision
    text=f"Hello {row[0]},\n\nYour CertiFlow {row[2].title()} registration has been {decision}."
    if decision=='approved':text+=' You may now sign in at '+setting('APP_URL',cfg,'https://elec4-certiflow.onrender.com')+'.'
    msg.set_content(text+'\n\nCertiFlow Team')
    try:send_brevo(msg,cfg);status='sent'
    except Exception:status='failed'
    db.execute('UPDATE cf_account_mail_attempts SET status=? WHERE user_id=? AND decision=?',(status,uid,decision));db.commit()
    return status
