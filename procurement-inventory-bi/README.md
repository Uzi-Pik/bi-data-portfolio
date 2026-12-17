# Factory procurement & inventory dashboard

A fictional factory wants to know which suppliers deliver on time, how much is still open on purchase orders, and which components might be short for next week's production. This practice project turns six small CSVs into a one-page dashboard.

```sh
python build_dashboard.py
python -m unittest -v
```

Open `output/dashboard.html` in your browser. It works offline. SQL counts and totals the rows; Python works out the percentages and creates the report. Follow the [SQL walkthrough](sql-walkthrough.md) to trace a sample order from the raw CSV to a supplier total.

| Metric | What it means |
| --- | --- |
| PO lines due | Lines with a due date on or before the snapshot. |
| On time and in full | Of the due lines, the share for which the full quantity arrived by the due date. Two partial deliveries can add up to one complete line. |
| Open PO value | Still-open units × purchase-order unit price. This is not what the company owes suppliers. |
| Component gap | The amount needed to cover the next seven days after subtracting on-hand stock less reservations. Missing stock records are shown as unknown. |

The snapshot is fixed at 2026-03-16. This sample assumes one factory, one currency (USD), and no cancellations or returns. Future receipts do not count toward current availability.
