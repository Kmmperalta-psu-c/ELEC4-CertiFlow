"""Restricted transactional email via Brevo HTTPS. No secrets in source."""
import os, base64, re
from email.utils import getaddresses
import requests

class LiveMailError(Exception): pass

def setting(name, config=None, default=''):
    return str((config or {}).get(name) or os.getenv(name,default)).strip()

def addresses(value):
    return {x.strip().lower() for x in value.split(',') if x.strip()}

def authorized_actor(config=None):
    # Never send on startup, in seed scripts, or under public demo accounts.
    from flask import has_request_context, g
    return bool(has_request_context() and g.get('user') and g.user['role'] in ('organizer','admin') and str(g.user['email']).lower() in addresses(setting('BREVO_ALLOWED_ACTORS',config)))

def send_brevo(message, config=None, *, actor_ok=None):
    if actor_ok is None: actor_ok=authorized_actor(config)
    if not actor_ok: raise LiveMailError('Live delivery is restricted to authorized test operators.')
    to=getaddresses(message.get_all('To',[]))
    if len(to)!=1 or any(message.get_all(h) for h in ('Cc','Bcc')): raise LiveMailError('Exactly one recipient is required.')
    name,email=to[0]; email=email.lower()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) or email.split('@')[-1] in ('example.com','example.org','example.net') or email not in addresses(setting('BREVO_ALLOWED_RECIPIENTS',config)):
        raise LiveMailError('Recipient is not an authorized live test recipient.')
    key=setting('BREVO_API_KEY',config); sender=setting('BREVO_SENDER_EMAIL',config)
    if not key or not sender: raise LiveMailError('Brevo API key or verified sender is not configured.')
    body=message.get_body(preferencelist=('plain',))
    payload={'sender':{'email':sender,'name':setting('BREVO_SENDER_NAME',config,'CertiFlow')},'to':[{'email':email}],'subject':str(message['Subject']),'textContent':body.get_content() if body else ''}
    attachments=[]
    for part in message.iter_attachments():
        data=part.get_payload(decode=True) or b''
        if part.get_content_type()!='application/pdf' or len(data)>5*1024*1024: raise LiveMailError('Only PDF attachments up to 5 MB are permitted.')
        attachments.append({'name':part.get_filename() or 'certificate.pdf','content':base64.b64encode(data).decode('ascii')})
    if attachments:payload['attachment']=attachments
    try:
        response=requests.post('https://api.brevo.com/v3/smtp/email',json=payload,headers={'api-key':key,'accept':'application/json'},timeout=(3,8),allow_redirects=False)
        if response.status_code not in (200,201,202): raise LiveMailError(f'Brevo rejected the email (HTTP {response.status_code}). Check transactional logs and sender verification.')
        message_id=response.json().get('messageId')
        if not message_id: raise LiveMailError('Brevo did not return a message ID; check provider logs before retrying.')
    except (requests.RequestException,ValueError) as exc: raise LiveMailError('Brevo response unavailable; check provider logs before retrying.') from exc
    return {'status':'sent','mode':'brevo','message':'Accepted by Brevo; inbox delivery is not yet confirmed.','message_id':str(message_id)}
