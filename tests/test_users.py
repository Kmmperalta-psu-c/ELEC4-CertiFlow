"""Automated tests for CertiFlow User Management."""

import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from app import create_app
from database.connection import get_db, init_db


class UserManagementTests(unittest.TestCase):

    def setUp(self):

        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.app = create_app()

        self.app.config.update(
            TESTING=True,
            SECRET_KEY="user-management-test-key",
            DATABASE_PATH=Path(
                self.temp_dir.name
            ) / "test.db",
            SESSION_COOKIE_SECURE=False
        )

        with self.app.app_context():

            init_db()

            db = get_db()

            password_hash = generate_password_hash(
                "TestPassword123!"
            )

            accounts = [
                (
                    "Test Admin",
                    "admin@example.com",
                    password_hash,
                    "admin"
                ),
                (
                    "Test Organizer",
                    "organizer@example.com",
                    password_hash,
                    "organizer"
                ),
                (
                    "Test Participant",
                    "participant@example.com",
                    password_hash,
                    "participant"
                )
            ]

            db.executemany(
                """
                INSERT INTO users (
                    full_name,
                    email,
                    password_hash,
                    role
                )
                VALUES (?, ?, ?, ?)
                """,
                accounts
            )

            db.commit()

        self.client = self.app.test_client()

        self.csrf_token = "test-csrf-token"

        self.headers = {
            "X-CSRF-Token": self.csrf_token
        }


    def authenticate(self, user_id):

        with self.client.session_transaction() as session:

            session["user_id"] = user_id
            session["_csrf_token"] = self.csrf_token


    def sample_user(self, **changes):

        data = {
            "full_name": "Alex Morgan",
            "email": "alex@example.com",
            "password": "CertiFlowTest123!",
            "role": "organizer"
        }

        data.update(changes)

        return data


    # 01 - Authentication protection

    def test_unauthenticated_access_denied(self):

        response = self.client.get("/api/users")

        self.assertEqual(response.status_code, 401)


    # 02 - Organizer restriction

    def test_organizer_access_denied(self):

        self.authenticate(2)

        response = self.client.get("/api/users")

        self.assertEqual(response.status_code, 403)


    # 03 - Participant restriction

    def test_participant_access_denied(self):

        self.authenticate(3)

        response = self.client.get("/api/users")

        self.assertEqual(response.status_code, 403)


    # 04 - Admin can retrieve accounts

    def test_admin_can_list_users(self):

        self.authenticate(1)

        response = self.client.get("/api/users")

        self.assertEqual(response.status_code, 200)

        users = response.get_json()["users"]

        self.assertEqual(len(users), 3)

        for user in users:

            self.assertNotIn("password_hash", user)
            self.assertNotIn("password", user)


    # 05 - Create organizer

    def test_create_organizer(self):

        self.authenticate(1)

        response = self.client.post(
            "/api/users",
            json=self.sample_user(),
            headers=self.headers
        )

        self.assertEqual(response.status_code, 201)

        user = response.get_json()["user"]

        self.assertEqual(user["role"], "organizer")
        self.assertEqual(user["is_active"], 1)


    # 06 - Create participant

    def test_create_participant(self):

        self.authenticate(1)

        response = self.client.post(
            "/api/users",
            json=self.sample_user(
                role="participant"
            ),
            headers=self.headers
        )

        self.assertEqual(response.status_code, 201)

        self.assertEqual(
            response.get_json()["user"]["role"],
            "participant"
        )


    # 07 - Duplicate email protection

    def test_duplicate_email_rejected(self):

        self.authenticate(1)

        response = self.client.post(
            "/api/users",
            json=self.sample_user(
                email="ORGANIZER@EXAMPLE.COM"
            ),
            headers=self.headers
        )

        self.assertEqual(response.status_code, 409)


    # 08 - Invalid email protection

    def test_invalid_email_rejected(self):

        self.authenticate(1)

        response = self.client.post(
            "/api/users",
            json=self.sample_user(
                email="invalid-email"
            ),
            headers=self.headers
        )

        self.assertEqual(response.status_code, 400)


    # 09 - Required name validation

    def test_missing_name_rejected(self):

        self.authenticate(1)

        response = self.client.post(
            "/api/users",
            json=self.sample_user(
                full_name=""
            ),
            headers=self.headers
        )

        self.assertEqual(response.status_code, 400)


    # 10 - Password strength

    def test_weak_password_rejected(self):

        self.authenticate(1)

        response = self.client.post(
            "/api/users",
            json=self.sample_user(
                password="123"
            ),
            headers=self.headers
        )

        self.assertEqual(response.status_code, 400)


    # 11 - Password hashing

    def test_password_is_hashed(self):

        self.authenticate(1)

        data = self.sample_user()

        response = self.client.post(
            "/api/users",
            json=data,
            headers=self.headers
        )

        self.assertEqual(response.status_code, 201)

        with self.app.app_context():

            user = get_db().execute(
                """
                SELECT password_hash
                FROM users
                WHERE email = ?
                """,
                (data["email"],)
            ).fetchone()

            self.assertIsNotNone(user)

            self.assertNotEqual(
                user["password_hash"],
                data["password"]
            )

            self.assertTrue(
                check_password_hash(
                    user["password_hash"],
                    data["password"]
                )
            )


    # 12 - Prevent unauthorized admin creation

    def test_admin_creation_rejected(self):

        self.authenticate(1)

        response = self.client.post(
            "/api/users",
            json=self.sample_user(
                role="admin"
            ),
            headers=self.headers
        )

        self.assertEqual(response.status_code, 400)


    # 13 - CSRF protection

    def test_missing_csrf_token_rejected(self):

        self.authenticate(1)

        response = self.client.post(
            "/api/users",
            json=self.sample_user()
        )

        self.assertEqual(response.status_code, 400)


    # 14 - Activate and deactivate accounts

    def test_account_status_update(self):

        self.authenticate(1)

        response = self.client.patch(
            "/api/users/2/status",
            json={"is_active": False},
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["is_active"],
            0
        )

        # Inactive organizer loses authenticated access.

        self.authenticate(2)

        response = self.client.get("/api/users")

        self.assertEqual(response.status_code, 401)

        # Admin restores the account.

        self.authenticate(1)

        response = self.client.patch(
            "/api/users/2/status",
            json={"is_active": True},
            headers=self.headers
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.get_json()["is_active"],
            1
        )


    # 15 - Prevent administrator self-deactivation

    def test_admin_self_deactivation_rejected(self):

        self.authenticate(1)

        response = self.client.patch(
            "/api/users/1/status",
            json={"is_active": False},
            headers=self.headers
        )

        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":

    unittest.main()
