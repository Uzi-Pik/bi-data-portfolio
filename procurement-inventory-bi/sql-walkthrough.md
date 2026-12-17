# SQL walkthrough

Start with three building blocks: `JOIN` matches rows, `GROUP BY` tells SQL what should count as one group, and `SUM` adds values within it. The report uses small views to make the steps easier to read. You do not need window functions, dbt, a cloud warehouse or a paid tool.

## 1. Add up receipts before counting order lines

Open [`data/receipts.csv`](data/receipts.csv). Order line `PO100-01` has two receipts: 40 units on March 3 and 60 on March 5. In [`sql/metrics.sql`](sql/metrics.sql), the `receipt_totals` view groups by order line, so these become a single row with 100 units. A `LEFT JOIN` keeps lines without receipts in the report. The `CASE` inside one `SUM` counts only units received by that line's due date.

## 2. Count due lines and lines that arrived in full

`line_status` gives each line a `1` or `0` for two questions: Was it due? Did the full quantity arrive on time? `supplier_totals` then adds the flags. The SQL behind the total uses this pattern:

```sql
SELECT supplier_id, SUM(due) AS due_lines, SUM(otif) AS on_time_lines
FROM line_status
GROUP BY supplier_id;
```

Python divides the counts for the dashboard. In the sample, North Foundry has one on-time line out of three due. Across all suppliers, four out of seven are on time and in full, or 57.1%. Dividing the total counts is different from averaging the supplier percentages.

## 3. Compare stock with production needs

[`sql/shortages.sql`](sql/shortages.sql) first adds the next seven days of demand per item, then joins to stock. The drive shaft sample has 55 units needed and 15 available after reservations, leaving a gap of 40. If a stock row is missing, it shows as unknown instead of pretending the factory has zero stock.
