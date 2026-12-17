PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS batches (
    batch_id TEXT PRIMARY KEY,
    sha256 TEXT NOT NULL,
    inserted INTEGER NOT NULL DEFAULT 0,
    updated INTEGER NOT NULL DEFAULT 0,
    unchanged INTEGER NOT NULL DEFAULT 0,
    stale INTEGER NOT NULL DEFAULT 0,
    rejected INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS current_po_line (
    line_id TEXT PRIMARY KEY,
    revision INTEGER NOT NULL CHECK (revision >= 1),
    supplier_id TEXT NOT NULL,
    item_id TEXT NOT NULL,
    due_on TEXT NOT NULL,
    ordered_qty INTEGER NOT NULL CHECK (ordered_qty > 0),
    unit_price_cents INTEGER NOT NULL CHECK (unit_price_cents >= 0),
    source_batch TEXT NOT NULL REFERENCES batches
);
CREATE TABLE IF NOT EXISTS rejected_rows (
    batch_id TEXT NOT NULL REFERENCES batches,
    record_no INTEGER NOT NULL,
    line_id TEXT,
    reason TEXT NOT NULL,
    PRIMARY KEY (batch_id, record_no)
);
