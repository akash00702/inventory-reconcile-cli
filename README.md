# Inventory Reconcile CLI

Compare a report of expected stock with a physical count. The tool lists only exceptions: missing SKUs, unexpected SKUs, and quantity differences.

## Try it

With Python 3.9 or later, run:

```sh
python3 reconcile.py expected.csv counted.csv
python3 -m unittest -v
```

The sample reports three differences: BLT-20 is short by 2, CLP-01 is absent from the count (not the same as an explicit count of zero), and WSH-03 appears only in the count. Rows are sorted by SKU. Delta is counted minus expected, and is null when either side is absent.

## Input and exit codes

Use UTF-8 CSV with header `sku,quantity`. A UTF-8 BOM is accepted. SKUs are case-sensitive: 1–32 ASCII letters, digits, hyphens, or underscores; the first character must be a letter or digit. Quantities are integers 0–999,999,999 without leading zeros. Duplicate SKUs, blank rows and invalid rows are errors. Each input is limited to 1 MiB and 5,000 data rows.

- **0:** Same inventory.
- **1:** Differences; inspect the JSON on standard output.
- **2:** Invalid input or usage. Diagnostics go to standard error; there is no partial report.

The CLI does not change the inputs, use a database, or connect to a network. Built with AI assistance. Both examples are synthetic.
