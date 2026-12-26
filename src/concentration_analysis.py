"""Day 11: customer revenue concentration (Pareto view).

Ranks identified customers by total net revenue (same cleaning rules as the
KPI pipeline in clean_and_analyse.py, cancellations excluded) and reports what
share of revenue the top X% of customers generate.

Outputs (written to outputs/):
    customer_concentration_summary.csv  revenue share of the top X% of customers

Run from the repo root after installing requirements and placing
`Online Retail.xlsx` in data/raw/:
    python src/concentration_analysis.py
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_and_analyse import load_clean  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
SUMMARY_PATH = OUT / "customer_concentration_summary.csv"
TOP_SHARES = (1, 5, 10, 20, 50)


def customer_revenue(clean: pd.DataFrame) -> pd.Series:
    """Net revenue per identified customer, sorted from largest to smallest."""
    return clean.groupby("CustomerID")["Revenue"].sum().sort_values(ascending=False)


def top_share_table(revenue: pd.Series, top_shares: tuple[int, ...] = TOP_SHARES) -> pd.DataFrame:
    """For each top X% of customers: how many customers, and their share of revenue."""
    total = float(revenue.sum())
    n = len(revenue)
    rows = []
    for pct in top_shares:
        k = max(1, int(np.ceil(n * pct / 100)))
        top_revenue = float(revenue.iloc[:k].sum())
        rows.append(
            {
                "top_pct_customers": pct,
                "customers": k,
                "revenue_gbp": round(top_revenue, 2),
                "revenue_share_pct": round(100 * top_revenue / total, 2),
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    clean, _ = load_clean()
    revenue = customer_revenue(clean)
    summary = top_share_table(revenue)

    OUT.mkdir(exist_ok=True)
    summary.to_csv(SUMMARY_PATH, index=False)

    print(f"Customers with net revenue: {len(revenue)}")
    print(f"Total net revenue (GBP): {revenue.sum():,.2f}")
    for _, row in summary.iterrows():
        print(
            f"Top {int(row['top_pct_customers']):>2}% ({int(row['customers'])} customers): "
            f"{row['revenue_share_pct']:.2f}% of revenue"
        )
    print(f"Wrote {SUMMARY_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
