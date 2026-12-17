import sqlite3
import unittest

from build_dashboard import model, report, render


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.db = model()
        self.addCleanup(self.db.close)

    def test_snapshot_rollup(self):
        r = report(self.db)
        self.assertEqual((r['due'], r['met'], r['gaps'], r['unknown']), (7, 4, 2, 0))
        self.assertEqual(r['exposure'], 127325)
        rates = {row['supplier_name']: row['otif_pct'] for row in r['suppliers']}
        self.assertEqual(list(rates.values()), [100.0, 33.3, 50.0])

    def test_missing_stock_is_unknown_not_a_shortage(self):
        self.db.execute("DELETE FROM fact_inventory_snapshot WHERE item_id = 'IT01'")
        r = report(self.db)
        self.assertEqual((r['gaps'], r['unknown']), (1, 1))

    def test_late_receipt_reduces_exposure_not_otif(self):
        old = report(self.db)
        self.db.execute("INSERT INTO fact_receipt VALUES ('NEW', 'PO107-01', '2026-03-16', 50)")
        new = report(self.db)
        self.assertEqual(new['met'], old['met'])
        self.assertEqual(new['exposure'], old['exposure'] - 35000)

    def test_receipt_on_due_date_counts(self):
        self.db.execute("INSERT INTO fact_receipt VALUES ('NEW', 'PO107-01', '2026-03-15', 50)")
        self.assertEqual(report(self.db)['met'], 5)

    def test_unknown_po_is_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO fact_receipt VALUES ('ERR', 'X', '2026-03-02', 1)")

    def test_report_is_self_contained(self):
        html = render(self.db)
        for label in ('Component gap', 'Central Components', 'Drive shaft', '2026-03-16'):
            self.assertIn(label, html)
        self.assertNotIn('https://', html)


if __name__ == '__main__':
    unittest.main()
