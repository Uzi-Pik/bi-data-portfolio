"""Build an offline procurement and inventory report for a fictional factory."""
import argparse
import csv
from html import escape
from pathlib import Path
import sqlite3

BASE = Path(__file__).resolve().parent
AS_OF = '2026-03-16'
INPUTS = (
    ('suppliers', 'dim_supplier', ('supplier_id', 'supplier_name'), ()),
    ('items', 'dim_item', ('item_id', 'item_name', 'unit'), ()),
    ('po_lines', 'fact_po_line', ('line_id', 'supplier_id', 'item_id', 'due_on', 'ordered_qty', 'unit_price_cents'), (4, 5)),
    ('receipts', 'fact_receipt', ('receipt_id', 'line_id', 'received_on', 'quantity'), (3,)),
    ('inventory', 'fact_inventory_snapshot', ('item_id', 'on_hand', 'reserved'), (1, 2)),
    ('production_requirements', 'fact_production_need', ('work_order_id', 'item_id', 'required_on', 'quantity'), (3,)),
)


def model(input_dir=BASE / 'data'):
    db = sqlite3.connect(':memory:')
    db.row_factory = sqlite3.Row
    try:
        db.executescript((BASE / 'sql/model.sql').read_text(encoding='utf-8'))
        for name, table, columns, integers in INPUTS:
            with (input_dir / f'{name}.csv').open(newline='', encoding='utf-8-sig') as f:
                rows = csv.DictReader(f)
                if tuple(rows.fieldnames or ()) != columns:
                    raise ValueError(f'Unexpected columns in {name}.csv')
                db.executemany(f'INSERT INTO {table} VALUES ({",".join("?" for _ in columns)})',
                               (tuple(int(row[col]) if i in integers else row[col]
                                      for i, col in enumerate(columns)) for row in rows))
        db.execute('CREATE TEMP TABLE report_settings (as_of TEXT NOT NULL)')
        db.execute('INSERT INTO report_settings VALUES (?)', (AS_OF,))
        for name in ('metrics', 'shortages'):
            db.executescript((BASE / f'sql/{name}.sql').read_text(encoding='utf-8'))
        return db
    except Exception:
        db.close()
        raise


def report(db):
    suppliers = [dict(row) for row in db.execute('SELECT * FROM supplier_totals ORDER BY supplier_name')]
    for row in suppliers:
        row['otif_pct'] = round(100 * row['otif'] / row['due'], 1) if row['due'] else None
    shortages = db.execute('SELECT * FROM component_shortages ORDER BY gap DESC, item_name').fetchall()
    gaps = [row for row in shortages if row['gap'] and row['gap'] > 0]
    unknown = [row for row in shortages if row['gap'] is None]
    met = sum(row['otif'] for row in suppliers)
    due = sum(row['due'] for row in suppliers)
    return dict(suppliers=suppliers, shortages=shortages, gaps=len(gaps), unknown=len(unknown),
                met=met, due=due, exposure=sum(row['open_cents'] for row in suppliers))


def money(cents):
    dollars, remainder = divmod(cents, 100)
    return f'${dollars:,}.{remainder:02}'


def percent(value):
    return 'N/A' if value is None else f'{value:.1f}%'


def render(db):
    data = report(db)
    items = ''.join(
        f'<li><strong>{escape(row["supplier_name"])}</strong>'
        f'<div class="scale" aria-hidden="true"><span style="width:{row["otif_pct"] or 0}%"></span></div>'
        f'<span>{percent(row["otif_pct"])}</span><small>{row["otif"]} of {row["due"]} due lines · {money(row["open_cents"])} open</small></li>'
        for row in data['suppliers'])
    needs = ''.join(
        f'<li class="need"><strong>{escape(row["item_name"])}</strong>'
        f'<span>{("Unknown" if row["gap"] is None else str(row["gap"]) + " " + escape(row["unit"] ))}</span>'
        f'<small>{row["required"]} needed · {row["available"] if row["available"] is not None else "unknown"} available</small></li>'
        for row in data['shortages'])
    pct = percent(100 * data['met'] / data['due'] if data['due'] else None)
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Factory procurement &amp; inventory dashboard</title><style>
*{{box-sizing:border-box}}body{{margin:0;color:#251f21;background:#f4efec;font:16px/1.45 system-ui,sans-serif}}
main{{max-width:1000px;margin:18px auto;padding:clamp(16px,4vw,36px);background:#fff;border-radius:18px}}
h1,h2{{line-height:1.12;margin:.4em 0}}h1{{font-size:clamp(1.7rem,5vw,2.8rem)}}h2{{font-size:1.2rem}}
p,small{{color:#585254}}.label{{font-size:.8rem;letter-spacing:.08em;text-transform:uppercase;color:#38665a;font-weight:650}}
.cards,.split{{display:grid;gap:12px;margin-top:22px}}.cards{{grid-template-columns:repeat(2,minmax(0,1fr))}}
article,section{{padding:14px;border:1px solid #eae9ea;border-radius:9px}}article strong{{display:block;font-size:clamp(1.2rem,4vw,1.55rem)}}
ul{{list-style:none;padding:0;margin:0}}li{{display:grid;grid-template-columns:minmax(5rem,1fr) minmax(25px,.5fr) auto;align-items:center;gap:4px 9px;padding:10px 0;border-bottom:1px solid #eae9ea}}
li.need{{grid-template-columns:1fr auto}}li:last-child{{border:0}}li small{{grid-column:1/-1}}.scale{{height:8px;background:#eae9ea;border-radius:12px}}
.scale span{{display:block;background:#73a89a;height:100%;border-radius:12px}}
@media(min-width:760px){{.cards{{grid-template-columns:repeat(4,1fr)}}.split{{grid-template-columns:1fr 1fr}}}}
@media(max-width:420px){{main{{margin:0;border-radius:0}}}}
</style></head><body><main><header><span class="label">Fictional factory · Snapshot: {AS_OF}</span>
<h1>Factory procurement &amp; inventory</h1><p>Supplier delivery, open purchase orders and components at risk for the next seven days of production.</p></header>
<div class="cards"><article>PO lines due<strong>{data['due']}</strong></article>
<article>On time &amp; in full<strong>{pct}</strong></article>
<article>Open PO value<strong>{money(data['exposure'])}</strong></article>
<article>Items with gaps<strong>{data['gaps']}</strong><small>{data['unknown']} missing snapshots</small></article></div>
<div class="split"><section><h2>Supplier delivery</h2><ul>{items}</ul></section>
<section><h2>Component gap by item</h2><ul>{needs}</ul></section></div>
<p><small>Rates use PO lines due by the snapshot date. Open PO value is the remaining quantity at PO price, in USD, not an accounts-payable balance. The component gap uses on-hand stock less reservations and excludes future receipts.</small></p>
</main></body></html>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=BASE / 'output/dashboard.html')
    args = parser.parse_args()
    db = model()
    try:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(render(db), encoding='utf-8')
    finally:
        db.close()
    print(f'Report: {args.output}')


if __name__ == '__main__':
    main()
