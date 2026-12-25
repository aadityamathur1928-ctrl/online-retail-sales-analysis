"""Day 10: monthly cohort retention matrix.

A customer's cohort is the calendar month of their first valid completed
purchase (same cleaning rules as the KPI pipeline in clean_and_analyse.py).
For each cohort, the script counts how many of its customers placed at least
one order `k` months later (month 0 = the cohort month, so it equals the
cohort size).

The dataset ends on 9 Dec 2011, so December 2011 is a partial month. It is
excluded from retention: a customer only counts as active in a month that is
fully observed, and cells that would need partial months are left blank.

Outputs (written to outputs/):
    cohort_retention_counts.csv  active customers per cohort and month offset
    cohort_retention_pct.csv     the same as % of cohort size

Run from the repo root after installing requirements and placing
`Online Retail.xlsx` in data/raw/:
    python src/cohort_analysis.py
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_and_analyse import load_clean  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
COUNTS_PATH = OUT / "cohort_retention_counts.csv"
PCT_PATH = OUT / "cohort_retention_pct.csv"


def month_index(dates: pd.Series) -> pd.Series:
    """Months as one integer (year * 12 + month) so offsets are simple subtraction."""
    return dates.dt.year * 12 + dates.dt.month


def index_to_label(idx: int) -> str:
    """Inverse of month_index: 2010 * 12 + 12 -> '2010-12'."""
    return f"{(idx - 1) // 12}-{(idx - 1) % 12 + 1:02d}"


def build_retention(clean: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, int]:
    clean = clean.assign(order_idx=month_index(clean["InvoiceDate"]))

    last_date = clean["InvoiceDate"].max()
    last_idx = int(month_index(pd.Series([last_date])).iloc[0])
    last_month_end = last_date.to_period("M").end_time.normalize()
    last_full_idx = last_idx if last_date.normalize() >= last_month_end else last_idx - 1

    # Cohort = first month with a valid purchase, using all history.
    first = clean.groupby("CustomerID")["order_idx"].min().rename("cohort_idx")

    orders = clean.loc[clean["order_idx"] <= last_full_idx, ["CustomerID", "order_idx"]]
    orders = orders.drop_duplicates().join(first, on="CustomerID")
    orders = orders[orders["cohort_idx"] <= last_full_idx].copy()
    orders["offset"] = orders["order_idx"] - orders["cohort_idx"]

    counts = (
        orders.groupby(["cohort_idx", "offset"])["CustomerID"]
        .nunique()
        .unstack("offset")
        .fillna(0)
    )
    counts = counts.reindex(columns=range(int(counts.columns.max()) + 1), fill_value=0)
    counts = counts.astype(float)

    # Blank out months that are not fully observed yet for each cohort.
    for cohort in counts.index:
        months_observable = last_full_idx - cohort
        counts.loc[cohort, counts.columns > months_observable] = np.nan

    cohort_size = counts[0].copy()
    counts.index = [index_to_label(i) for i in counts.index]
    cohort_size.index = counts.index
    counts.columns = [f"month_{k}" for k in counts.columns]
    return counts, cohort_size, last_full_idx


def weighted_retention(counts: pd.DataFrame, cohort_size: pd.Series, k: int) -> tuple[float, int]:
    """Share of customers active k months after their cohort month, over cohorts observable at k."""
    col = f"month_{k}"
    observable = counts[col].notna()
    rate = 100 * counts.loc[observable, col].sum() / cohort_size[observable].sum()
    return rate, int(observable.sum())


def main() -> None:
    clean, _ = load_clean()
    counts, cohort_size, last_full_idx = build_retention(clean)

    OUT.mkdir(exist_ok=True)
    counts_out = counts.copy()
    counts_out.insert(0, "cohort_size", cohort_size.astype("Int64"))
    counts_out = counts_out.astype("Int64")
    counts_out.index.name = "cohort_month"
    counts_out.to_csv(COUNTS_PATH, na_rep="")

    pct = counts.div(cohort_size, axis=0).mul(100).round(2)
    pct.insert(0, "cohort_size", cohort_size.astype(int))
    pct.index.name = "cohort_month"
    pct.to_csv(PCT_PATH, na_rep="")

    print(f"Last fully observed month: {index_to_label(last_full_idx)}")
    print(f"Cohorts: {len(counts)}  (first {counts.index[0]}, last {counts.index[-1]})")
    print(f"Cohort size range: {int(cohort_size.min())} to {int(cohort_size.max())} customers")
    for k in (1, 3, 6, 12):
        if f"month_{k}" in counts.columns:
            rate, n = weighted_retention(counts, cohort_size, k)
            print(f"Month {k:>2} retention (weighted, {n} cohorts): {rate:.2f}%")
    print(f"Wrote {COUNTS_PATH.relative_to(ROOT)} and {PCT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
