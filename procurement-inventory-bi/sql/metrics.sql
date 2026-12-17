-- Step 1: one row per PO line, even if the supplier sent multiple deliveries.
CREATE TEMP VIEW receipt_totals AS
SELECT p.line_id,
       SUM(COALESCE(r.quantity, 0)) AS received_qty,
       SUM(CASE WHEN r.received_on <= p.due_on THEN r.quantity ELSE 0 END) AS on_time_qty
FROM fact_po_line p
LEFT JOIN fact_receipt r ON r.line_id = p.line_id
                        AND r.received_on <= (SELECT as_of FROM report_settings)
GROUP BY p.line_id;

-- Step 2: give due and on-time lines a flag so we can count with SUM.
CREATE TEMP VIEW line_status AS
SELECT p.line_id, p.supplier_id,
       CASE WHEN p.due_on <= s.as_of THEN 1 ELSE 0 END AS due,
       CASE WHEN p.due_on <= s.as_of AND r.on_time_qty >= p.ordered_qty THEN 1 ELSE 0 END AS otif,
       MAX(p.ordered_qty - r.received_qty, 0) * p.unit_price_cents AS open_cents
FROM fact_po_line p
JOIN receipt_totals r ON p.line_id = r.line_id
CROSS JOIN report_settings s;

-- Step 3: one row per supplier. The dashboard divides counts to get percentages.
CREATE TEMP VIEW supplier_totals AS
SELECT s.supplier_name, SUM(l.due) AS due, SUM(l.otif) AS otif,
       SUM(l.open_cents) AS open_cents
FROM line_status l
JOIN dim_supplier s ON l.supplier_id = s.supplier_id
GROUP BY s.supplier_name;
