"""Verify schema, seed data, queries and booking invariants in isolated SQLite DBs."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sqlite3
import tempfile
import unittest

from run_demo import load_queries, run_booking_demo

BASE=Path(__file__).resolve().parent
SCHEMA=(BASE/'schema.sql').read_text(encoding='utf-8')

class DatabaseChecks(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.db.executescript(SCHEMA)
    def tearDown(self): self.db.close()
    def insert(self,computer=2,start='2026-12-07 18:00:00',duration=60,user=1,status='confirmed'):
        return self.db.execute('INSERT INTO bookings(user_id,computer_id,starts_at,duration_minutes,total_kzt,status) VALUES (?,?,?,?,?,?)',(user,computer,start,duration,600,status))
    def test_nine_tables_with_five_rows(self):
        tables=self.db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        self.assertEqual(len(tables),9)
        for (table,) in tables:self.assertGreaterEqual(self.db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0],5)
    def test_integrity(self):
        self.assertEqual(self.db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
        self.assertEqual(self.db.execute('PRAGMA foreign_key_check').fetchall(),[])
    def test_all_queries(self):
        queries = load_queries()
        default_slot = {"starts_at": None, "duration_minutes": None}
        results = [self.db.execute(queries[0], default_slot).fetchall()]
        results.extend(self.db.execute(query).fetchall() for query in queries[1:])
        self.assertEqual(len(results),6)
        self.assertEqual([r[1] for r in results[0]],['PC-02','PC-04','PC-05'])
        self.assertEqual([len(r) for r in results],[3,3,5,1,6,2])
    def test_availability_for_new_interval(self):
        query = load_queries()[0]
        slot = {"starts_at": "2026-12-07 19:30:00", "duration_minutes": 30}
        places = {code: price for _, code, _, _, price in self.db.execute(query, slot)}
        self.assertEqual(places, {"PC-02": 300, "PC-03": 360, "PC-04": 600, "PC-05": 450})
        slot["starts_at"] = "2026-12-07 20:00:00"
        places = {code: price for _, code, _, _, price in self.db.execute(query, slot)}
        self.assertEqual(places["PC-01"], 300)
        self.assertNotIn("PC-06", places)
    def test_booking_demo_lifecycle(self):
        output = StringIO()
        with redirect_stdout(output):
            run_booking_demo(self.db, load_queries()[0])
        self.assertIn("booking_conflict", output.getvalue())
        self.assertEqual(
            self.db.execute(
                "SELECT user_id, status, total_kzt FROM bookings WHERE computer_id = 2 ORDER BY id"
            ).fetchall(),
            [(1, "cancelled", 600), (2, "confirmed", 600)],
        )
    def test_overlap_rejected(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError,'booking_conflict'):self.insert(1,'2026-12-07 18:30:00')
    def test_containing_overlap_rejected(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError,'booking_conflict'):self.insert(1,'2026-12-07 17:30:00',180)
    def test_adjacent_allowed(self):self.insert(1,'2026-12-07 20:00:00')
    def test_other_computer_allowed(self):self.insert(2)
    def test_cancelled_slot_allowed(self):self.insert(4)
    def test_update_overlap_rejected(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError,'booking_conflict'):
            self.db.execute("UPDATE bookings SET starts_at='2026-12-07 18:30:00' WHERE id=2")
    def test_inactive_computer_rejected(self):
        with self.assertRaisesRegex(sqlite3.IntegrityError,'computer_unavailable'):self.insert(6)
    def test_invalid_duration_rejected(self):
        for value in (0,14,16,361):
            with self.assertRaises(sqlite3.IntegrityError):self.insert(duration=value)
    def test_fk_and_unique(self):
        with self.assertRaises(sqlite3.IntegrityError):self.insert(user=999)
        with self.assertRaises(sqlite3.IntegrityError):self.db.execute('INSERT INTO user_roles VALUES (1,1)')
        with self.assertRaises(sqlite3.IntegrityError):self.db.execute("INSERT INTO payments VALUES (99,1,600,'paid','DEMO-DUPLICATE')")
    def test_competing_writers(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'race.db'
            a=sqlite3.connect(path);b=sqlite3.connect(path,timeout=0)
            try:
                a.executescript(SCHEMA);a.execute('BEGIN IMMEDIATE')
                a.execute("INSERT INTO bookings(user_id,computer_id,starts_at,duration_minutes,total_kzt,status) VALUES (1,2,'2026-12-07 18:00:00',60,600,'confirmed')")
                with self.assertRaisesRegex(sqlite3.OperationalError,'locked'):b.execute('BEGIN IMMEDIATE')
                a.commit();b.execute('PRAGMA foreign_keys=ON');b.execute('BEGIN IMMEDIATE')
                with self.assertRaisesRegex(sqlite3.IntegrityError,'booking_conflict'):
                    b.execute("INSERT INTO bookings(user_id,computer_id,starts_at,duration_minutes,total_kzt,status) VALUES (2,2,'2026-12-07 18:00:00',60,600,'confirmed')")
                b.rollback()
            finally:a.close();b.close()

if __name__=='__main__': unittest.main(verbosity=2)
