PRAGMA foreign_keys = ON;

CREATE TABLE dim_supplier (
    supplier_id TEXT PRIMARY KEY, supplier_name TEXT NOT NULL UNIQUE
);
CREATE TABLE dim_item (
    item_id TEXT PRIMARY KEY, item_name TEXT NOT NULL UNIQUE, unit TEXT NOT NULL
);
CREATE TABLE fact_po_line (
    line_id TEXT PRIMARY KEY,
    supplier_id TEXT NOT NULL REFERENCES dim_supplier,
    item_id TEXT NOT NULL REFERENCES dim_item,
    due_on TEXT NOT NULL CHECK (due_on IS date(due_on)),
    ordered_qty INTEGER NOT NULL CHECK (ordered_qty > 0),
    unit_price_cents INTEGER NOT NULL CHECK (unit_price_cents >= 0)
);
CREATE TABLE fact_receipt (
    receipt_id TEXT PRIMARY KEY,
    line_id TEXT NOT NULL REFERENCES fact_po_line,
    received_on TEXT NOT NULL CHECK (received_on IS date(received_on)),
    quantity INTEGER NOT NULL CHECK (quantity > 0)
);
CREATE TABLE fact_inventory_snapshot (
    item_id TEXT PRIMARY KEY REFERENCES dim_item,
    on_hand INTEGER NOT NULL CHECK (on_hand >= 0),
    reserved INTEGER NOT NULL CHECK (reserved BETWEEN 0 AND on_hand)
);
CREATE TABLE fact_production_need (
    work_order_id TEXT NOT NULL,
    item_id TEXT NOT NULL REFERENCES dim_item,
    required_on TEXT NOT NULL CHECK (required_on IS date(required_on)),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (work_order_id, item_id, required_on)
);
