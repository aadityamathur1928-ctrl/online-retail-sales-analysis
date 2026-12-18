# Online Retail Sales Analysis

A portfolio project for Data Analyst / Business Analyst roles using the public
UCI Online Retail dataset (a UK-based, non-store online retailer, Dec 2010–Dec 2011 in the file).

## Business questions

1. How did revenue and orders trend month to month?
2. Which countries and products drive most revenue?
3. Who are the most valuable customers, and how repeat is purchasing?
4. Which products should a business promote, bundle, or review?
5. What are the data-quality limits (cancellations, missing customers, returns)?

## Dataset

- Source: UCI Machine Learning Repository — Online Retail
  https://archive.ics.uci.edu/dataset/352/online+retail
- File used: `Online Retail.xlsx` (downloaded to `data/raw/`, not committed — see `.gitignore`)
- Licence/credit: please credit UCI / the dataset creators when reusing. See `docs/data-dictionary.md`.

## Tools

- Python (pandas, matplotlib, openpyxl) for cleaning, KPIs, RFM and charts
- SQL (SQLite-compatible queries in `sql/queries.sql`)

## KPI definitions

| KPI | Definition |
|---|---|
| Revenue | Sum of `Quantity × UnitPrice` on non-cancelled invoices with positive quantity/price |
| Orders | Distinct `InvoiceNo` |
| Customers | Distinct `CustomerID` (guest checkouts without ID are excluded — see Limitations) |
| Average order value | Revenue ÷ Orders |

## How to run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# place "Online Retail.xlsx" in data/raw/ (download link above)
python src/clean_and_analyse.py
```

Outputs are written to `outputs/` (CSV tables + PNG charts).

## Repository structure

```
data/raw/        raw download (not committed)
data/processed/  cleaned data (not committed)
docs/            data dictionary + 7-day roadmap
outputs/         KPI tables and charts (committed)
sql/             SQLite queries answering the business questions
src/             reproducible Python pipeline
```

## Findings

Day 1 results from `src/clean_and_analyse.py` (cleaned rows: 392,692;
see `outputs/kpi_summary.csv` and `outputs/data_quality.csv`):

- **Revenue £8,887,208.89** across **18,532 orders** and **4,338 customers**
  (1 Dec 2010 – 9 Dec 2011); average order value **£479.56**.
- **Seasonal peak:** revenue climbs through autumn to a peak in **Nov 2011
  (£1,156,205.61, 2,657 orders)**; the lowest full month is Feb 2011
  (£446,084.92). Dec 2011 is a partial month (to 9 Dec only).
- **Home-market concentration:** the United Kingdom accounts for **81.97%**
  of revenue (£7,285,024.64); the next largest countries are the
  Netherlands (3.21%) and EIRE (2.98%) — see `outputs/revenue_by_country.csv`.
- **Repeat behaviour:** 2,845 of 4,338 customers ordered more than once (65.58%).
- **Top product by revenue:** `PAPER CRAFT , LITTLE BIRDIE` (£168,469.60).
  Note non-product lines such as `POST` (postage) and `M` (Manual) also appear
  in the raw ranking and are handled properly on Day 5.
- Charts: `outputs/monthly_revenue.png`, `outputs/revenue_by_country_top10.png`.

## Limitations

- Cancelled invoices (InvoiceNo starting with `C`) are excluded from revenue KPIs.
- Rows without `CustomerID` are excluded; guest revenue is therefore understated.
- `UnitPrice` includes some zero/negative adjustment lines, excluded from KPIs.
- This is one retailer over one year; do not generalise to the whole market.

## Daily plan

See `docs/ROADMAP.md` — one small commit per day for 7 days.
