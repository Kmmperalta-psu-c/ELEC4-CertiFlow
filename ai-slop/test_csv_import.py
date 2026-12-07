import unittest
import tempfile
from pathlib import Path
from pipeline.csv_import import import_participants


class TestCSVImport(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.file = Path(self.temp.name) / "participants.csv"

    def tearDown(self):
        self.temp.cleanup()

    def test_valid_participant(self):
        self.file.write_text(
            "name,email\nSample User,user@example.com\n"
        )
        self.assertEqual(len(import_participants(self.file)), 1)

    def test_missing_name(self):
        self.file.write_text(
            "name,email\n,user@example.com\n"
        )
        self.assertEqual(len(import_participants(self.file)), 0)

    def test_invalid_email(self):
        self.file.write_text(
            "name,email\nSample User,invalid-email\n"
        )
        self.assertEqual(len(import_participants(self.file)), 0)

    def test_duplicate_participants(self):
        self.file.write_text(
            "name,email\n"
            "Sample User,user@example.com\n"
            "Sample User,user@example.com\n"
        )
        self.assertEqual(len(import_participants(self.file)), 1)


if __name__ == "__main__":
    unittest.main()