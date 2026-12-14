import io,sqlite3,tempfile,unittest
from collections import Counter
from pathlib import Path
import qrcode
from certiflow_additions.designs import DESIGNS,catalog,preview_svg,generate_designed
from certiflow_additions.storage import ensure_tables,issue_invite,redeem_invite,selected_design,allowed_seminar

class CatalogTests(unittest.TestCase):
    def test_150_unique_designs(self):
        self.assertEqual(len(DESIGNS),150)
        self.assertEqual(Counter(d.category for d in catalog()),{'classic':50,'modern':50,'elegant':50})
        self.assertEqual(len({preview_svg(d.id) for d in catalog()}),150)
    def test_pdf_and_qr_for_each_design(self):
        calls=[]
        def qr(code):
            calls.append(code); b=io.BytesIO();qrcode.make(code).save(b,format='PNG');b.seek(0);return b,'local'
        with tempfile.TemporaryDirectory() as tmp:
            for d in catalog():
                r=generate_designed(d.id,{'name':'Sample Student','email':'sample@example.com'},{'title':'Sample Seminar','seminar_date':'2026-12-14','venue':'Sample Venue','organizer_name':'Sample Coordinator'},tmp,qr_factory=qr)
                self.assertEqual(r['certificate_code'],calls[-1]);self.assertTrue(Path(r['file_path']).read_bytes().startswith(b'%PDF'))
            self.assertEqual(len(set(calls)),150)
    def test_all_themes_are_seminar_certificates(self):
        for d in catalog():
            svg=preview_svg(d.id)
            self.assertIn("CERTIFICATE OF PARTICIPATION",svg)
            self.assertIn("For participating in the seminar",svg)
    def test_preview_not_real_certificate(self):
        self.assertIn('SAMPLE / NOT VALID',preview_svg('modern-01'))
        self.assertIn('QR on issued',preview_svg('modern-01'))

class StorageTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:');self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript('CREATE TABLE users(id INTEGER PRIMARY KEY,full_name TEXT,email TEXT UNIQUE COLLATE NOCASE,password_hash TEXT,role TEXT,is_active INTEGER); CREATE TABLE seminars(id INTEGER PRIMARY KEY,organizer_id INTEGER REFERENCES users(id)); INSERT INTO users VALUES(1,"Admin","admin@example.com","hash","admin",1),(2,"Organizer","org@example.com","hash","organizer",1),(3,"Other","other@example.com","hash","organizer",1); INSERT INTO seminars VALUES(1,2);')
    def tearDown(self):self.db.close()
    def test_invite_one_time_role_bound(self):
        t=issue_invite(self.db,1,'new@example.com','participant',now=100);uid,role=redeem_invite(self.db,t,'New User','hashed',now=101);self.assertEqual(role,'participant');self.assertEqual(self.db.execute('SELECT email,password_hash FROM users WHERE id=?',(uid,)).fetchone(),('new@example.com','hashed'))
        with self.assertRaises(ValueError):redeem_invite(self.db,t,'Another User','hashed',now=102)
    def test_admin_role_rejected(self):
        with self.assertRaises(ValueError):issue_invite(self.db,1,'new@example.com','admin',now=100)
    def test_expired_and_duplicate_email(self):
        t=issue_invite(self.db,1,'new@example.com','organizer',now=100)
        with self.assertRaises(ValueError):redeem_invite(self.db,t,'New User','hashed',now=100+86400)
        with self.assertRaises(ValueError):issue_invite(self.db,1,'admin@example.com','participant')
    def test_reissue_invalidates_old_token(self):
        old=issue_invite(self.db,1,'new@example.com','organizer',now=100);new=issue_invite(self.db,1,'new@example.com','organizer',now=101)
        with self.assertRaises(ValueError):redeem_invite(self.db,old,'New User','hashed',now=102)
        self.assertEqual(redeem_invite(self.db,new,'New User','hashed',now=102)[1],'organizer')
    def test_design_scope_and_selection(self):
        self.assertIsNone(selected_design(self.db,1));ensure_tables(self.db);self.db.execute('INSERT INTO certiflow_template_preferences VALUES(1,"recognition-01")');self.assertEqual(selected_design(self.db,1),'elegant-01')
        self.assertTrue(allowed_seminar(self.db,1,{'id':2,'role':'organizer'}));self.assertFalse(allowed_seminar(self.db,1,{'id':3,'role':'organizer'}));self.assertFalse(allowed_seminar(self.db,1,{'id':2,'role':'participant'}))
