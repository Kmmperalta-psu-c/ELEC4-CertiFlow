"""Small roster import helpers. The existing six-stage pipeline issues PDFs."""
import csv
import io
from .storage import valid_email

MAX_ROWS = 200
MAX_BATCH = 20
MAX_CSV_BYTES = 1_000_000

def parse_roster(raw):
    if len(raw) > MAX_CSV_BYTES:
        raise ValueError('CSV must be at most 1 MB.')
    try:
        reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
        if reader.fieldnames != ['name', 'email']:
            raise ValueError('Use exactly the CSV headers name,email.')
        rows, seen, duplicates = [], set(), 0
        for i, row in enumerate(reader, 2):
            if i > MAX_ROWS + 1:
                raise ValueError('Import up to 200 participants at a time.')
            name = ' '.join((row.get('name') or '').split())
            email = (row.get('email') or '').strip().lower()
            if None in row or not 2 <= len(name) <= 120 or not valid_email(email):
                raise ValueError(f'Invalid name or email in CSV row {i}. Nothing imported.')
            if email in seen:
                duplicates += 1
                continue
            seen.add(email)
            rows.append((name, email))
        if not rows:
            raise ValueError('Enter at least one participant.')
        return rows, duplicates
    except (UnicodeError, csv.Error) as exc:
        raise ValueError('Upload a valid UTF-8 CSV file.') from exc

def manual_roster(name,email):
    s=io.StringIO(newline=''); writer=csv.writer(s); writer.writerow(['name','email']);writer.writerow([name,email]);return parse_roster(s.getvalue().encode('utf-8'))

def add_pending(db,seminar_id,rows):
    count=0
    for name,email in rows:
        cursor=db.execute('INSERT INTO participants(seminar_id,full_name,email,attendance_status) VALUES(?,?,?,\'pending\') ON CONFLICT(seminar_id,email) DO NOTHING',(seminar_id,name,email))
        count+=cursor.rowcount
    return count

def roster(db,seminar_id):
    return db.execute('SELECT p.id,p.full_name,p.email,p.attendance_status,c.id AS certificate_id,c.certificate_code,c.status AS certificate_status FROM participants p LEFT JOIN certificates c ON c.participant_id=p.id WHERE p.seminar_id=? ORDER BY p.full_name,p.id',(seminar_id,)).fetchall()

def selected_ids(values):
    if not values or len(values)>MAX_BATCH:
        raise ValueError(f'Select 1 to {MAX_BATCH} participants at a time.')
    try: ids=[int(x) for x in values]
    except (TypeError,ValueError) as exc:raise ValueError('Invalid participant selection.') from exc
    if any(x<=0 for x in ids) or len(set(ids))!=len(ids):raise ValueError('Invalid participant selection.')
    return ids

def eligible_rows(db,seminar_id,ids,action):
    by_id={p['id']:p for p in roster(db,seminar_id)}
    rows=[]
    for pid in ids:
        p=by_id.get(pid)
        if p is None: raise ValueError('Participant does not belong to this seminar.')
        if action=='confirm':
            if p['attendance_status']!='pending' or p['certificate_id'] is not None:raise ValueError('Select only pending participants without certificates.')
        elif action=='generate':
            if p['attendance_status']!='attended' or p['certificate_id'] is not None:raise ValueError('Select only attended participants without certificates.')
        else:raise ValueError('Invalid action.')
        rows.append(p)
    return rows
