"""Automated tests for the CertiFlow processing pipeline."""

import unittest
import tempfile

from pathlib import Path
from unittest.mock import Mock, patch

from pipeline.acquire import read_participants
from pipeline.validate import validate_participants
from pipeline.clean import clean_participants
from pipeline.process import PDFCertificateGenerator
from pipeline.recursion import recursive_generate
from pipeline.qr_service import generate_qr


class TestValidation(unittest.TestCase):

    def test_valid_participant(self):

        rows = [
            {
                "name": "Mica Danielle Soriano",
                "email": "participant01@example.com"
            }
        ]

        valid, invalid = validate_participants(rows)

        self.assertEqual(len(valid), 1)
        self.assertEqual(len(invalid), 0)

    def test_missing_name(self):

        rows = [
            {
                "name": "",
                "email": "participant01@example.com"
            }
        ]

        valid, invalid = validate_participants(rows)

        self.assertEqual(len(valid), 0)
        self.assertEqual(len(invalid), 1)

    def test_invalid_email(self):

        rows = [
            {
                "name": "Sample Participant",
                "email": "invalid-email"
            }
        ]

        valid, invalid = validate_participants(rows)

        self.assertEqual(len(valid), 0)
        self.assertEqual(len(invalid), 1)


class TestCleaning(unittest.TestCase):

    def test_normalize_record(self):

        rows = [
            {
                "name": "  Mica   Danielle Soriano  ",
                "email": " PARTICIPANT01@EXAMPLE.COM "
            }
        ]

        cleaned, duplicates = clean_participants(rows)

        self.assertEqual(
            cleaned[0]["name"],
            "Mica Danielle Soriano"
        )

        self.assertEqual(
            cleaned[0]["email"],
            "participant01@example.com"
        )

        self.assertEqual(len(duplicates), 0)

    def test_remove_duplicates(self):

        rows = [
            {
                "name": "Sample Participant",
                "email": "test@example.com"
            },
            {
                "name": "Sample Participant",
                "email": "TEST@example.com"
            }
        ]

        cleaned, duplicates = clean_participants(rows)

        self.assertEqual(len(cleaned), 1)
        self.assertEqual(len(duplicates), 1)


class TestAcquisition(unittest.TestCase):

    def test_read_csv_file(self):

        with tempfile.TemporaryDirectory() as directory:

            path = Path(directory) / "participants.csv"

            path.write_text(
                "name,email\n"
                "Sample Participant,test@example.com\n",
                encoding="utf-8"
            )

            records = read_participants(path)

            self.assertEqual(len(records), 1)

            self.assertEqual(
                records[0]["name"],
                "Sample Participant"
            )

    def test_missing_file(self):

        with tempfile.TemporaryDirectory() as directory:

            path = Path(directory) / "missing.csv"

            with self.assertRaises(FileNotFoundError):

                read_participants(path)


class TestQRCode(unittest.TestCase):

    def test_local_qr_generation(self):

        image, source = generate_qr(
            "CERTIFLOW-TEST",
            use_external=False
        )

        self.assertEqual(
            source,
            "Local QR Generator"
        )

        self.assertGreater(image.width, 0)
        self.assertGreater(image.height, 0)

    @patch("pipeline.qr_service.requests.get")
    def test_external_api_success(self, mock_get):

        from io import BytesIO
        from PIL import Image

        buffer = BytesIO()

        Image.new(
            "RGB",
            (300, 300),
            "white"
        ).save(buffer, format="PNG")

        mock_response = Mock()

        mock_response.content = buffer.getvalue()

        mock_get.return_value = mock_response

        image, source = generate_qr("CERTIFLOW-TEST")

        self.assertEqual(source, "goQR External API")
        self.assertEqual(image.size, (300, 300))

        mock_get.assert_called_once()

    @patch("pipeline.qr_service.requests.get")
    def test_external_api_fallback(self, mock_get):

        import requests

        mock_get.side_effect = requests.ConnectionError(
            "Simulated connection failure"
        )

        image, source = generate_qr("CERTIFLOW-TEST")

        self.assertEqual(source, "Local QR Generator")
        self.assertGreater(image.width, 0)


class TestRecursion(unittest.TestCase):

    def test_empty_batch(self):

        generator = Mock()

        results = recursive_generate(
            [],
            {},
            Path("."),
            generator
        )

        self.assertEqual(results, [])

        generator.generate.assert_not_called()

    def test_recursive_batch(self):

        generator = Mock()

        generator.generate.side_effect = (
            lambda participant, seminar, output_dir:
            {
                "name": participant["name"]
            }
        )

        participants = [
            {"name": f"Participant {number}"}
            for number in range(1, 5)
        ]

        results = recursive_generate(
            participants,
            {},
            Path("."),
            generator
        )

        self.assertEqual(len(results), 4)

        self.assertEqual(
            generator.generate.call_count,
            4
        )

        self.assertEqual(
            results,
            participants
        )


class TestPDFGeneration(unittest.TestCase):

    @patch("pipeline.process.generate_qr")
    def test_generate_certificate(self, mock_qr):

        mock_qr.return_value = generate_qr(
            "CERTIFLOW-TEST",
            use_external=False
        )

        participant = {
            "name": "Mica Danielle Soriano",
            "email": "participant01@example.com"
        }

        seminar = {
            "title": "Python Programming and Automation Seminar",
            "seminar_date": "2026-12-01",
            "organizer_name": "Sample Coordinator"
        }

        with tempfile.TemporaryDirectory() as directory:

            generator = PDFCertificateGenerator()

            result = generator.generate(
                participant,
                seminar,
                directory
            )

            path = Path(result["file_path"])

            self.assertTrue(path.is_file())

            self.assertTrue(
                result["certificate_code"].startswith("CF-")
            )

            self.assertEqual(
                path.read_bytes()[:5],
                b"%PDF-"
            )


if __name__ == "__main__":

    unittest.main()
