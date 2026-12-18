"""No live Xendit requests. Verify checkout orchestration using API response fixtures."""
import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from app import create_app
from database.connection import get_db, init_db
from certiflow_additions import premium
from certiflow_additions.designs import DESIGNS
from certiflow_additions.seminar_brand import brand_key, logo_path
from database.seminar_names import SEMINAR_NAMES
from certiflow_additions.storage import selected_design
from pipeline.runner import run_pipeline

class XenditTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.env=patch.dict(os.environ,{'XENDIT_MODE':'test','XENDIT_SECRET_KEY':'xnd_development_mock','XENDIT_WEBHOOK_TOKEN':'mock-token','PUBLIC_BASE_URL':'https://certiflow.example.com','ALLOW_LEGACY_PREMIUM':'false'})
        self.env.start()
        self.app=create_app(); self.app.config.update(TESTING=True,SECRET_KEY='unit-testing-only',DATABASE_PATH=Path(self.temp.name)/'test.db',CERTIFICATE_DIR=Path(self.temp.name)/'generated')
        with self.app.app_context():
            init_db(); db=get_db()
            db.executemany("INSERT INTO users(id,full_name,email,password_hash,role,is_active) VALUES(?,?,?,?,?,1)",[(1,'Organizer','o@example.test','hash','organizer'),(2,'Other','b@example.test','hash','organizer'),(3,'Admin','a@example.test','hash','admin')])
            db.execute("INSERT INTO seminars(id,title,venue,seminar_date,organizer_id,status) VALUES(1,?,?,?,1,'completed')",(SEMINAR_NAMES[0],'Hall','2026-12-18'))
            db.commit()
        self.client=self.app.test_client()
        self.login(1)
    def tearDown(self):
        self.env.stop();self.temp.cleanup()
    def login(self,uid):
        with self.client.session_transaction() as session:
            session['user_id']=uid;session['_csrf_token']='csrf'
    def select(self,design):
        return self.client.post('/certificate-designs/select',data={'csrf_token':'csrf','seminar_id':'1','category':design.split('-')[0],'design_id':design})
    def data(self,ref,status='ACTIVE',**kwargs):
        data={'payment_session_id':'ps-123456789012345678901234','reference_id':ref,'amount':99,'currency':'PHP','session_type':'PAY','mode':'PAYMENT_LINK','status':status,'payment_link_url':'https://checkout-staging.xendit.co/sessions/ps-example','payment_id':'py-test' if status=='COMPLETED' else None}
        data.update(kwargs);return data
    def create_order(self):
        def fake(method,session_id=None,payload=None):
            self.assertEqual(method,'POST');self.assertEqual(payload['amount'],99);self.assertEqual(payload['currency'],'PHP')
            self.assertEqual(payload['capture_method'],'AUTOMATIC')
            return self.data(payload['reference_id'])
        with patch.object(premium,'gateway',side_effect=fake) as mock:
            reply=self.select('classic-31')
            self.assertEqual(reply.status_code,303);self.assertIn('/premium-orders/',reply.location)
            self.assertEqual(mock.call_count,1)
            again=self.select('classic-31')
            self.assertEqual(again.location,reply.location);self.assertEqual(mock.call_count,1)
        return reply.location.rsplit('/',1)[1]
    def webhook(self,ref,token='mock-token'):
        return self.client.post('/webhooks/xendit',headers={'x-callback-token':token},json={'event':'payment_session.completed','data':{'reference_id':ref,'payment_session_id':'ps-123456789012345678901234'}})
    def test_free_and_catalog(self):
        self.assertEqual(sum(d.premium for d in DESIGNS.values()),100)
        self.assertEqual(len({brand_key(s) for s in SEMINAR_NAMES}),20)
        self.assertTrue(all(logo_path(s).is_file() for s in SEMINAR_NAMES))
        self.select('classic-01')
        with self.app.app_context():self.assertEqual(selected_design(get_db(),1),'classic-01')
        response=self.client.get('/certificate-designs?seminar_id=1')
        self.assertEqual(response.status_code,200);self.assertIn(b'Buy with Xendit',response.data)
        self.assertEqual(self.client.get('/certificate-studio?seminar_id=1').status_code,200)
    def test_checkout_not_unlocked_by_return_or_duplicate(self):
        ref=self.create_order()
        response=self.client.get('/premium-orders/'+ref+'?status=paid')
        self.assertIn(b'Continue to Xendit Checkout',response.data)
        with self.app.app_context():
            self.assertFalse(premium.unlocked(get_db(),1,'classic-31'))
            self.assertIsNone(selected_design(get_db(),1))
    def test_webhook_token_amount_and_paid(self):
        ref=self.create_order()
        with patch.object(premium,'gateway') as mock:
            self.assertEqual(self.webhook(ref,'wrong').status_code,401);mock.assert_not_called()
        with patch.object(premium,'gateway',return_value=self.data(ref,'COMPLETED',amount=1)):
            self.assertEqual(self.webhook(ref).status_code,503)
        with self.app.app_context():self.assertFalse(premium.unlocked(get_db(),1,'classic-31'))
        with patch.object(premium,'gateway',return_value=self.data(ref,'COMPLETED')) as mock:
            self.assertEqual(self.webhook(ref).status_code,204)
            self.assertEqual(self.webhook(ref).status_code,204);self.assertEqual(mock.call_count,1)
        self.client.get('/premium-orders/'+ref)
        self.select('classic-31')
        with self.app.app_context():
            self.assertTrue(premium.unlocked(get_db(),1,'classic-31'));self.assertEqual(selected_design(get_db(),1),'classic-31')
            with patch.dict(os.environ,{'XENDIT_MODE':'live'}):self.assertFalse(premium.unlocked(get_db(),1,'classic-31'))
    def test_forbidden_access_and_csrf(self):
        ref=self.create_order();self.login(2)
        self.assertEqual(self.client.get('/premium-orders/'+ref).status_code,404)
        self.assertEqual(self.select('classic-31').status_code,403)
        self.login(1)
        self.assertEqual(self.client.post('/premium-orders/'+ref).status_code,400)
        self.assertEqual(self.client.get('/premium-payments').status_code,403)
    def test_timeout_reserves_order(self):
        with patch.object(premium,'gateway',side_effect=premium.GatewayError('Timeout')) as mock:
            one=self.select('classic-31');two=self.select('classic-31')
            self.assertEqual(one.location,two.location);self.assertEqual(mock.call_count,1)
        self.assertIn(b'Checkout could not be confirmed',self.client.get(one.location).data)
    def test_admin_cannot_manual_approve(self):
        ref=self.create_order();self.login(3)
        with patch.object(premium,'gateway',return_value=self.data(ref)):
            self.client.post('/premium-payments',data={'csrf_token':'csrf','reference':ref,'decision':'approved'})
        with self.app.app_context():self.assertFalse(premium.unlocked(get_db(),1,'classic-31'))
    def test_pipeline_enforces_locked_selection(self):
        from certiflow_additions.storage import ensure_tables
        with self.app.app_context():
            db=get_db();ensure_tables(db)
            db.execute("INSERT INTO certiflow_template_preferences VALUES(1,'classic-31')");db.commit()
            with self.assertRaisesRegex(ValueError,'Xendit'):
                run_pipeline(db,1,'not-needed.csv',self.temp.name)
    def test_missing_configuration_blocks_checkout(self):
        with patch.dict(os.environ,{'XENDIT_SECRET_KEY':''}),patch.object(premium,'gateway') as mock:
            res=self.select('classic-31')
            self.assertIn('/certificate-designs',res.location);mock.assert_not_called()
        with self.app.app_context():self.assertFalse(premium.unlocked(get_db(),1,'classic-31'))

if __name__=='__main__':unittest.main()
