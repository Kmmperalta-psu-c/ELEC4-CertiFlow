import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from pipeline.acquire import read_participants

class AcquireTests(unittest.TestCase):
    def test_sample_csv(self):
        path = Path(__file__).resolve().parents[1] / 'data' / 'raw' / 'sample_participants.csv'
        rows = read_participants(path)
        self.assertEqual(len(rows), 20)
        self.assertIn('email', rows[0])

    def test_missing_file(self):
        with TemporaryDirectory() as folder:
            with self.assertRaises(FileNotFoundError):
                read_participants(Path(folder) / 'missing.csv')

    def test_header_only(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'empty.csv'
            path.write_text('name,email\n', encoding='utf-8')
            self.assertEqual(read_participants(path), [])
