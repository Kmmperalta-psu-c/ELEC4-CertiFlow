"""Automated unit tests for CertiFlow email automation."""

import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from email import policy
from email.parser import BytesParser
from unittest.mock import patch, MagicMock

from services.email_service import (
    create_certificate_email,
    deliver_email,
    EmailDeliveryError
)


class EmailAutomationTests(unittest.TestCase):

    def setUp(self):

        self.temp_dir = TemporaryDirectory()

        self.root = Path(self.temp_dir.name)

        self.pdf_path = self.root / "certificate.pdf"

        self.pdf_path.write_bytes(
            b"%PDF-1.4\nSample certificate test data\n%%EOF"
        )

        self.participant = {
            "name": "Sample Participant",
            "email": "participant01@example.com"
        }

        self.seminar = {
            "title": "Python Programming Seminar"
        }

        self.certificate = {
            "certificate_code": "CF-TEST-001",
            "file_path": str(self.pdf_path)
        }

        self.sender = "certiflow@example.com"

        self.config = {
            "MAIL_MODE": "preview",
            "MAIL_PREVIEW_DIR": self.root / "preview",
            "MAIL_SERVER": "smtp.test.invalid",
            "MAIL_PORT": 587,
            "MAIL_USERNAME": "test-user",
            "MAIL_PASSWORD": "mock-password",
            "MAIL_USE_TLS": True,
            "MAIL_TIMEOUT": 15
        }

    def tearDown(self):

        self.temp_dir.cleanup()

    def create_message(self):

        return create_certificate_email(
            self.participant,
            self.seminar,
            self.certificate,
            self.sender
        )

    def test_correct_recipient(self):

        message = self.create_message()

        self.assertEqual(
            str(message["To"]),
            self.participant["email"]
        )

    def test_correct_sender(self):

        message = self.create_message()

        self.assertEqual(
            str(message["From"]),
            self.sender
        )

    def test_personalized_subject(self):

        message = self.create_message()

        self.assertIn(
            self.seminar["title"],
            str(message["Subject"])
        )

    def test_personalized_greeting(self):

        message = self.create_message()

        body = message.get_body(
            preferencelist=("plain",)
        ).get_content()

        self.assertIn(
            "Dear Sample Participant",
            body
        )

    def test_certificate_code_in_message(self):

        message = self.create_message()

        body = message.get_body(
            preferencelist=("plain",)
        ).get_content()

        self.assertIn(
            "CF-TEST-001",
            body
        )

    def test_pdf_attachment_exists(self):

        message = self.create_message()

        attachments = list(
            message.iter_attachments()
        )

        self.assertEqual(
            len(attachments),
            1
        )

        self.assertEqual(
            attachments[0].get_content_type(),
            "application/pdf"
        )

    def test_pdf_attachment_filename(self):

        message = self.create_message()

        attachment = next(
            message.iter_attachments()
        )

        self.assertEqual(
            attachment.get_filename(),
            "CF-TEST-001.pdf"
        )

    def test_pdf_attachment_content(self):

        message = self.create_message()

        attachment = next(
            message.iter_attachments()
        )

        self.assertEqual(
            attachment.get_payload(decode=True),
            self.pdf_path.read_bytes()
        )

    def test_missing_certificate_file(self):

        self.pdf_path.unlink()

        with self.assertRaises(EmailDeliveryError):

            self.create_message()

    @patch("services.email_service.smtplib.SMTP")
    def test_preview_generation(self, mock_smtp):

        message = self.create_message()

        result = deliver_email(
            message,
            self.config
        )

        self.assertEqual(
            result["status"],
            "pending"
        )

        self.assertEqual(
            result["mode"],
            "preview"
        )

        preview_path = Path(
            result["preview_file"]
        )

        self.assertTrue(
            preview_path.is_file()
        )

        self.assertEqual(
            preview_path.suffix,
            ".eml"
        )

        mock_smtp.assert_not_called()

    def test_preview_contains_attachment(self):

        result = deliver_email(
            self.create_message(),
            self.config
        )

        preview_path = Path(
            result["preview_file"]
        )

        message = BytesParser(
            policy=policy.default
        ).parsebytes(
            preview_path.read_bytes()
        )

        attachments = list(
            message.iter_attachments()
        )

        self.assertEqual(
            len(attachments),
            1
        )

        self.assertEqual(
            attachments[0].get_content_type(),
            "application/pdf"
        )

    def test_unique_preview_files(self):

        first = deliver_email(
            self.create_message(),
            self.config
        )

        second = deliver_email(
            self.create_message(),
            self.config
        )

        self.assertNotEqual(
            first["preview_file"],
            second["preview_file"]
        )

    def test_invalid_delivery_mode(self):

        self.config["MAIL_MODE"] = "invalid"

        with self.assertRaises(EmailDeliveryError):

            deliver_email(
                self.create_message(),
                self.config
            )

    def test_missing_smtp_credentials(self):

        self.config["MAIL_MODE"] = "smtp"

        self.config["MAIL_USERNAME"] = ""

        self.config["MAIL_PASSWORD"] = ""

        with self.assertRaises(EmailDeliveryError):

            deliver_email(
                self.create_message(),
                self.config
            )

    @patch("services.email_service.smtplib.SMTP")
    def test_demo_email_delivery_blocked(self, mock_smtp):

        self.config["MAIL_MODE"] = "smtp"

        with self.assertRaises(EmailDeliveryError):

            deliver_email(
                self.create_message(),
                self.config
            )

        mock_smtp.assert_not_called()

    @patch("services.email_service.smtplib.SMTP")
    def test_smtp_success_mocked(self, mock_smtp):

        self.config["MAIL_MODE"] = "smtp"

        self.participant["email"] = "recipient@test.invalid"

        server = MagicMock()

        server.send_message.return_value = {}

        mock_smtp.return_value.__enter__.return_value = server

        result = deliver_email(
            self.create_message(),
            self.config
        )

        self.assertEqual(
            result["status"],
            "sent"
        )

        server.starttls.assert_called_once()

        server.login.assert_called_once()

        server.send_message.assert_called_once()

    @patch("services.email_service.smtplib.SMTP")
    def test_smtp_failure_mocked(self, mock_smtp):

        self.config["MAIL_MODE"] = "smtp"

        self.participant["email"] = "recipient@test.invalid"

        mock_smtp.side_effect = OSError(
            "Simulated connection failure"
        )

        with self.assertRaises(EmailDeliveryError):

            deliver_email(
                self.create_message(),
                self.config
            )


if __name__ == "__main__":

    unittest.main()
