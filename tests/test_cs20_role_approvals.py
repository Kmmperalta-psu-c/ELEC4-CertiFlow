import sqlite3, unittest
from unittest.mock import patch
from flask import Flask,g,redirect,url_for,session,jsonify
from jinja2 import DictLoader
from werkzeug.security import check_password_hash,generate_password_hash
from certiflow_additions.approvals import request_account,review_account,review_status,assign_seminar

SCHEMA='''CREATE TABLE users(id INTEGER PRIMARY KEY,full_name TEXT NOT NULL,email TEXT UNIQUE COLLATE NOCASE,password_hash TEXT NOT NULL,role TEXT,is_active INTEGER NOT NULL DEFAULT 1); CREATE TABLE seminars(id INTEGER PRIMARY KEY,title TEXT,organizer_id INTEGER,seminar_date TEXT,venue TEXT,status TEXT);'''
class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:');self.db.row_factory=sqlite3.Row;self.db.execute('PRAGMA foreign_keys=ON');self.db.executescript(SCHEMA)
        for id,role in [(1,'admin'),(2,'organizer'),(3,'participant')]:
            self.db.execute('INSERT INTO users VALUES(?,?,?,?,?,1)',(id,role,role+'@example.com',generate_password_hash('SamplePass123!'),role))
        self.db.execute("INSERT INTO seminars VALUES(1,'Sample seminar',1,'2026-12-01','Room','completed')");self.db.commit()
    def tearDown(self):self.db.close()
    def signup(self,role='organizer',email='sample@example.com'):
        return request_account(self.db,'Sample User',email,role,'SamplePass123!','SamplePass123!')
    def test_both_roles_pending_and_password_hashed(self):
        for role in ('organizer','participant'):
            uid=self.signup(role,role+'-new@example.com');row=self.db.execute('SELECT * FROM users WHERE id=?',(uid,)).fetchone();self.assertEqual((row['role'],row['is_active'],review_status(self.db,uid)),(role,0,'pending'));self.assertTrue(check_password_hash(row['password_hash'],'SamplePass123!'))
    def test_public_admin_rejected(self):
        with self.assertRaises(ValueError):self.signup('admin')
    def test_duplicate_and_case_insensitive_email(self):
        self.signup()
        with self.assertRaises(ValueError):self.signup(email='SAMPLE@example.com')
    def test_invalid_email_and_password(self):
        with self.assertRaises(ValueError):self.signup(email='invalid')
        with self.assertRaises(ValueError):request_account(self.db,'Sample User','new@example.com','participant','abcdefghijk','different')
    def test_approve_requires_admin_and_identity_check(self):
        uid=self.signup()
        for reviewer,confirmed in [(2,True),(1,False)]:
            with self.assertRaises(ValueError):review_account(self.db,uid,reviewer,'approved',confirmed)
        self.assertEqual(review_status(self.db,uid),'pending');review_account(self.db,uid,1,'approved',True);self.assertEqual(review_status(self.db,uid),'approved');self.assertEqual(self.db.execute('SELECT is_active FROM users WHERE id=?',(uid,)).fetchone()[0],1)
    def test_reject_and_prevent_reactivation(self):
        uid=self.signup();review_account(self.db,uid,1,'rejected')
        self.assertEqual(review_status(self.db,uid),'rejected')
        with self.assertRaises(sqlite3.IntegrityError):self.db.execute('UPDATE users SET is_active=1 WHERE id=?',(uid,))
        self.db.rollback()
        with self.assertRaises(ValueError):review_account(self.db,uid,1,'approved',True)
    def test_pending_activation_trigger_and_existing_accounts(self):
        uid=self.signup()
        with self.assertRaises(sqlite3.IntegrityError):self.db.execute('UPDATE users SET is_active=1 WHERE id=?',(uid,))
        self.db.rollback();self.db.execute('UPDATE users SET is_active=1 WHERE id=2');self.db.commit();self.assertIsNone(review_status(self.db,2))
    def test_assign_only_active_organizer_by_admin(self):
        uid=self.signup()
        for oid,admin in [(uid,1),(3,1),(2,3)]:
            with self.assertRaises(ValueError):assign_seminar(self.db,1,oid,admin)
        assign_seminar(self.db,1,2,1);self.assertEqual(self.db.execute('SELECT organizer_id FROM seminars').fetchone()[0],2)
    def test_web_roles_and_approval(self):
        from routes import auth,pipeline
        from certiflow_additions import routes as extra
        app=Flask(__name__);app.secret_key='isolated-test';app.testing=True;app.jinja_loader=DictLoader({'login.html':'{{ csrf_token }}'})
        app.register_blueprint(auth.auth_bp);app.register_blueprint(pipeline.pipeline_bp);app.register_blueprint(extra.additions_bp)
        @app.get('/')
        def home():return str(g.user['role']) if g.user else redirect(url_for('auth.login'))
        @app.patch('/api/users/<int:uid>/status')
        def status(uid):return jsonify(ok=True)
        with patch.object(auth,'get_db',return_value=self.db),patch.object(extra,'get_db',return_value=self.db),patch.object(pipeline,'get_db',return_value=self.db):
            client=app.test_client();self.assertEqual(client.get('/register').status_code,200)
            with client.session_transaction() as sess: token=sess['_csrf_token']
            data=dict(full_name='New Organizer',email='web@example.com',role='organizer',password='SamplePass123!',confirm='SamplePass123!',csrf_token=token)
            self.assertEqual(client.post('/register',data={**data,'csrf_token':'bad'}).status_code,400)
            self.assertEqual(client.post('/register',data={**data,'role':'admin'}).status_code,200)
            self.assertIsNone(self.db.execute("SELECT id FROM users WHERE email='web@example.com'").fetchone())
            self.assertEqual(client.post('/register',data=data).status_code,303)
            uid=self.db.execute("SELECT id FROM users WHERE email='web@example.com'").fetchone()[0]
            client.post('/login',data={'email':'web@example.com','password':'SamplePass123!','csrf_token':token})
            with client.session_transaction() as sess:self.assertNotIn('user_id',sess)
            with client.session_transaction() as sess:sess['user_id']=3;sess['_csrf_token']=token
            self.assertEqual(client.get('/account-approvals').status_code,403);self.assertEqual(client.get('/certificate-studio').status_code,403)
            with client.session_transaction() as sess:sess['user_id']=1;sess['_csrf_token']=token
            self.assertEqual(client.get('/account-approvals').status_code,200)
            self.assertEqual(client.get('/certificate-studio').status_code,403);self.assertEqual(client.get('/certificate-designs').status_code,403)
            self.assertEqual(client.post('/api/pipeline/run',headers={'X-CSRF-Token':token}).status_code,403)
            self.assertEqual(client.patch(f'/api/users/{uid}/status').status_code,409)
            self.assertEqual(client.post('/account-approvals',data={'csrf_token':token,'user_id':uid,'decision':'approved','identity_checked':'yes'}).status_code,303)
            self.assertEqual(review_status(self.db,uid),'approved')
            with client.session_transaction() as sess:sess.clear();sess['_csrf_token']=token
            self.assertEqual(client.post('/login',data={'email':'web@example.com','password':'SamplePass123!','csrf_token':token}).status_code,302)
            with client.session_transaction() as sess:self.assertEqual(sess['user_id'],uid)
