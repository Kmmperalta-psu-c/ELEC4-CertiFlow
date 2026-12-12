"""Automated tests for CertiFlow Progressive Web App."""

import unittest

from io import BytesIO
from PIL import Image

from app import create_app


class PWATests(unittest.TestCase):

    def setUp(self):

        self.app = create_app()

        self.app.config.update(
            TESTING=True,
            SECRET_KEY="pwa-testing-key",
            SESSION_COOKIE_SECURE=False
        )

        self.client = self.app.test_client()

    def get_response(self, url):

        response = self.client.get(url)

        self.addCleanup(response.close)

        return response

    def test_manifest_available(self):

        response = self.get_response("/manifest.json")

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.mimetype,
            "application/manifest+json"
        )

    def test_manifest_configuration(self):

        response = self.get_response("/manifest.json")

        manifest = response.get_json()

        self.assertEqual(
            manifest["short_name"],
            "CertiFlow"
        )

        self.assertEqual(manifest["start_url"], "/")
        self.assertEqual(manifest["scope"], "/")
        self.assertEqual(manifest["display"], "standalone")

    def test_service_worker_available(self):

        response = self.get_response(
            "/service-worker.js"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.mimetype,
            "application/javascript"
        )

    def test_service_worker_scope(self):

        response = self.get_response(
            "/service-worker.js"
        )

        self.assertEqual(
            response.headers["Service-Worker-Allowed"],
            "/"
        )

        self.assertIn(
            "no-cache",
            response.headers["Cache-Control"]
        )

    def test_application_icons(self):

        icons = [

            ("icon-192.png", (192, 192)),

            ("icon-512.png", (512, 512)),

            ("icon-maskable-512.png", (512, 512))

        ]

        for filename, expected_size in icons:

            with self.subTest(filename=filename):

                response = self.get_response(
                    f"/static/pwa/{filename}"
                )

                self.assertEqual(
                    response.status_code,
                    200
                )

                with Image.open(
                    BytesIO(response.data)
                ) as image:

                    self.assertEqual(
                        image.size,
                        expected_size
                    )

                    self.assertEqual(
                        image.format,
                        "PNG"
                    )

    def test_offline_page_available(self):

        response = self.get_response(
            "/static/pwa/offline.html"
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b"You're offline.",
            response.data
        )

        self.assertIn(
            b"Try Again",
            response.data
        )

    def test_registration_script_available(self):

        response = self.get_response(
            "/static/pwa/register.js"
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b"navigator.serviceWorker.register",
            response.data
        )

    def test_login_page_pwa_integration(self):

        response = self.get_response("/login")

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b'rel="manifest"',
            response.data
        )

        self.assertIn(
            b"/manifest.json",
            response.data
        )

        self.assertIn(
            b"/static/pwa/register.js",
            response.data
        )


if __name__ == "__main__":

    unittest.main()
