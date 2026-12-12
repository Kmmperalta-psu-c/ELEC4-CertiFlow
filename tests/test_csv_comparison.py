"""Compare the original AI-generated CSV import
with the engineered CertiFlow processing pipeline.

The same four input scenarios and expected record
counts are retained for a fair comparison.
"""

import unittest
import tempfile

from pathlib import Path

from pipeline.acquire import read_participants
from pipeline.validate import validate_participants
from pipeline.clean import clean_participants


def import_participants(file_path):

    records = read_participants(file_path)

    valid_records, invalid_records = (
        validate_participants(records)
    )

    cleaned_records, duplicates = (
        clean_participants(valid_records)
    )

    return cleaned_records


class TestCSVComparison(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()

        self.file = (
            Path(self.temp.name) / "participants.csv"
        )

    def tearDown(self):

        self.temp.cleanup()

    def test_valid_participant(self):

        self.file.write_text(
            "name,email\n"
            "Sample User,user@example.com\n",
            encoding="utf-8"
        )

        self.assertEqual(
            len(import_participants(self.file)),
            1
        )

    def test_missing_name(self):

        self.file.write_text(
            "name,email\n"
            ",user@example.com\n",
            encoding="utf-8"
        )

        self.assertEqual(
            len(import_participants(self.file)),
            0
        )

    def test_invalid_email(self):

        self.file.write_text(
            "name,email\n"
            "Sample User,invalid-email\n",
            encoding="utf-8"
        )

        self.assertEqual(
            len(import_participants(self.file)),
            0
        )

    def test_duplicate_participants(self):

        self.file.write_text(
            "name,email\n"
            "Sample User,user@example.com\n"
            "Sample User,user@example.com\n",
            encoding="utf-8"
        )

        self.assertEqual(
            len(import_participants(self.file)),
            1
        )


if __name__ == "__main__":

    unittest.main()
