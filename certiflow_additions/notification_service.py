"""Read-only notifications derived from existing committed, scoped records."""

def events(db,user):
    role=user['role']; uid=user['id']; email=user['email']
    result=[]
    if role=='participant':
        for r in db.execute('''SELECT c.id,c.certificate_code,c.generated_at,s.title FROM certificates c JOIN participants p ON p.id=c.participant_id JOIN seminars s ON s.id=p.seminar_id WHERE p.email=? COLLATE NOCASE AND c.status='generated' ORDER BY c.id DESC LIMIT 50''',(email,)):
            result.append({'key':f'certificate:{r[0]}','title':'Your certificate is ready!','message':f'{r[3]} — {r[1]}','url':f'/api/certificates/{r[0]}/download','time':r[2]})
        for r in db.execute('''SELECT p.id,s.title,p.created_at FROM participants p JOIN seminars s ON s.id=p.seminar_id WHERE p.email=? COLLATE NOCASE AND p.attendance_status='attended' ORDER BY p.id DESC LIMIT 50''',(email,)):
            result.append({'key':f'attendance:{r[0]}','title':'Attendance confirmed','message':r[1],'url':'/#participantManagement','time':r[2]})
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='certiflow_account_reviews'").fetchone():
        if role=='admin':
            for r in db.execute("SELECT u.id,u.full_name,u.role,r.requested_at FROM certiflow_account_reviews r JOIN users u ON u.id=r.user_id WHERE r.status='pending' ORDER BY u.id DESC LIMIT 50"):
                result.append({'key':f'registration:{r[0]}','title':'New registration request','message':f'{r[1]} — {r[2]}','url':'/account-approvals','time':r[3]})
        else:
            r=db.execute("SELECT status,reviewed_at FROM certiflow_account_reviews WHERE user_id=? AND status='approved'",(uid,)).fetchone()
            if r:result.append({'key':f'approved:{uid}','title':'Your account has been approved','message':'Welcome to CertiFlow.','url':'/','time':r[1] or ''})
    if role=='organizer':
        for r in db.execute('''SELECT l.id,l.status,s.title,l.created_at FROM email_logs l JOIN certificates c ON c.id=l.certificate_id JOIN participants p ON p.id=c.participant_id JOIN seminars s ON s.id=p.seminar_id WHERE s.organizer_id=? ORDER BY l.id DESC LIMIT 30''',(uid,)):
            result.append({'key':f'mail:{r[0]}','title':'Certificate email: '+r[1],'message':r[2],'url':'/#delivery','time':r[3]})
    return sorted(result,key=lambda e:e['time'] or '',reverse=True)

def ensure_reads(db):
    db.execute('CREATE TABLE IF NOT EXISTS cf_notification_reads(user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,event_key TEXT NOT NULL,PRIMARY KEY(user_id,event_key))')

def feed(db,user):
    ensure_reads(db)
    read={r[0] for r in db.execute('SELECT event_key FROM cf_notification_reads WHERE user_id=?',(user['id'],))}
    return [dict(e,unread=e['key'] not in read) for e in events(db,user)]
