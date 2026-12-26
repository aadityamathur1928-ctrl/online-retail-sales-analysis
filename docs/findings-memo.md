# Findings memo: what to do with this sales data

**For:** a small online retailer selling mainly to trade/small-retail buyers
**Data:** UK non-store retailer, 1 Dec 2010 – 9 Dec 2011 (cleaned: 392,692 rows)
**RFM snapshot:** 10 Dec 2011, the day after the last cleaned invoice

## Headline

Revenue was **£8,887,208.89** from **18,532 orders** and **4,338 identified
customers** (average order £479.56). The business is concentrated in three
ways that matter for decisions: one home market, one autumn peak, and a
small group of repeat buyers who carry most of the money. Product
promotion should be careful: the single biggest product line is a one-off
bulk invoice, not a proven best-seller.

## What the evidence says

1. **The peak is autumn, and it brings new buyers.** Nov 2011 was the
   biggest full month (£1,156,205.61). Sep–Nov together were £3,142,538.26,
   35.36% of the year's revenue. Sep grew 47.61% month-on-month mainly
   because customers rose 35.40% and orders 37.11%, not only because baskets
   grew. Stock and staffing should be ready before September, not in
   November. (Dec 2011 is only 1–9 Dec, so it is not a demand collapse.)

2. **The UK is the business; other markets are small.** The United Kingdom
   is £7,285,024.64 (81.97% of revenue). The Netherlands (3.21%) and EIRE
   (2.98%) are next. International effort is a growth option, not the
   current engine — protect the home market first.

3. **A small group of loyal buyers carries revenue.** Champions are 795
   customers (18.33%) but £5,480,751.83 (61.67%) of revenue. Overall 65.58%
   of identified customers ordered more than once. Losing a Champion costs
   far more than losing a one-time buyer, so service, stock availability
   and account contact should favour this group.

4. **Most buyers stock whole ranges, in large baskets.** Invoices with real
   products hold a median of 15 distinct products (mean 20.99); 65.54% hold
   at least 10. Colour/design families are bought together — e.g. pink and
   red retrospot bags (546 shared orders), and the two Christmas paper-chain
   kits (451). Range-completion prompts ("other colours/designs also
   stocked") fit how these buyers already shop.

5. **Do not promote the top revenue line blindly.** `PAPER CRAFT , LITTLE
   BIRDIE` (£168,469.60) came from one invoice (80,995 units, one customer).
   Similar one-invoice effects inflate `PICNIC BASKET WICKER 60 PIECES`.
   The believable, widespread sellers are different: `REGENCY CAKESTAND 3
   TIER` (£142,264.75 across 1,703 orders), `WHITE HANGING HEART T-LIGHT
   HOLDER` (1,971 orders, the widest reach) and `JUMBO BAG RED RETROSPOT`
   (1,600 orders). No single product dominates: the top 10 real products
   are only 9.65% of product revenue, so breadth matters.

## Recommended priorities

1. **Protect Champions and Loyal buyers** (795 + 216 customers, 68.54% of
   revenue together): reliable stock of widespread sellers, fast issue
   resolution, and a named contact for the largest accounts.
2. **Win back "Can't lose them" personally, before broad offers:** only 86
   customers, but formerly frequent (7.29 orders on average), high-spending
   (£2,686.58 average) and now quiet for ~123 days on average. A personal
   check-in is worth more here than a mass discount.
3. **Convert Promising buyers to a second order:** 527 customers bought
   ~18 days before the snapshot but have only 1–2 orders. A timely
   follow-up (new colours, related range) targets the cheapest growth.
4. **Spend little on Hibernating buyers:** they are the largest group
   (1,325; 30.54%) but only 7.61% of revenue, last buying ~210 days before
   the snapshot. Low-cost reactivation only, if at all.
5. **Verify suspect bulk lines with the business before promoting them** —
   price, pack size and one-off bulk purpose for the lines in finding 5.
6. **Merchandise by family:** group colour/design variants together online
   and in catalogues, based on the bought-together pairs in
   `outputs/frequently_bought_together.csv`. Treat pairs as "stocked
   together", not proof one item causes the other to sell.

## Phase 2 additions (Days 8–13)

7. **Cancellations change net revenue, not the returns story.** Cancelled
   value is £893,979.73, 7.75% of gross sales (£11.54m). Two reversed
   invoices drive the January and December spikes, and fee/manual codes
   (`AMAZONFEE`, `M`) make up 42.74% of cancelled value. Report gross,
   cancellations and net revenue together, and check large reversals with
   finance before calling them returns.

8. **About one customer in four orders again the next month.** Averaged
   across cohorts, 23.65% order again one month after their first purchase
   and 28.73% by month six. The Sep and Oct 2011 cohorts (23.41%, 24.02%)
   retain best of the rest. The Dec 2010 cohort is strongest (36.61% in
   month one), but it includes buyers from before the data began.

9. **A few dozen accounts carry about a third of revenue.** The top 1% of
   customers (44 people) bring 32.06% of net revenue, the top 5% (217) 50.46%
   and the top 20% (868) 74.68%. Retention effort for the largest accounts
   is worth more than broad campaigns.

10. **Big invoices drive the business; cheap lines carry the volume.** Lines
    under £2.50 are 62% of lines and 50.25% of net revenue, so a discount
    there gives margin away on the most common purchases. Invoices of £500
    and above are 22.7% of orders and 62.1% of revenue; invoices under £100
    are 1.2% of revenue.

11. **The clusters confirm the segments and show one hidden pocket.** K-Means
    (k = 4) agrees with the rule-based segments: 91.3% of the high-value
    cluster are Champions. The "mid-value regulars" cluster hides 311
    At-risk or "Can't lose them" customers (26.6% of the cluster), which
    deserves its own win-back campaign.

12. **No forecast baseline is good enough yet.** The naive (last month) and
    3-month-average forecasts both miss by about 17% a month and
    under-forecast the autumn climb. With one December, seasonality cannot
    be estimated; any future model should beat about 17% error to add value.

## Limitations — what this data cannot tell us

- Cancelled invoices and rows without a CustomerID are excluded, so guest
  revenue is understated and customer counts cover identified buyers only.
- Dec 2011 is a partial month (to 9 Dec) and RFM recency is measured at
  10 Dec 2011; "recent" partly means buying near the end of the data.
- A few product codes are reused for different descriptions/prices, and
  postage/manual lines (`POST`, `M`, etc.) were excluded from Day 5 product
  rankings — product revenue (£8,737,227.64) therefore differs from total
  cleaned revenue (£8,887,208.89) by £149,981.25.
- This is one retailer over one year of largely wholesale-style baskets;
  do not generalise the figures to the wider market or to single-item
  consumer shopping.

## Evidence

All figures above come from the committed outputs (`outputs/kpi_summary.csv`,
`monthly_revenue.csv`, `revenue_by_country.csv`, `rfm_segment_summary.csv`,
`top_products_real.csv`, `basket_summary.csv`,
`frequently_bought_together.csv`) and are reproduced by running
`python src/clean_and_analyse.py`; SQL in `sql/queries.sql` was checked
against the same numbers on Day 3 (`outputs/sql_vs_pandas_check.csv`, all PASS).
Phase 2 figures (findings 7–12) come from the Day 8–13 outputs listed in
`README.md`, which are generated by `src/cancellations_analysis.py`,
`src/kmeans_segments.py`, `src/cohort_analysis.py`,
`src/concentration_analysis.py`, `src/price_band_analysis.py` and
`src/forecast_baseline.py`.
Detailed day-by-day findings are in `README.md`.
