"""Run sql/queries.sql against a local SQLite DB and check it vs pandas.

Run from the repo root:
    python src/run_sql_queries.py

The cleaned `sales` table is rebuilt from the raw file with the same
cleaning rules as src/clean_and_analyse.py, written to
data/processed/online_retail.db (gitignored), then every numbered query
in sql/queries.sql is run and saved under outputs/ as sql_q<N>_*.csv.
Results are compared with the pandas outputs in outputs/ and summarised
in outputs/sql_vs_pandas_check.csv. The script exits non-zero on a mismatch.
"""
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from clean_and_analyse import DB_PATH, OUT, load_clean, write_sales_db  # noqa: E402

SQL_PATH = ROOT / "sql" / "queries.sql"
OUTPUT_FILES = {
    1: "sql_q1_monthly_revenue.csv",
    2: "sql_q2_revenue_by_country.csv",
    3: "sql_q3_top_products.csv",
    4: "sql_q4_top_customers.csv",
    5: "sql_q5_repeat_purchase_rate.csv",
    6: "sql_q6_basket_size.csv",
}
# SQL sums rows in DB order, pandas sums in frame order; allow a few pence.
TOL = 0.05


def parse_queries(text: str) -> dict[int, str]:
    """Extract the SQL under each '-- Q<n>.' heading in queries.sql."""
    parts = re.split(r"(?m)^-- Q(\d+)\.\s*[^\n]*\n", text)
    queries: dict[int, str] = {}
    # re.split with one group yields [pre, n1, body1, n2, body2, ...]
    for i in range(1, len(parts), 2):
        body = parts[i + 1]
        sql_lines = [ln for ln in body.splitlines() if not ln.strip().startswith("--")]
        sql = "\n".join(sql_lines).strip().rstrip(";").strip()
        if sql:
            queries[int(parts[i])] = sql
    return queries


def money_diff(left: pd.Series, right: pd.Series) -> float:
    return float((left.astype(float) - right.astype(float)).abs().max())


def main() -> None:
    clean, _quality = load_clean()
    write_sales_db(clean, DB_PATH)

    queries = parse_queries(SQL_PATH.read_text())
    if sorted(queries) != sorted(OUTPUT_FILES):
        raise ValueError(f"Expected queries {sorted(OUTPUT_FILES)}, got {sorted(queries)}")

    results: dict[int, pd.DataFrame] = {}
    with sqlite3.connect(DB_PATH) as con:
        total_sql = float(pd.read_sql_query("SELECT ROUND(SUM(Revenue), 2) AS r FROM sales", con).iloc[0, 0])
        for n in sorted(queries):
            results[n] = pd.read_sql_query(queries[n], con)
            results[n].to_csv(OUT / OUTPUT_FILES[n], index=False)
            print(f"Q{n}: {len(results[n])} rows -> outputs/{OUTPUT_FILES[n]}")

    checks: list[dict[str, str]] = []

    def record(name: str, ok: bool, detail: str) -> None:
        checks.append({"check": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    # Total revenue vs the pandas KPI summary.
    kpis = pd.read_csv(OUT / "kpi_summary.csv").set_index("metric")["value"]
    total_diff = abs(total_sql - float(kpis["total_revenue_gbp"]))
    record("total_revenue", total_diff <= TOL, f"SQL £{total_sql:,.2f} vs pandas £{float(kpis['total_revenue_gbp']):,.2f} (diff £{total_diff:.2f})")

    # Q1 monthly revenue/orders vs pandas monthly table.
    monthly = pd.read_csv(OUT / "monthly_revenue.csv")
    monthly["month"] = pd.to_datetime(monthly["month"]).dt.strftime("%Y-%m")
    q1 = results[1].merge(monthly, on="month", suffixes=("_sql", "_pandas"))
    q1_diff = money_diff(q1["revenue_gbp_sql"], q1["revenue_gbp_pandas"]) if len(q1) == len(monthly) else 999.0
    q1_ok = len(q1) == len(monthly) and bool((q1["orders_sql"] == q1["orders_pandas"]).all()) and q1_diff <= TOL
    record("q1_monthly", q1_ok, f"{len(q1)} of {len(monthly)} months match on orders; max revenue diff £{q1_diff:.2f}")

    # Q2 revenue by country vs pandas country table.
    country = pd.read_csv(OUT / "revenue_by_country.csv")
    q2 = results[2].merge(country, on="Country", suffixes=("_sql", "_pandas"))
    q2_diff = money_diff(q2["revenue_gbp_sql"], q2["revenue_gbp_pandas"]) if len(q2) == len(country) else 999.0
    q2_share_diff = money_diff(q2["revenue_share_pct_sql"], q2["revenue_share_pct_pandas"]) if len(q2) == len(country) else 999.0
    q2_ok = len(q2) == len(country) and bool((q2["orders_sql"] == q2["orders_pandas"]).all()) and q2_diff <= TOL and q2_share_diff <= TOL
    record("q2_country", q2_ok, f"{len(q2)} of {len(country)} countries match; max revenue diff £{q2_diff:.2f}, max share diff {q2_share_diff:.2f}pp")

    # Q3 top products vs pandas top-20 table (same order and values).
    products = pd.read_csv(OUT / "top_products.csv")
    q3 = results[3]
    q3_diff = money_diff(q3["revenue_gbp"], products["revenue_gbp"]) if len(q3) == len(products) else 999.0
    q3_ok = (
        len(q3) == len(products)
        and list(q3["StockCode"].astype(str)) == list(products["StockCode"].astype(str))
        and bool((q3["units_sold"] == products["units_sold"]).all())
        and q3_diff <= TOL
    )
    record("q3_top_products", q3_ok, f"top {len(q3)} StockCodes in same order; max revenue diff £{q3_diff:.2f}")

    # Q4 top customers vs pandas top-20 table.
    customers = pd.read_csv(OUT / "top_customers.csv")
    q4 = results[4]
    q4_diff = money_diff(q4["revenue_gbp"], customers["revenue_gbp"]) if len(q4) == len(customers) else 999.0
    q4_ok = (
        len(q4) == len(customers)
        and [float(v) for v in q4["CustomerID"]] == [float(v) for v in customers["CustomerID"]]
        and bool((q4["orders"] == customers["orders"]).all())
        and q4_diff <= TOL
    )
    record("q4_top_customers", q4_ok, f"top {len(q4)} customers in same order; max revenue diff £{q4_diff:.2f}")

    # Q5 repeat rate and Q6 basket size: no pandas CSV exists, so compute
    # the same measures directly from the cleaned frame in pandas.
    per_customer = clean.groupby("CustomerID")["InvoiceNo"].nunique()
    repeat_pandas = int((per_customer > 1).sum())
    repeat_pct_pandas = round(100.0 * repeat_pandas / int(clean["CustomerID"].nunique()), 2)
    q5 = results[5].iloc[0]
    q5_ok = int(q5["repeat_customers"]) == repeat_pandas and abs(float(q5["repeat_customer_pct"]) - repeat_pct_pandas) <= TOL
    record("q5_repeat_rate", q5_ok, f"SQL {int(q5['repeat_customers'])} ({float(q5['repeat_customer_pct']):.2f}%) vs pandas {repeat_pandas} ({repeat_pct_pandas:.2f}%)")

    orders = int(clean["InvoiceNo"].nunique())
    lines_pandas = round(len(clean) / orders, 2)
    units_pandas = round(float(clean["Quantity"].sum()) / orders, 2)
    q6 = results[6].iloc[0]
    q6_ok = abs(float(q6["lines_per_order"]) - lines_pandas) <= TOL and abs(float(q6["units_per_order"]) - units_pandas) <= TOL
    record("q6_basket_size", q6_ok, f"SQL {float(q6['lines_per_order']):.2f} lines / {float(q6['units_per_order']):.2f} units per order vs pandas {lines_pandas:.2f} / {units_pandas:.2f}")

    pd.DataFrame(checks).to_csv(OUT / "sql_vs_pandas_check.csv", index=False)
    for row in checks:
        print(f"{row['status']} {row['check']}: {row['detail']}")
    if any(row["status"] == "FAIL" for row in checks):
        raise SystemExit("SQL vs pandas check failed; see outputs/sql_vs_pandas_check.csv")


if __name__ == "__main__":
    main()
