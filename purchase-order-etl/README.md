# Purchase-order CSV loader

A fictional factory receives purchase-order updates in CSV files. Sometimes a file is sent twice, or an older update arrives late. This Python practice project keeps a single current row per order line in SQLite. Start with the two example CSVs, then read the simple SELECT, INSERT and UPDATE statements in the loader.

```sh
python load_orders.py
python load_orders.py    # same files again: both report replayed
python -m unittest -v
```

It runs on Python 3.10+ and creates `output/orders.sqlite`, which can be opened with a SQLite client. To load specific files, run `python load_orders.py --db output/orders.sqlite data/2026-03-10.csv data/2026-03-11.csv`.

| Rule | What happens |
| --- | --- |
| Same batch ID and SHA-256 | No writes. The receipt reports the original counts and `replayed`. The sample CLI uses the file stem as the batch ID. |
| Same batch ID, different bytes | The load is rejected without changing the previous batch. |
| Higher line revision | The full row replaces the current version. |
| Lower line revision | The data is left unchanged and the row is counted as stale. |
| Same revision, same normalized values | No change; the row counts as unchanged. |
| Same revision, different normalized values or invalid field | Log the record number, line ID and reason. Valid rows can still load. |
| Broken CSV structure or database failure | No partial batch. The current rows, batch row and rejects commit together or roll back together. |

The first file inserts three lines. The second inserts one, updates one, sees one unchanged and one stale, and rejects two. The incoming PO line data uses the same columns as the BI example plus `revision`, but it is a separate runnable fixture. It is not wired into the BI snapshot, which has its own cutoff, receipt and stock data. This is a single-source, single-currency example without deletions, cancellation events or ingestion scheduling. A production feed would use source-provided immutable batch IDs and a monitored error queue.
