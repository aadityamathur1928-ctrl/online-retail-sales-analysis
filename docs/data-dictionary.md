# Data dictionary — UCI Online Retail

Source: https://archive.ics.uci.edu/dataset/352/online+retail
File: `Online Retail.xlsx`, sheet `Online Retail`. One row = one product line on one invoice.

| Column | Type | Meaning | Known issues |
|---|---|---|---|
| InvoiceNo | text | Invoice number; prefix `C` = cancellation | Cancellations need separate handling |
| StockCode | text | Product code | Some non-product codes (e.g. POST, M) |
| Description | text | Product name | Missing for some non-product lines |
| Quantity | int | Units on this line | Negative values on cancellations/returns |
| InvoiceDate | datetime | Purchase date/time | — |
| UnitPrice | float | Price per unit in GBP | Zero/negative adjustment lines exist |
| CustomerID | float | Customer identifier | Missing for guest checkouts |
| Country | text | Customer country | — |
| Revenue (derived) | float | `Quantity × UnitPrice` | Computed in `src/clean_and_analyse.py` |

Cleaning applied for KPIs (counted in `outputs/data_quality.csv`):
drop rows missing CustomerID/InvoiceDate → drop cancellations (`C` prefix) →
keep Quantity > 0 and UnitPrice > 0 → de-duplicate exact rows.
