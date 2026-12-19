"""Clean the UCI Online Retail data, produce KPI outputs and a SQLite DB.

Run from the repo root after installing requirements and placing
`Online Retail.xlsx` in data/raw/:
    python src/clean_and_analyse.py
Outputs (CSV + PNG) are written to outputs/. The cleaned `sales` table is
also written to data/processed/online_retail.db (gitignored, local only)
so sql/queries.sql and src/run_sql_queries.py can run against it.
"""
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "Online Retail.xlsx"
OUT = ROOT / "outputs"
DB_PATH = ROOT / "data" / "processed" / "online_retail.db"
SALES_COLUMNS = [
    "InvoiceNo",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "UnitPrice",
    "CustomerID",
    "Country",
    "Revenue",
]


def load_clean() -> tuple[pd.DataFrame, dict[str, int]]:
    """Load the raw file and apply the cleaning rules used for every KPI."""
    if not RAW.exists():
        raise FileNotFoundError(
            f"Missing {RAW}. Download 'Online Retail.xlsx' from "
            "https://archive.ics.uci.edu/dataset/352/online+retail into data/raw/"
        )

    df = pd.read_excel(RAW, engine="openpyxl")
    quality: dict[str, int] = {"rows_loaded": len(df)}

    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    df["Revenue"] = df["Quantity"] * df["UnitPrice"]

    clean = df.dropna(subset=["CustomerID", "InvoiceDate"]).copy()
    quality["after_drop_missing_customer_or_date"] = len(clean)

    clean = clean[~clean["InvoiceNo"].astype(str).str.startswith("C")]
    quality["after_remove_cancellations"] = len(clean)

    clean = clean[(clean["Quantity"] > 0) & (clean["UnitPrice"] > 0)]
    quality["after_positive_quantity_and_price"] = len(clean)

    clean = clean.drop_duplicates()
    quality["after_deduplicate"] = len(clean)
    return clean, quality


def write_sales_db(clean: pd.DataFrame, db_path: Path = DB_PATH) -> Path:
    """Write the cleaned rows as a `sales` table in a local SQLite file."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    sales = clean[SALES_COLUMNS].copy()
    sales["InvoiceDate"] = sales["InvoiceDate"].dt.strftime("%Y-%m-%d %H:%M:%S")
    with sqlite3.connect(db_path) as con:
        sales.to_sql("sales", con, if_exists="replace", index=False)
    return db_path


def main() -> None:
    OUT.mkdir(exist_ok=True)

    clean, quality = load_clean()
    write_sales_db(clean)
    pd.DataFrame(quality.items(), columns=["step", "rows"]).to_csv(
        OUT / "data_quality.csv", index=False
    )

    # --- KPIs -------------------------------------------------------------
    total_revenue = float(clean["Revenue"].sum())
    orders = int(clean["InvoiceNo"].nunique())
    customers = int(clean["CustomerID"].nunique())
    kpis = {
        "total_revenue_gbp": round(total_revenue, 2),
        "orders": orders,
        "customers": customers,
        "products": int(clean["StockCode"].nunique()),
        "avg_order_value_gbp": round(total_revenue / orders, 2),
        "avg_revenue_per_customer_gbp": round(total_revenue / customers, 2),
        "first_invoice_date": str(clean["InvoiceDate"].min().date()),
        "last_invoice_date": str(clean["InvoiceDate"].max().date()),
        "clean_rows": len(clean),
    }
    pd.DataFrame(kpis.items(), columns=["metric", "value"]).to_csv(
        OUT / "kpi_summary.csv", index=False
    )
    print(kpis)

    # --- Monthly trend ------------------------------------------------------
    monthly = (
        clean.assign(month=clean["InvoiceDate"].dt.to_period("M").dt.to_timestamp())
        .groupby("month")
        .agg(
            orders=("InvoiceNo", "nunique"),
            customers=("CustomerID", "nunique"),
            revenue_gbp=("Revenue", "sum"),
        )
        .reset_index()
    )
    monthly["revenue_gbp"] = monthly["revenue_gbp"].round(2)
    monthly["avg_order_value_gbp"] = (
        monthly["revenue_gbp"] / monthly["orders"]
    ).round(2)
    monthly["revenue_mom_pct"] = monthly["revenue_gbp"].pct_change().mul(100).round(2)
    monthly.to_csv(OUT / "monthly_revenue.csv", index=False)

    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(monthly["month"], monthly["revenue_gbp"], marker="o")
    ax.set_title("Monthly revenue (GBP, cleaned orders)")
    ax.set_xlabel("Month")
    ax.set_ylabel("Revenue (GBP)")
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(OUT / "monthly_revenue.png", dpi=150)
    plt.close(fig)

    # --- Country and product rankings ---------------------------------------
    by_country = (
        clean.groupby("Country")
        .agg(orders=("InvoiceNo", "nunique"), revenue_gbp=("Revenue", "sum"))
        .reset_index()
        .sort_values("revenue_gbp", ascending=False)
    )
    by_country["revenue_gbp"] = by_country["revenue_gbp"].round(2)
    by_country["revenue_share_pct"] = (
        100 * by_country["revenue_gbp"] / total_revenue
    ).round(2)
    by_country.to_csv(OUT / "revenue_by_country.csv", index=False)

    top_countries = by_country.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(top_countries["Country"], top_countries["revenue_gbp"])
    ax.set_title("Top 10 countries by revenue (GBP)")
    ax.set_xlabel("Revenue (GBP)")
    fig.tight_layout()
    fig.savefig(OUT / "revenue_by_country_top10.png", dpi=150)
    plt.close(fig)

    top_products = (
        clean.groupby(["StockCode", "Description"])
        .agg(units_sold=("Quantity", "sum"), revenue_gbp=("Revenue", "sum"))
        .reset_index()
        .sort_values("revenue_gbp", ascending=False)
        .head(20)
    )
    top_products["revenue_gbp"] = top_products["revenue_gbp"].round(2)
    top_products.to_csv(OUT / "top_products.csv", index=False)

    top_customers = (
        clean.groupby("CustomerID")
        .agg(orders=("InvoiceNo", "nunique"), revenue_gbp=("Revenue", "sum"))
        .reset_index()
        .sort_values("revenue_gbp", ascending=False)
        .head(20)
    )
    top_customers["revenue_gbp"] = top_customers["revenue_gbp"].round(2)
    top_customers.to_csv(OUT / "top_customers.csv", index=False)

    # --- RFM snapshot (full segmentation is Day 4) ---------------------------
    snapshot = clean["InvoiceDate"].max() + pd.Timedelta(days=1)
    rfm = (
        clean.groupby("CustomerID")
        .agg(
            last_purchase=("InvoiceDate", "max"),
            frequency=("InvoiceNo", "nunique"),
            monetary_gbp=("Revenue", "sum"),
        )
        .reset_index()
    )
    rfm["recency_days"] = (snapshot - rfm["last_purchase"]).dt.days
    rfm["monetary_gbp"] = rfm["monetary_gbp"].round(2)
    rfm = rfm.sort_values("monetary_gbp", ascending=False)
    rfm.head(20).to_csv(OUT / "rfm_top20_by_monetary.csv", index=False)

    repeat_customers = int((rfm["frequency"] > 1).sum())
    print(f"repeat customers: {repeat_customers} of {customers}")
    print(f"outputs written to {OUT}")


if __name__ == "__main__":
    main()
