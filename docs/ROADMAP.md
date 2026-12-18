# 7-day daily commit plan

One small, working commit per day. Each day ends with the script (or queries) still runnable.

| Day | Commit | Deliverable |
|---|---|---|
| 1 | `Day 1: project setup, data dictionary, cleaning + KPI pipeline` | README, data dictionary, `clean_and_analyse.py`, first KPI tables/charts |
| 2 | `Day 2: monthly trend and country analysis` | Trend commentary in README, country share table/chart |
| 3 | `Day 3: SQL business questions in SQLite` | `sql/queries.sql` run against a local DB, outputs checked vs pandas |
| 4 | `Day 4: RFM customer segmentation` | RFM table + segment profiles (Champions, Loyal, At-risk, …) |
| 5 | `Day 5: top products and basket insights` | Product ranking, bundle/promote recommendations |
| 6 | `Day 6: findings memo and limitations` | One-page business memo in README/docs |
| 7 | `Day 7: polish, reproducibility check, final README` | Fresh-clone run test, screenshots/charts, clean commit history |

Rules: never commit the raw `.xlsx` or local database; keep outputs small (CSV/PNG);
write findings in business language, not just code output.
