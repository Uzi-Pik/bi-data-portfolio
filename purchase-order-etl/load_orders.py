"""Load versioned fictional purchase order lines into SQLite."""
import argparse
import csv
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import re
import sqlite3

BASE = Path(__file__).resolve().parent
FIELDS = ('line_id', 'revision', 'supplier_id', 'item_id', 'due_on', 'ordered_qty', 'unit_price_cents')
RESULTS = ('inserted', 'updated', 'unchanged', 'stale', 'rejected')


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript((BASE / 'schema.sql').read_text(encoding='utf-8'))
    return db


def normalize(row):
    if None in row or any(row[k] is None for k in FIELDS):
        raise ValueError('Column count mismatch')
    values = tuple(row[k].strip() for k in FIELDS)
    line, version, supplier, item, due, qty, price = values
    if not all(re.fullmatch(r'[A-Z0-9][A-Z0-9-]{0,39}', v) for v in (line, supplier, item)):
        raise ValueError('Invalid line, supplier or item identifier')
    try:
        if date.fromisoformat(due).isoformat() != due:
            raise ValueError()
    except ValueError:
        raise ValueError('Invalid due date (expected YYYY-MM-DD)') from None
    if not all(re.fullmatch(r'[0-9]{1,9}', n) for n in (version, qty, price)):
        raise ValueError('Revision, quantity and unit price must be non-negative integers of up to nine digits')
    if int(version) == 0 or int(qty) == 0:
        raise ValueError('Revision and ordered quantity must be positive')
    return line, int(version), supplier, item, due, int(qty), int(price)


def apply_row(db, row, batch_id):
    prev = db.execute('SELECT line_id, revision, supplier_id, item_id, due_on, ordered_qty, unit_price_cents FROM current_po_line WHERE line_id = ?', (row[0],)).fetchone()
    if prev is None:
        db.execute('INSERT INTO current_po_line VALUES (?, ?, ?, ?, ?, ?, ?, ?)', (*row, batch_id))
        return 'inserted'
    if row[1] < prev['revision']:
        return 'stale'
    if row[1] == prev['revision']:
        if tuple(prev) != row:
            raise ValueError('Same revision has different values')
        return 'unchanged'
    db.execute('''UPDATE current_po_line SET revision = ?, supplier_id = ?, item_id = ?,
               due_on = ?, ordered_qty = ?, unit_price_cents = ?, source_batch = ? WHERE line_id = ?''',
               (*row[1:], batch_id, row[0]))
    return 'updated'


def ingest(db, batch_id, payload):
    digest = hashlib.sha256(payload).hexdigest()
    source = io.StringIO(payload.decode('utf-8-sig'), newline='')
    reader = csv.DictReader(source, strict=True)
    if tuple(reader.fieldnames or ()) != FIELDS:
        raise ValueError('Unexpected CSV header; batch not recorded')
    counts = dict.fromkeys(RESULTS, 0)
    # Reserve the write transaction before looking up the checkpoint.
    with db:
        db.execute('BEGIN IMMEDIATE')
        prev = db.execute('SELECT * FROM batches WHERE batch_id = ?', (batch_id,)).fetchone()
        if prev is not None:
            if prev['sha256'] != digest:
                raise ValueError('Batch ID already exists with different file content')
            return {'status': 'replayed', 'batch_id': batch_id, **{k: prev[k] for k in RESULTS}}
        db.execute('INSERT INTO batches (batch_id, sha256) VALUES (?, ?)', (batch_id, digest))
        for record_no, raw in enumerate(reader, 1):
            try:
                outcome = apply_row(db, normalize(raw), batch_id)
            except ValueError as exc:
                outcome = 'rejected'
                db.execute('INSERT INTO rejected_rows VALUES (?, ?, ?, ?)',
                           (batch_id, record_no, (raw.get('line_id') or '')[:40], str(exc)))
            counts[outcome] += 1
        db.execute('UPDATE batches SET inserted=?, updated=?, unchanged=?, stale=?, rejected=? WHERE batch_id=?',
                   (*[counts[k] for k in RESULTS], batch_id))
    return {'status': 'loaded', 'batch_id': batch_id, **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', nargs='*', type=Path, help='CSV files, in the order to load them')
    parser.add_argument('--db', type=Path, default=Path('output/orders.sqlite'))
    args = parser.parse_args()
    args.db.parent.mkdir(parents=True, exist_ok=True)
    db = connect(args.db)
    try:
        for path in args.files or sorted((BASE / 'data').glob('*.csv')):
            print(json.dumps(ingest(db, path.stem, path.read_bytes()), sort_keys=True))
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        parser.exit(1, f'Load failed: {exc}\n')
    finally:
        db.close()


if __name__ == '__main__':
    main()
