# BI & data portfolio

Two practice projects set in a fictional factory. One answers a few reporting questions about day-to-day operations. The other shows how purchase-order updates can be loaded from CSV. Both run offline with Python 3.10+ and SQLite (included with Python). No extra software, credentials or packages are needed to run the examples.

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
