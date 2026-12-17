import csv
from pathlib import Path
import unittest

from load_orders import connect, ingest

DATA = Path(__file__).resolve().parent / 'data'


class LoadTests(unittest.TestCase):
    def setUp(self):
        self.db = connect(':memory:')
        self.addCleanup(self.db.close)
        self.first = (DATA / '2026-03-10.csv').read_bytes()
        self.second = (DATA / '2026-03-11.csv').read_bytes()

    def test_happy_path_and_data_quality(self):
        self.assertEqual(ingest(self.db, 'first', self.first)['inserted'], 3)
        result = ingest(self.db, 'second', self.second)
        self.assertEqual([result[k] for k in ('inserted','updated','unchanged','stale','rejected')], [1,1,1,1,2])
        reasons = [r[0] for r in self.db.execute("SELECT reason FROM rejected_rows ORDER BY record_no")]
        self.assertIn('Same revision has different values', reasons)
        self.assertTrue(any('non-negative' in reason for reason in reasons))
        values = self.db.execute('SELECT revision, ordered_qty FROM current_po_line WHERE line_id = ?', ('PO101-01',)).fetchone()
        self.assertEqual(tuple(values), (2,60))
        self.assertEqual(self.db.execute('SELECT count(*) FROM current_po_line').fetchone()[0], 4)

    def test_replay_does_not_reapply(self):
        ingest(self.db, 'first', self.first)
        ingest(self.db, 'second', self.second)
        self.assertEqual(ingest(self.db, 'first', self.first)['status'], 'replayed')
        self.assertEqual(ingest(self.db, 'second', self.second)['status'], 'replayed')
        self.assertEqual(self.db.execute('SELECT count(*) FROM rejected_rows').fetchone()[0], 2)
        self.assertEqual(self.db.execute('SELECT count(*) FROM batches').fetchone()[0], 2)

    def test_conflicting_batch_id(self):
        ingest(self.db, 'first', self.first)
        with self.assertRaisesRegex(ValueError, 'different file content'):
            ingest(self.db, 'first', self.second)
        self.assertEqual(self.db.execute('SELECT count(*) FROM current_po_line').fetchone()[0], 3)

    def test_partial_batch_rolls_back_on_parse_error(self):
        with self.assertRaises(csv.Error):
            ingest(self.db, 'broken', self.first + b'"unclosed')
        self.assertEqual(self.db.execute('SELECT count(*) FROM batches').fetchone()[0], 0)
        self.assertEqual(self.db.execute('SELECT count(*) FROM current_po_line').fetchone()[0], 0)

    def test_invalid_revision_is_logged_as_row_reject(self):
        zero = self.first.replace(b'PO100-01,1,', b'PO100-01,0,')
        result = ingest(self.db, 'zero', zero)
        self.assertEqual((result['inserted'], result['rejected']), (2,1))


if __name__ == '__main__':
    unittest.main()
