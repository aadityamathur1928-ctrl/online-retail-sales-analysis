"""Day 12: price bands and order sizes.

Two views of the same cleaned sales (cancellations excluded, same rules as the
KPI pipeline in clean_and_analyse.py):

1. Revenue by unit-price band: how much of net revenue comes from cheap,
   mid-priced and premium product lines.
2. Revenue by order (invoice) value band: how many orders and how much revenue
   come from small baskets versus wholesale-scale orders.

Outputs (written to outputs/):
    price_band_summary.csv        revenue and line count per unit-price band
    order_value_band_summary.csv  orders and revenue per invoice value band

Run from the repo root after installing requirements and placing
`Online Retail.xlsx` in data/raw/:
    python src/price_band_analysis.py
"""
from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_and_analyse import load_clean  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
PRICE_PATH = OUT / "price_band_summary.csv"
ORDER_PATH = OUT / "order_value_band_summary.csv"

PRICE_EDGES = [0, 1, 2.5, 5, 10, float("inf")]
PRICE_LABELS = ["<£1", "£1–2.50", "£2.50–5", "£5–10", "£10+"]

ORDER_EDGES = [0, 100, 500, 1000, float("inf")]
ORDER_LABELS = ["<£100", "£100–500", "£500–1,000", "£1,000+"]
WHOLESALE_MIN = 500  # invoices at or above this value are treated as wholesale-scale


def price_band_table(clean: pd.DataFrame) -> pd.DataFrame:
    """Net revenue and line count by unit-price band."""
    df = clean.copy()
    df["price_band"] = pd.cut(
        df["UnitPrice"], bins=PRICE_EDGES, labels=PRICE_LABELS, right=False
    )
    grouped = df.groupby("price_band", observed=False).agg(
        lines=("Revenue", "size"),
        units_sold=("Quantity", "sum"),
        revenue_gbp=("Revenue", "sum"),
    )
    total = float(df["Revenue"].sum())
    grouped["revenue_share_pct"] = 100 * grouped["revenue_gbp"] / total
    grouped["revenue_gbp"] = grouped["revenue_gbp"].round(2)
    grouped["revenue_share_pct"] = grouped["revenue_share_pct"].round(2)
    return grouped.reset_index()


def order_value_table(clean: pd.DataFrame) -> pd.DataFrame:
    """Orders and revenue by invoice value band, with a wholesale-scale flag."""
    orders = clean.groupby("InvoiceNo").agg(
        order_value_gbp=("Revenue", "sum"),
        units=("Quantity", "sum"),
    )
    orders["order_band"] = pd.cut(
        orders["order_value_gbp"], bins=ORDER_EDGES, labels=ORDER_LABELS, right=False
    )
    total_orders = len(orders)
    total_revenue = float(orders["order_value_gbp"].sum())
    grouped = orders.groupby("order_band", observed=False).agg(
        orders=("order_value_gbp", "size"),
        units=("units", "sum"),
        revenue_gbp=("order_value_gbp", "sum"),
    )
    grouped["order_share_pct"] = round(100 * grouped["orders"] / total_orders, 2)
    grouped["revenue_share_pct"] = round(100 * grouped["revenue_gbp"] / total_revenue, 2)
    grouped["revenue_gbp"] = grouped["revenue_gbp"].round(2)
    grouped["wholesale_scale"] = [lo >= WHOLESALE_MIN for lo in ORDER_EDGES[:-1]]
    return grouped.reset_index()


def main() -> None:
    clean, _ = load_clean()
    OUT.mkdir(exist_ok=True)

    prices = price_band_table(clean)
    prices.to_csv(PRICE_PATH, index=False)

    orders = order_value_table(clean)
    orders.to_csv(ORDER_PATH, index=False)

    print("Unit-price bands:")
    for _, row in prices.iterrows():
        print(
            f"  {row['price_band']:>9}: {int(row['lines']):>7} lines, "
            f"{row['revenue_share_pct']:6.2f}% of revenue"
        )
    print("Invoice value bands:")
    for _, row in orders.iterrows():
        print(
            f"  {row['order_band']:>11}: {int(row['orders']):>6} orders "
            f"({row['order_share_pct']:6.2f}%), {row['revenue_share_pct']:6.2f}% of revenue"
        )
    print(f"Wrote {PRICE_PATH.relative_to(ROOT)}")
    print(f"Wrote {ORDER_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
