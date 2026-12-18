# BI & data portfolio

This repo has two practice projects built with fictional factory data: a dashboard for supplier deliveries, open orders, and stock shortages, and a tool that imports purchase order updates from CSV. Both run offline with Python 3.10+ and built-in SQLite. No extra packages or credentials are required.

| Project | Start here |
| --- | --- |
| [Factory procurement & inventory BI](procurement-inventory-bi/) | Supplier delivery rates, open purchase-order value and the components that may be short for production. The [SQL walkthrough](procurement-inventory-bi/sql-walkthrough.md) explains the joins and totals using the sample data. |
| [Purchase-order CSV loader](purchase-order-etl/) | Load new and changed order lines, leave the latest version in place and record invalid rows. |

Run the tests from this folder:

```sh
python -m unittest discover -s procurement-inventory-bi -v
python -m unittest discover -s purchase-order-etl -v
```

These are practice projects, not systems from an employer. The data is fictional.
