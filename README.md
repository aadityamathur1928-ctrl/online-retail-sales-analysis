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

- Python (pandas, numpy, matplotlib, openpyxl) for cleaning, KPIs, RFM, cancellation analysis and charts
- scikit-learn for the Day 8 K-Means customer clustering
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
python src/run_sql_queries.py   # Day 3: runs sql/queries.sql in SQLite and checks it vs pandas
python src/cancellations_analysis.py  # Day 9: cancellation rates by month/country/product
python src/kmeans_segments.py   # Day 8: clusters customers on the RFM table from step 1
python src/forecast_baseline.py  # Day 13: naive and 3-month-average revenue forecast backtest
```

Outputs are written to `outputs/` (CSV tables + PNG charts).

## Repository structure

```
data/raw/        raw download (not committed)
data/processed/  cleaned data (not committed)
docs/            data dictionary + roadmap (Phase 1 + Phase 2)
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

### Day 2: monthly trend

`outputs/monthly_revenue.csv` now also shows customers per month, average
order value (AOV = revenue ÷ orders), and month-on-month (MoM) revenue change.

- **The autumn surge brought in more buyers, not just bigger baskets:**
  revenue jumped **47.61% in Sep 2011** (£644,051.04 → £950,690.20), with
  customers up 35.40% (935 → 1,266) and orders up 37.11% (1,280 → 1,755)
  from Aug. Nov 2011, the peak full month, had the most customers (1,664)
  but an AOV of £435.15, below Sep (£541.70) and Oct (£536.88).
- **Earlier months swing sharply:** Feb 2011 is the lowest full month
  (£446,084.92, −21.48% MoM), followed by +33.18% in Mar, −21.16% in Apr
  and +44.62% in May — single-month moves should not be read as steady growth.
- **Scale of the peak season:** Sep–Nov 2011 together brought in
  £3,142,538.26, 35.36% of the year's cleaned revenue; Nov alone was
  2.59× Feb.
- **Partial-month caution:** Dec 2011 covers only 1–9 Dec, so its −55.27%
  MoM change and £664.77 AOV are not comparable with full months and do
  not show a collapse in demand.

### Day 3: SQL business questions in SQLite

`src/clean_and_analyse.py` now also writes the cleaned rows to a local
SQLite database (`data/processed/online_retail.db`, not committed).
`src/run_sql_queries.py` runs every query in `sql/queries.sql` against
that database and saves the answers as `outputs/sql_q1_*.csv` …
`outputs/sql_q6_*.csv`.

- **SQL and pandas agree exactly:** total revenue (£8,887,208.89), all
  13 months, all 37 countries, and the top-20 products and customers
  match the pandas tables with a £0.00 difference (see
  `outputs/sql_vs_pandas_check.csv`, all checks PASS). Either route can
  be used to reproduce the headline numbers.
- **Most spending comes from returning buyers:** 2,845 of 4,338 customers
  (65.58%) ordered more than once, so keeping repeat buyers happy matters
  more than one-off sales.
- **Orders are large, multi-line baskets:** the average order has 21.19
  product lines and 278.01 units. These look like bulk orders placed by
  small retailers rather than single-item consumer purchases, so product
  recommendations should focus on what goes together in a large basket.

### Day 4: RFM customer segmentation

Every customer is scored 1–5 on **Recency** (days since their last order,
measured at 10 Dec 2011, the day after the last cleaned invoice),
**Frequency** (number of orders) and **Monetary** value (total spend).
Scores of 5 are the most recent, most frequent and highest-spending fifth
of customers — for recency, a score of 4–5 means the last order was within
about the most recent month. Frequency uses order-count bands (1 order = 1,
2 = 2, 3–4 = 3, 5–9 = 4, 10+ = 5) because many customers share the same
small order counts. Each customer then sits in exactly one segment
(`outputs/rfm_customers.csv`, with segment totals in
`outputs/rfm_segment_summary.csv`):

| Segment | Who they are | Suggested approach |
|---|---|---|
| Champions | Recent, frequent and high-spending (R/F/M all 4–5) | Protect and reward them first |
| Can't lose them | Cooling off (R 1–2) but formerly frequent, high-spending (F/M 4–5) | Personal win-back before they drift away |
| Loyal | Frequent (F 4–5) and still warm (R 3+), but not Champions | Keep them close; nudge them back up |
| Promising | Recently bought (R 4–5) but only 1–2 orders so far (F 1–2) | Help them to a second order |
| At-risk | Cooling off (R 1–2) after at least 3–4 orders (F 3+) | Reminder or offer before they go dormant |
| Hibernating | Cooling off (R 1–2) with only 1–2 orders (F 1–2) | Low-cost win-back only, if at all |
| Occasional repeat buyers | Everyone else — mainly 3–4 orders, or last bought 1–2 months ago | Regular, low-pressure contact |

- **A small group of best customers carries the business:** Champions are
  795 customers (18.33%) but £5,480,751.83 (61.67%) of revenue. They last
  bought on average 12.2 days before the snapshot, ordered 12.62 times on
  average and spent £6,894.03 on average, so keeping stock and service
  reliable for them matters most.
- **The biggest group is worth the least attention:** Hibernating customers
  are 1,325 people (30.54%) but only £676,413.23 (7.61%) of revenue — on
  average their last order was 209.6 days before the snapshot and most
  ordered only once or twice. Broad marketing spend aimed at them is
  unlikely to pay back.
- **A tiny group needs urgent, personal attention:** "Can't lose them" is
  just 86 customers (1.98%, £231,046.06, 2.60% of revenue), but they
  averaged 7.29 orders and £2,686.58 spend, and their last order was on
  average 122.9 days ago. They used to be valuable and have gone quiet.
- **Recent one-off buyers are the growth pool:** Promising customers are
  527 people (12.15%) who bought 17.6 days ago on average but have only
  1.54 orders on average. Turning them into repeat buyers is a cheaper win
  than chasing customers who have been gone for months. At-risk customers
  (297; 6.85% of customers, £408,915.37) sit between the two: they bought
  regularly before, but their last order averaged 141.6 days ago.

### Day 5: top products and basket insights

Day 1's product table included postage and manual lines, so this step
re-ranks **real products only**, excluding `POST`, `M`, `DOT`, `C2`,
`BANK CHARGES` and `PADS` (£149,981.25 of the cleaned total). Real-product
revenue is £8,737,227.64. The full ranking is in
`outputs/product_ranking.csv` (3,891 code-and-description rows for 3,659
product codes), the top 20 in `outputs/top_products_real.csv` with a chart
in `outputs/top_products_real.png`, basket shape in
`outputs/basket_summary.csv`, and frequently-bought-together pairs in
`outputs/frequently_bought_together.csv`. Pairs are counted by product
code, among the 50 highest-revenue codes only, so the list stays readable.

- **The headline "top product" should not be promoted on this evidence:**
  `PAPER CRAFT , LITTLE BIRDIE` (£168,469.60, 1.93% of product revenue)
  comes from a **single invoice** (80,995 units at £2.08, one customer).
  Two other high rows are similar — `MEDIUM CERAMIC TOP STORAGE JAR`
  (£81,416.73) got £77,183.60 (94.80%) from one of its 195 invoices, and
  `PICNIC BASKET WICKER 60 PIECES` (£39,619.50) got £38,970 from 60 units
  at £649.50 on one invoice, while the same code's "SMALL" version usually
  sells for about £5.95. Check these bulk/pack lines with the business
  before spending promotion money on them.
- **The reliable sellers are widespread, not just high-value:**
  `WHITE HANGING HEART T-LIGHT HOLDER` appears in 1,971 orders
  (856 customers, £100,392.10) — the widest reach of any product — and
  `REGENCY CAKESTAND 3 TIER` brings in the most believable revenue:
  £142,264.75 across 1,703 orders and 881 customers, at about £11.50 a
  unit. `JUMBO BAG RED RETROSPOT` (1,600 orders, £85,040.54), `PARTY
  BUNTING` (1,379 orders) and `ASSORTED COLOUR BIRD ORNAMENT` (1,375)
  follow. Keeping these in stock protects the most baskets.
- **No single product dominates:** the top 10 real products together are
  only 9.65% of product revenue and the top 20 only 13.62%, so range
  breadth matters more than pushing one hero item.
- **Buyers stock whole ranges, in large baskets:** the 18,402 invoices
  containing real products hold a median of 15 distinct products
  (mean 20.99); 65.54% contain at least 10 distinct products and 38.29%
  at least 20. Recommendations should help buyers complete a range,
  not squeeze one extra item into a small basket.
- **Colour/design families are the natural bundles** (orders together;
  share of the first product's orders that also contain the second):
  `JUMBO BAG PINK POLKADOT` with `JUMBO BAG RED RETROSPOT` (546 orders;
  62.69% of pink-bag orders), red with white `HANGING HEART T-LIGHT
  HOLDER` (457; 67.30% of red-holder orders), the two `PAPER CHAIN KIT`
  Christmas designs (451; 46.02%), `HEART OF WICKER SMALL` with `LARGE`
  (407; 42.35%), and `SPOTTY BUNTING` with `PARTY BUNTING` (389; 38.55%).
  "Other colours/designs also stocked" prompts and grouped displays fit
  how these buyers already shop — although, with baskets this large,
  pairs show what is stocked together, not proof that one item causes
  the other to sell.

### Day 6: findings memo and limitations

[`docs/findings-memo.md`](docs/findings-memo.md) pulls Days 1–5 into one
business memo: protect Champions/Loyal buyers first, win back the 86
"Can't lose them" customers personally, convert Promising one-off buyers
to a second order, spend little on Hibernating customers, verify one-off
bulk product lines before promoting them, and merchandise by
colour/design family. It also lists the limits — cancelled/guest orders
excluded, Dec 2011 partial, reused product codes, and one-invoice bulk
lines that inflate individual product totals.

### Day 7: reproducibility check and key charts

On 21 Dec 2026 the full pipeline was re-run from a fresh clone (raw
`Online Retail.xlsx` placed in `data/raw/` as above, since it is not
committed) with `src/clean_and_analyse.py` followed by
`src/run_sql_queries.py`. Every regenerated CSV/PNG in `outputs/` matched
the committed files exactly, and all seven SQL-vs-pandas checks passed
again with £0.00 differences — so anyone following *How to run* gets the
same headline numbers: £8,887,208.89 revenue, 18,532 orders, 4,338
customers, 392,692 cleaned rows.

![Monthly revenue trend](outputs/monthly_revenue.png)

![Revenue by country (top 10)](outputs/revenue_by_country_top10.png)

![Top real products by revenue](outputs/top_products_real.png)

![RFM segment sizes](outputs/rfm_segment_customers.png)

### Day 8: RFM + K-Means customer clustering

The optional extension from the project overview: customers are grouped by
K-Means on log-transformed Recency, Frequency and Monetary values (scaled to
mean 0 / SD 1, `random_state=42`). We use **k = 4**: smaller k gives only
coarse groups, while from k = 5 onward the smallest cluster drops below 8% of
customers and silhouette does not improve. The silhouette score is highest at
k = 2, but that only splits customers into an active/lapsed pair (all k from
2 to 8 are in `outputs/kmeans_k_selection.csv`).

| Cluster | Customers | % customers | % revenue | Avg days since last order | Avg orders | Avg spend |
|---|---:|---:|---:|---:|---:|---:|
| High-value frequent buyers | 714 | 16.46% | 64.91% | 12.2 | 13.75 | £8,079.99 |
| Mid-value regulars | 1,169 | 26.95% | 23.65% | 71.8 | 4.07 | £1,798.11 |
| Recent low-spend buyers | 834 | 19.23% | 5.24% | 17.6 | 2.19 | £558.28 |
| Lapsed low-spend buyers | 1,621 | 37.37% | 6.19% | 181.4 | 1.32 | £339.60 |

- **Revenue is concentrated:** 16.46% of customers (714 high-value frequent
  buyers) bring in 64.91% of revenue, while the 37.37% lapsed low-spend group
  brings in only 6.19%.
- **The clusters agree with the Day 4 rules without using them as input:**
  91.3% of high-value frequent buyers are rule-based Champions, 59.5% of
  recent low-spend buyers are Promising, and 75.6% of lapsed low-spend buyers
  are Hibernating.
- **The real gain is inside "Mid-value regulars":** it mixes 133 Champions
  with 311 At-risk / Can't-lose-them customers (26.6% of the cluster), so the
  average hides a win-back pocket worth a separate campaign. Rule-based
  labels remain the operational segments; clustering is a cross-check and a
  way to spot mixed groups.

Outputs: `kmeans_cluster_summary.csv`, `kmeans_vs_rfm_segments.csv`,
`rfm_kmeans_customers.csv`, `kmeans_k_selection.csv` and the charts below.

![K-Means k selection](outputs/kmeans_k_selection.png)

![K-Means cluster profiles](outputs/kmeans_cluster_profiles.png)

### Day 9: cancellations and returns

`src/cancellations_analysis.py` reads the raw workbook and quantifies every
C-prefixed invoice after removing exact duplicate rows (37 rows), keeping
lines with a valid date, negative quantity and positive price. It compares
those with all valid completed positive invoice lines, including guest
sales, so rates use one universe: cancelled ÷ (completed + cancelled).

- **Scale (all valid invoice lines):** 3,836 cancelled invoices, 9,251 lines,
  275,560 units and **£893,979.73** cancelled, against £10,642,110.80 of
  completed positive sales (19,960 invoices, 5,572,420 units). That is
  **7.75% of gross value** (£893,979.73 of £11,536,090.53 before
  cancellations), **16.12% of invoices** and **4.71% of units**. Netting
  those recorded cancellations leaves **£9,748,131.07** before the existing
  no-CustomerID exclusions.
- **Link to the headline KPI:** the cleaned revenue of £8,887,208.89 covers
  identified customers only. Within that universe, 18,532 completed
  invoices are matched by 3,654 cancelled invoices worth £608,689.47
  (6.41% of £9,495,898.36 gross; netting would leave £8,278,519.42). Another
  182 cancelled invoices worth £285,290.26 have no CustomerID and are in the
  all-line totals only. These are mechanical period nets: the file has no
  original-invoice link, so some C lines may reverse sales outside the
  dataset dates.
- **Invoice count overstates the day-to-day risk; a few reversals drive the
  value:** the median cancelled invoice is £16.84 against a £233.05 mean,
  and the 10 largest cancelled invoices carry 44.67% of cancelled value.
  Manage by value and reason, not just cancellation count.
- **The two biggest stock reversals explain the spike months:** the Day 5
  "top product" `PAPER CRAFT , LITTLE BIRDIE` (£168,469.60) was reversed by
  C581484 on 9 Dec 2011; its net after cancellations is **£0**.
  `MEDIUM CERAMIC TOP STORAGE JAR` has £81,700.92 completed sales but
  £77,479.64 cancelled (C541433 in Jan 2011), leaving £4,221.28. These two
  invoices drive Jan 2011's 16.00% and Dec 2011's 24.33% value cancellation
  rates. Outside January, every full month is between 3.08% and 8.49%
  (Nov 2011: 3.08%, Sep 2011: 3.55%); Dec 2011 covers only 1–9 Dec.
- **Cancellations are not all merchandise returns:** `AMAZONFEE`
  (£235,281.59, 26.32% of cancelled value) and `M` / Manual (£146,784.46,
  16.42%) are fee/manual adjustment codes and together are 42.74% of
  cancelled value. Keep them in the revenue reconciliation, but do not read
  them as physical returns or use raw cancellation value as a returns rate.
- **Geography follows the home market:** the UK accounts for £812,491.79
  (90.88%) of cancelled value at an 8.28% value rate. EIRE (£20,147.14,
  6.64%) and France (£12,308.26, 5.55%) follow by value. Singapore
  (£12,158.90, 36.36%) and Hong Kong (£5,574.76, 26.47%) have high rates on
  only 3 and 4 cancelled invoices — worth checking, not a trend.
- **Net-revenue action:** report gross sales, cancellations and net revenue
  together; treat `PAPER CRAFT` and `MEDIUM CERAMIC` as reversed/volatile,
  not reliable top sellers, and review large C lines with finance before
  calling them returns.

Outputs: `cancellations_summary.csv`, `cancellations_by_month.csv`,
`cancellations_by_country.csv`, `cancellations_by_product.csv`,
`top_cancelled_products.csv`, `top_cancelled_invoices.csv` and the chart
below.

![Monthly cancellation rate](outputs/monthly_cancellation_rate.png)

### Day 10: cohort retention

`src/cohort_analysis.py` groups identified customers by the month of their
first valid purchase and counts how many came back in each later month. It
uses the same cleaning as the KPI pipeline. December 2011 is partial (data
ends 9 Dec), so only the 12 cohorts from Dec 2010 to Nov 2011 are measured,
and only through Nov 2011.

- **Typical customer returns about one in four in the next month:** averaged
  across cohorts, **23.65%** of customers order again one month after their
  first purchase, **26.92%** after three months and **28.73%** after six
  months (weighted by cohort size, with the cohorts that have reached each
  month).
- **The Dec 2010 cohort is the strongest:** 885 customers, the largest group
  by a wide margin. **36.61%** come back in month 1, and **50.28%** are
  active in month 11 (Nov 2011, Black Friday and pre-Christmas period). Its
  first-month retention is well above every later cohort.
- **Later cohorts settle lower:** Jan–Aug 2011 cohorts (169–452 customers)
  mostly retain **15–22%** in month 1. The Sep and Oct 2011 cohorts are at
  **23.41%** and **24.02%**, the best of the rest and a sign that autumn
  buyers come back more often.
- **Caveat on the first cohort:** the data starts on 1 Dec 2010, so the Dec
  2010 cohort includes customers who had already bought before the dataset
  began. Read its high retention as a mix of new and existing buyers, not
  purely new ones.

Output: `outputs/cohort_retention_counts.csv` (active customers per cohort
and months since first purchase) and `outputs/cohort_retention_pct.csv` (the
same as a percentage of cohort size). Blank cells are months not yet observed.
The heatmap below shows the same percentages at a glance: the diagonal edge
is where observation stops, and the Dec 2010 row stays darkest through
month 11.

![Cohort retention heatmap](outputs/cohort_retention_heatmap.png)

### Day 11: customer concentration

`src/concentration_analysis.py` ranks the 4,338 identified customers by net
revenue (cancellations excluded, same cleaning as the KPI pipeline) and shows
how much of the total each top group brings in.

- **A small group carries the business:** the top 1% of customers (44 people)
  generate **32.06%** of net revenue (£2.85m of £8.89m).
- **Top 5% is about half:** 217 customers account for **50.46%** of revenue.
- **Top 20% is three quarters:** 868 customers account for **74.68%**. The
  bottom half of customers together adds only about 8% (100% minus 92.19% for
  the top 50%).
- **What it means:** losing or failing to retain a few dozen large accounts
  would move monthly revenue far more than any change in the long tail. Retention
  effort for the top 1–5% (account management, early contact with lapsing big
  buyers) is worth more than broad campaigns.

Output: `outputs/customer_concentration_summary.csv` (revenue share for the top
1%, 5%, 10%, 20% and 50% of customers).

### Day 12: price bands and order sizes

`src/price_band_analysis.py` splits net revenue two ways: by the unit price of
each line, and by the total value of each invoice (cancellations excluded).

- **Half of revenue comes from items under £2.50:** lines priced below £2.50
  make up 62% of sold lines and 50.25% of net revenue (11.75% + 38.50%).
  Items at £10 and above are 7.52% of revenue.
- **Big orders drive the business:** invoices of £500 or more are 22.7% of
  orders (4,210 of 18,532) but 62.1% of revenue (£5.52m of £8.89m).
- **Small baskets matter little:** invoices under £100 are 11.8% of orders and
  only 1.2% of revenue.
- **Promotion implications:** a discount on cheap lines reaches half of revenue
  but risks giving away margin on the most common purchases. Promotions aimed
  at the mass of small baskets are unlikely to move revenue much. The stronger
  lever is keeping the large, mostly wholesale-style orders (linked to the Day 11
  concentration finding). Test any price change on a subset of buyers before
  rolling it out.

Outputs: `outputs/price_band_summary.csv` (lines, units and revenue per unit-price
band) and `outputs/order_value_band_summary.csv` (orders and revenue per invoice
value band, with a `wholesale_scale` flag for invoices of £500 and above).

### Day 13: monthly revenue forecast baseline

`src/forecast_baseline.py` tests two simple forecasts of next month's revenue on
the 12 complete months (Dec 2010 to Nov 2011; Dec 2011 is partial and excluded).
Each forecast uses only earlier months, tested month by month from Mar to Nov 2011.

- **Naive (last month's revenue):** misses by 17.0% on average (£124k a month).
- **3-month average:** misses by 16.8% on average (£144k a month), and does
  better in Jul and Aug 2011 but worse in Mar to May and Sep to Nov.
- **Both under-forecast the autumn climb:** revenue rose from about £600k in
  Jul to £1.16m in Nov, and neither baseline followed that growth.
- **What it means:** with one year of data, seasonality cannot be estimated
  yet (only one December), so a baseline like this is a reference point, not a
  planning forecast. Any future model should beat about 17% error to add value.

Outputs: `outputs/forecast_backtest.csv` (month-by-month actual vs each forecast,
with absolute errors).

## Limitations

- Cancelled invoices (InvoiceNo starting with `C`) are excluded from revenue KPIs.
- Rows without `CustomerID` are excluded; guest revenue is therefore understated.
- `UnitPrice` includes some zero/negative adjustment lines, excluded from KPIs.
- RFM segments are a snapshot at 10 Dec 2011, the day after the last cleaned
  invoice; "recent" partly means buying near the end of the dataset period,
  and Dec 2011 is only a partial month.
- Day 5 product rankings exclude non-product codes (`POST`, `M`, `DOT`,
  `C2`, `BANK CHARGES`, `PADS`). Some product codes are reused for
  different descriptions and prices (e.g. `22502`), and a few
  single-invoice bulk lines dominate individual product totals — verify
  those before promotion decisions. Basket pairs count codes bought on
  the same invoice by largely wholesale buyers, so they show ranges
  stocked together, not causal demand.
- Cancelled and returned lines cannot be linked to their original invoice;
  C-prefixed entries also mix merchandise with fee/manual adjustments (e.g.
  `AMAZONFEE`, `M`), and 182 cancelled invoices lack a CustomerID.
- This is one retailer over one year; do not generalise to the whole market.

## Daily plan

See `docs/ROADMAP.md` — Phase 1 (Days 1–7) is complete; Phase 2 (Days 8–14)
adds deeper analysis, one small commit at a time.
