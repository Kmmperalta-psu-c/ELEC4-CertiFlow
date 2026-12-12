"""Integration and security tests for CertiFlow."""

import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from werkzeug.security import generate_password_hash

from app import create_app
from database.connection import get_db, init_db


class IntegrationTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.password = "IntegrationTest123!"

        cls.password_hash = generate_password_hash(
            cls.password
        )

    def setUp(self):

        self.temp_dir = TemporaryDirectory()

        self.addCleanup(self.temp_dir.cleanup)

        self.root = Path(self.temp_dir.name)

        self.app = create_app()

        self.app.config.update(
            TESTING=True,
            SECRET_KEY="integration-test-key",
            DATABASE_PATH=self.root / "test.db",
            SESSION_COOKIE_SECURE=False,
            MAIL_MODE="preview",
            MAIL_FROM="certiflow@example.com",
            MAIL_PREVIEW_DIR=self.root / "mail_preview",
            CERTIFICATE_DIR=self.root / "generated"
        )

        self.client = self.app.test_client()

        certificate_dir = self.app.config[
            "CERTIFICATE_DIR"
        ]

        certificate_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        for filename in (
            "certificate1.pdf",
            "certificate2.pdf"
        ):

            (certificate_dir / filename).write_bytes(
                b"%PDF-1.4\nIntegration test fixture\n%%EOF"
            )

        with self.app.app_context():

            init_db()

            db = get_db()

            users = [

                (
                    1,
                    "Test Admin",
                    "admin@example.com",
                    self.password_hash,
                    "admin"
                ),

                (
                    2,
                    "Test Organizer",
                    "organizer@example.com",
                    self.password_hash,
                    "organizer"
                ),

                (
                    3,
                    "Test Participant",
                    "participant@example.com",
                    self.password_hash,
                    "participant"
                ),

                (
                    4,
                    "Other Organizer",
                    "other@example.com",
                    self.password_hash,
                    "organizer"
                )

            ]

            db.executemany(
                """
                INSERT INTO users (
                    id,
                    full_name,
                    email,
                    password_hash,
                    role
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                users
            )

            db.executemany(
                """
                INSERT INTO seminars (
                    id,
                    title,
                    venue,
                    seminar_date,
                    organizer_id,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [

                    (
                        1,
                        "Python Seminar",
                        "Test Hall",
                        "2026-12-01",
                        2,
                        "completed"
                    ),

                    (
                        2,
                        "Web Development Seminar",
                        "Test Hall",
                        "2026-12-02",
                        4,
                        "completed"
                    )

                ]
            )

            db.executemany(
                """
                INSERT INTO participants (
                    id,
                    seminar_id,
                    full_name,
                    email,
                    organization,
                    attendance_status
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [

                    (
                        1,
                        1,
                        "Test Participant",
                        "participant@example.com",
                        "Test Organization",
                        "attended"
                    ),

                    (
                        2,
                        2,
                        "Other Participant",
                        "participant2@example.com",
                        "Test Organization",
                        "attended"
                    )

                ]
            )

            db.executemany(
                """
                INSERT INTO certificates (
                    id,
                    participant_id,
                    certificate_code,
                    file_path,
                    status
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                [

                    (
                        1,
                        1,
                        "CF-TEST-001",
                        "certificate1.pdf",
                        "generated"
                    ),

                    (
                        2,
                        2,
                        "CF-TEST-002",
                        "certificate2.pdf",
                        "generated"
                    )

                ]
            )

            db.commit()

    def login(self, email):

        self.client.get("/login")

        with self.client.session_transaction() as session:

            token = session["_csrf_token"]

        response = self.client.post(
            "/login",
            data={
                "email": email,
                "password": self.password,
                "csrf_token": token
            }
        )

        self.assertEqual(response.status_code, 302)

        self.client.get("/")

        with self.client.session_transaction() as session:

            self.assertIn("user_id", session)

    def csrf_headers(self):

        self.client.get("/")

        with self.client.session_transaction() as session:

            token = session["_csrf_token"]

        return {
            "X-CSRF-Token": token
        }

    # ARCHITECTURE PAGE TESTS

    def test_architecture_page_available(self):

        response = self.client.get("/architecture")

        self.assertEqual(
            response.status_code,
            200
        )

    def test_architecture_contains_core_components(self):

        response = self.client.get("/architecture")

        self.assertIn(
            b"System Architecture",
            response.data
        )

        self.assertIn(
            b"SQLite",
            response.data
        )

        self.assertIn(
            b"Six-Stage Data Pipeline",
            response.data
        )

    def test_architecture_contributors(self):

        response = self.client.get("/architecture")

        for name in (

            "Kristine Mae Peralta",
            "Mica Danielle Soriano",
            "Maricris Panuyas",
            "Mary Rose Purugganan"

        ):

            self.assertIn(
                name.encode(),
                response.data
            )

    def test_dashboard_architecture_navigation(self):

        self.login("admin@example.com")

        response = self.client.get("/")

        self.assertIn(
            b'href="/architecture"',
            response.data
        )

    # AUTHENTICATION AND PERMISSIONS

    def test_email_api_requires_login(self):

        response = self.client.get(
            "/api/email/certificates"
        )

        self.assertEqual(
            response.status_code,
            401
        )

    def test_email_logs_require_login(self):

        response = self.client.get(
            "/api/email/logs"
        )

        self.assertEqual(
            response.status_code,
            401
        )

    def test_participant_email_access_denied(self):

        self.login("participant@example.com")

        response = self.client.get(
            "/api/email/certificates"
        )

        self.assertEqual(
            response.status_code,
            403
        )

    def test_admin_can_view_all_certificates(self):

        self.login("admin@example.com")

        response = self.client.get(
            "/api/email/certificates"
        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertEqual(
            len(response.get_json()["certificates"]),
            2
        )

    def test_organizer_can_only_view_own_certificates(self):

        self.login("organizer@example.com")

        response = self.client.get(
            "/api/email/certificates"
        )

        records = response.get_json()["certificates"]

        self.assertEqual(
            len(records),
            1
        )

        self.assertEqual(
            records[0]["id"],
            1
        )

    def test_organizer_cannot_send_other_certificate(self):

        self.login("organizer@example.com")

        response = self.client.post(
            "/api/email/send/2",
            headers=self.csrf_headers()
        )

        self.assertEqual(
            response.status_code,
            400
        )

        self.assertEqual(
            response.get_json()["status"],
            "failed"
        )

    def test_email_csrf_protection(self):

        self.login("admin@example.com")

        response = self.client.post(
            "/api/email/send/1"
        )

        self.assertEqual(
            response.status_code,
            400
        )

    # EMAIL INTEGRATION TESTS

    def test_single_email_preview(self):

        self.login("admin@example.com")

        response = self.client.post(
            "/api/email/send/1",
            headers=self.csrf_headers()
        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertEqual(
            response.get_json()["status"],
            "pending"
        )

        previews = list(
            self.app.config[
                "MAIL_PREVIEW_DIR"
            ].glob("*.eml")
        )

        self.assertEqual(
            len(previews),
            1
        )

    def test_batch_email_processing(self):

        self.login("admin@example.com")

        response = self.client.post(
            "/api/email/send-batch",
            json={
                "certificate_ids": [1, 2]
            },
            headers=self.csrf_headers()
        )

        self.assertEqual(
            response.status_code,
            200
        )

        result = response.get_json()

        self.assertEqual(result["total"], 2)
        self.assertEqual(result["pending"], 2)
        self.assertEqual(result["sent"], 0)
        self.assertEqual(result["failed"], 0)

        with self.app.app_context():

            count = get_db().execute(
                "SELECT COUNT(*) FROM email_logs"
            ).fetchone()[0]

            self.assertEqual(count, 2)

    def test_batch_invalid_certificate_ids(self):

        self.login("admin@example.com")

        response = self.client.post(
            "/api/email/send-batch",
            json={
                "certificate_ids": ["invalid", -1]
            },
            headers=self.csrf_headers()
        )

        self.assertEqual(
            response.status_code,
            400
        )

    def test_duplicate_successful_delivery_blocked(self):

        self.login("admin@example.com")

        with self.app.app_context():

            db = get_db()

            db.execute(
                """
                INSERT INTO email_logs (
                    certificate_id,
                    recipient_email,
                    subject,
                    status
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    1,
                    "participant@example.com",
                    "Test certificate",
                    "sent"
                )
            )

            db.commit()

        response = self.client.post(
            "/api/email/send/1",
            headers=self.csrf_headers()
        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertEqual(
            response.get_json()["status"],
            "skipped"
        )


if __name__ == "__main__":

    unittest.main()
