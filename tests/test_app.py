
import unittest
import tempfile

from pathlib import Path
from werkzeug.security import generate_password_hash

from app import create_app
from database.connection import init_db, get_db


class AppTests(unittest.TestCase):

    def setUp(self):

        # Isolated test database

        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.app = create_app()

        self.app.config.update(
            TESTING=True,
            SECRET_KEY="certiflow-testing-key",
            DATABASE_PATH=Path(self.temp_dir.name) / "test.db",
            SESSION_COOKIE_SECURE=False
        )

        self.client = self.app.test_client()

        with self.app.app_context():

            init_db()

            db = get_db()

            password = generate_password_hash("TestPassword123!")

            users = [
                ("Test Admin", "admin@example.com", password, "admin"),
                ("Test Organizer", "organizer@example.com", password, "organizer"),
                ("Test Participant", "participant@example.com", password, "participant"),
                ("Other Organizer", "other@example.com", password, "organizer")
            ]

            db.executemany(
                """
                INSERT INTO users
                (full_name, email, password_hash, role)
                VALUES (?, ?, ?, ?)
                """,
                users
            )

            db.execute(
                """
                INSERT INTO seminars
                (title, description, venue, seminar_date,
                 organizer_id, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    "Test Python Seminar",
                    "Testing seminar",
                    "Test Laboratory",
                    "2026-12-15",
                    2,
                    "upcoming"
                )
            )

            db.execute(
                """
                INSERT INTO seminars
                (title, description, venue, seminar_date,
                 organizer_id, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    "Other Seminar",
                    "Other organizer seminar",
                    "Test Hall",
                    "2026-12-16",
                    4,
                    "upcoming"
                )
            )

            db.execute(
                """
                INSERT INTO participants
                (seminar_id, full_name, email,
                 organization, attendance_status)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    1,
                    "Test Participant",
                    "participant@example.com",
                    "Test Organization",
                    "attended"
                )
            )

            db.commit()

    # Authentication helpers

    def login(self, email, password="TestPassword123!"):

        self.client.get("/login")

        with self.client.session_transaction() as session:
            token = session["_csrf_token"]

        return self.client.post(
            "/login",
            data={
                "email": email,
                "password": password,
                "csrf_token": token
            },
            follow_redirects=False
        )

    def csrf_headers(self):

        self.client.get("/")

        with self.client.session_transaction() as session:
            token = session["_csrf_token"]

        return {"X-CSRF-Token": token}

    def seminar_data(self):

        return {
            "title": "Advanced Python Workshop",
            "description": "Automated test seminar",
            "venue": "Computer Laboratory",
            "seminar_date": "2026-12-20",
            "status": "upcoming"
        }

    def participant_data(self):

        return {
            "seminar_id": 1,
            "full_name": "New Test Participant",
            "email": "new@example.com",
            "organization": "Test University",
            "attendance_status": "pending"
        }

    # Application tests

    def test_home_requires_login(self):

        response = self.client.get("/")

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.location)

    def test_home_authenticated(self):

        self.login("organizer@example.com")

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"CertiFlow", response.data)

    def test_health(self):

        response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["status"], "ok")

    def test_not_found(self):

        response = self.client.get("/missing")

        self.assertEqual(response.status_code, 404)

    # Authentication tests

    def test_successful_login(self):

        response = self.login("organizer@example.com")

        self.assertEqual(response.status_code, 302)

        with self.client.session_transaction() as session:
            self.assertEqual(session["user_id"], 2)

    def test_invalid_login(self):

        self.login(
            "organizer@example.com",
            "IncorrectPassword"
        )

        with self.client.session_transaction() as session:
            self.assertNotIn("user_id", session)

    def test_logout(self):

        self.login("organizer@example.com")

        headers = self.csrf_headers()

        response = self.client.post(
            "/logout",
            data={
                "csrf_token": headers["X-CSRF-Token"]
            }
        )

        self.assertEqual(response.status_code, 302)

        with self.client.session_transaction() as session:
            self.assertNotIn("user_id", session)

    # Dashboard statistics tests

    def test_dashboard_requires_login(self):

        response = self.client.get("/api/dashboard/stats")

        self.assertEqual(response.status_code, 401)

    def test_dashboard_statistics(self):

        self.login("organizer@example.com")

        response = self.client.get("/api/dashboard/stats")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["participants"], 1)
        self.assertEqual(response.json["certificates"], 0)
        self.assertEqual(response.json["emails_sent"], 0)
        self.assertEqual(response.json["role"], "organizer")

    # Seminar API tests

    def test_admin_can_view_all_seminars(self):

        self.login("admin@example.com")

        response = self.client.get("/api/seminars")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json), 2)

    def test_organizer_seminar_access(self):

        self.login("organizer@example.com")

        response = self.client.get("/api/seminars")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json), 1)
        self.assertEqual(response.json[0]["organizer_id"], 2)

    def test_organizer_cannot_view_other_seminar(self):

        self.login("organizer@example.com")

        response = self.client.get("/api/seminars/2")

        self.assertEqual(response.status_code, 404)

    def test_participant_seminar_access_denied(self):

        self.login("participant@example.com")

        response = self.client.get("/api/seminars")

        self.assertEqual(response.status_code, 403)

    def test_seminar_crud(self):

        self.login("organizer@example.com")

        headers = self.csrf_headers()
        data = self.seminar_data()

        # CREATE

        response = self.client.post(
            "/api/seminars",
            json=data,
            headers=headers
        )

        self.assertEqual(response.status_code, 201)

        seminar_id = response.json["id"]

        # READ

        response = self.client.get(
            f"/api/seminars/{seminar_id}"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["title"], data["title"])

        # UPDATE

        data["title"] = "Updated Python Workshop"
        data["status"] = "completed"

        response = self.client.put(
            f"/api/seminars/{seminar_id}",
            json=data,
            headers=headers
        )

        self.assertEqual(response.status_code, 200)

        response = self.client.get(
            f"/api/seminars/{seminar_id}"
        )

        self.assertEqual(response.json["status"], "completed")
        self.assertEqual(response.json["title"], data["title"])

        # DELETE

        response = self.client.delete(
            f"/api/seminars/{seminar_id}",
            headers=headers
        )

        self.assertEqual(response.status_code, 200)

        response = self.client.get(
            f"/api/seminars/{seminar_id}"
        )

        self.assertEqual(response.status_code, 404)

    def test_seminar_invalid_data(self):

        self.login("organizer@example.com")

        response = self.client.post(
            "/api/seminars",
            json={},
            headers=self.csrf_headers()
        )

        self.assertEqual(response.status_code, 400)

    def test_seminar_csrf_protection(self):

        self.login("organizer@example.com")

        response = self.client.post(
            "/api/seminars",
            json=self.seminar_data()
        )

        self.assertEqual(response.status_code, 403)

    def test_seminar_with_participants_cannot_be_deleted(self):

        self.login("organizer@example.com")

        response = self.client.delete(
            "/api/seminars/1",
            headers=self.csrf_headers()
        )

        self.assertEqual(response.status_code, 409)

    # Participant API tests

    def test_participant_list(self):

        self.login("organizer@example.com")

        response = self.client.get("/api/participants")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json), 1)

    def test_participant_can_view_own_record(self):

        self.login("participant@example.com")

        response = self.client.get("/api/participants")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json), 1)

        self.assertEqual(
            response.json[0]["email"],
            "participant@example.com"
        )

    def test_participant_cannot_create_records(self):

        self.login("participant@example.com")

        response = self.client.post(
            "/api/participants",
            json=self.participant_data()
        )

        self.assertEqual(response.status_code, 403)

    def test_participant_crud(self):

        self.login("organizer@example.com")

        headers = self.csrf_headers()
        data = self.participant_data()

        # CREATE

        response = self.client.post(
            "/api/participants",
            json=data,
            headers=headers
        )

        self.assertEqual(response.status_code, 201)

        participant_id = response.json["id"]

        # READ

        response = self.client.get(
            f"/api/participants/{participant_id}"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["email"], data["email"])

        # UPDATE

        data["full_name"] = "Updated Participant"
        data["attendance_status"] = "attended"

        response = self.client.put(
            f"/api/participants/{participant_id}",
            json=data,
            headers=headers
        )

        self.assertEqual(response.status_code, 200)

        response = self.client.get(
            f"/api/participants/{participant_id}"
        )

        self.assertEqual(
            response.json["attendance_status"],
            "attended"
        )

        self.assertEqual(response.json["full_name"], data["full_name"])

        # DELETE

        response = self.client.delete(
            f"/api/participants/{participant_id}",
            headers=headers
        )

        self.assertEqual(response.status_code, 200)

        response = self.client.get(
            f"/api/participants/{participant_id}"
        )

        self.assertEqual(response.status_code, 404)

    def test_duplicate_participant(self):

        self.login("organizer@example.com")

        data = self.participant_data()
        data["email"] = "participant@example.com"

        response = self.client.post(
            "/api/participants",
            json=data,
            headers=self.csrf_headers()
        )

        self.assertEqual(response.status_code, 409)

    def test_invalid_participant_email(self):

        self.login("organizer@example.com")

        data = self.participant_data()
        data["email"] = "invalid-email"

        response = self.client.post(
            "/api/participants",
            json=data,
            headers=self.csrf_headers()
        )

        self.assertEqual(response.status_code, 400)

    def test_participant_csrf_protection(self):

        self.login("organizer@example.com")

        response = self.client.post(
            "/api/participants",
            json=self.participant_data()
        )

        self.assertEqual(response.status_code, 403)

    def test_organizer_cannot_add_to_other_seminar(self):

        self.login("organizer@example.com")

        data = self.participant_data()
        data["seminar_id"] = 2

        response = self.client.post(
            "/api/participants",
            json=data,
            headers=self.csrf_headers()
        )

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
