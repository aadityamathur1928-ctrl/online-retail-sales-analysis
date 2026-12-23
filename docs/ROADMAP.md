# Roadmap: 7-day foundation + Phase 2

One small, working commit per day. Each day ends with the script (or queries) still runnable.

## Phase 1 — 7-day foundation (complete)

| Day | Commit | Deliverable |
|---|---|---|
| 1 | `Day 1: project setup, data dictionary, cleaning + KPI pipeline` | README, data dictionary, `clean_and_analyse.py`, first KPI tables/charts |
| 2 | `Day 2: monthly trend and country analysis` | Trend commentary in README, country share table/chart |
| 3 | `Day 3: SQL business questions in SQLite` | `sql/queries.sql` run against a local DB, outputs checked vs pandas |
| 4 | `Day 4: RFM customer segmentation` | RFM table + segment profiles (Champions, Loyal, At-risk, …) |
| 5 | `Day 5: top products and basket insights` | Product ranking, bundle/promote recommendations |
| 6 | `Day 6: findings memo and limitations` | One-page business memo in README/docs |
| 7 | `Day 7: polish, reproducibility check, final README` | Fresh-clone run test, screenshots/charts, clean commit history |

## Phase 2 — deeper analysis (Days 8–14)

Days 8–14 extend the finished foundation with genuine analysis only. If a day is
already in `git log`, it is done — move to the next unfinished day.

| Day | Commit | Deliverable |
|---|---|---|
| 8 | `Day 8: RFM customer clustering with K-Means` | Log-scaled RFM K-Means model, k selection check, cluster profiles, comparison with rule-based segments and charts |
| 9 | `Day 9: cancellations and returns analysis` | Quantify cancelled invoices, units and value by month, country and product; cancellation-rate chart and what it means for net revenue |
| 10 | `Day 10: cohort retention analysis` | Monthly first-purchase cohorts × months-since-first-order retention matrix, heatmap and business commentary |
| 11 | `Day 11: customer concentration and value` | Pareto curve (share of customers vs revenue), order-value distribution, top-customer dependency and a simple CLV proxy |
| 12 | `Day 12: price bands and order sizes` | Revenue by unit-price band and basket value band, wholesale vs small-order mix, promotion implications |
| 13 | `Day 13: monthly revenue forecast baseline` | Simple transparent baseline forecast (seasonal naive / moving average) with a backtest error and limits given 13 months of data |
| 14 | `Day 14: Phase 2 synthesis and final polish` | Update findings memo and README with Phase 2 insights, refresh charts, fresh-clone reproducibility check |

## Rules

- Never commit the raw `.xlsx` or local database; keep outputs small (CSV/PNG).
- Write findings in business language, not just code output.
- Every number must come from a script or query that can be re-run from the repo.
