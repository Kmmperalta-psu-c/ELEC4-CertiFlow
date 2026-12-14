import sqlite3, unittest
from certiflow_additions.studio_helpers import parse_roster,manual_roster,add_pending,selected_ids,eligible_rows

class StudioTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:');self.db.row_factory=sqlite3.Row
        self.db.executescript('''CREATE TABLE participants(id INTEGER PRIMARY KEY,seminar_id INTEGER,full_name TEXT,email TEXT COLLATE NOCASE,attendance_status TEXT,UNIQUE(seminar_id,email));CREATE TABLE certificates(id INTEGER PRIMARY KEY,participant_id INTEGER UNIQUE,certificate_code TEXT,status TEXT);INSERT INTO participants VALUES(1,1,'Pending Person','pending@example.com','pending'),(2,1,'Attended Person','attended@example.com','attended'),(3,2,'Other Seminar','other@example.com','attended'),(4,1,'Already Issued','issued@example.com','attended'),(5,1,'Absent Person','absent@example.com','absent');INSERT INTO certificates VALUES(1,4,'CF-SAMPLE','generated');''')
    def tearDown(self):self.db.close()
    def test_csv_normalizes_and_deduplicates(self):
        rows,dupes=parse_roster(b'name,email\n  Sample   Person ,SAMPLE@example.com\nAnother Name,sample@example.com\n');self.assertEqual(rows,[('Sample Person','sample@example.com')]);self.assertEqual(dupes,1)
    def test_invalid_row_rejected(self):
        with self.assertRaises(ValueError):parse_roster(b'name,email\nValid Name,valid@example.com\nInvalid Name,no-email\n')
    def test_invalid_headers_and_empty_rejected(self):
        for content in [b'full_name,email\nName,n@example.com\n',b'name,email\n',b'name,email\nName,n@example.com,extra']:
            with self.assertRaises(ValueError):parse_roster(content)
    def test_manual_and_duplicate_preservation(self):
        rows,_=manual_roster('Changed Name','pending@example.com');self.assertEqual(add_pending(self.db,1,rows),0)
        self.assertEqual(self.db.execute('SELECT full_name FROM participants WHERE id=1').fetchone()[0],'Pending Person')
        rows,_=manual_roster('New Person','new@example.com');self.assertEqual(add_pending(self.db,1,rows),1);self.assertEqual(self.db.execute('SELECT attendance_status FROM participants WHERE email=?',('new@example.com',)).fetchone()[0],'pending')
    def test_selection_limit_and_duplicate_ids(self):
        self.assertEqual(selected_ids(['1','2']),[1,2]);
        for x in [[],['1','1'],['0'],['not-id'],list(map(str,range(1,22)))]:
            with self.assertRaises(ValueError):selected_ids(x)
    def test_cross_seminar_rejected(self):
        with self.assertRaises(ValueError):eligible_rows(self.db,1,[3],'generate')
    def test_generation_eligibility(self):
        self.assertEqual(eligible_rows(self.db,1,[2],'generate')[0]['email'],'attended@example.com')
        for pid in [1,4,5]:
            with self.assertRaises(ValueError):eligible_rows(self.db,1,[pid],'generate')
    def test_attendance_confirmation_only_pending(self):
        self.assertEqual(eligible_rows(self.db,1,[1],'confirm')[0]['id'],1)
        for pid in [2,3,4,5]:
            with self.assertRaises(ValueError):eligible_rows(self.db,1,[pid],'confirm')
    def test_size_and_row_limits(self):
        with self.assertRaises(ValueError):parse_roster(b'x'*1000001)
        data='name,email\n'+''.join(f'Sample Person,p{i}@example.com\n' for i in range(201))
        with self.assertRaises(ValueError):parse_roster(data.encode())
