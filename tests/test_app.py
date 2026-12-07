import unittest
from app import create_app

class AppTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_home(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'CertiFlow', response.data)

    def test_health(self):
        response = self.client.get('/api/health')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json['status'], 'ok')

    def test_not_found(self):
        self.assertEqual(self.client.get('/missing').status_code, 404)
