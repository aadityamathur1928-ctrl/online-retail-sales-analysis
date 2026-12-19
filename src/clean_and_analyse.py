"""Clean the UCI Online Retail data, produce KPI outputs and a SQLite DB.

Run from the repo root after installing requirements and placing
`Online Retail.xlsx` in data/raw/:
    python src/clean_and_analyse.py
Outputs (CSV + PNG) are written to outputs/. The cleaned `sales` table is
also written to data/processed/online_retail.db (gitignored, local only)
so sql/queries.sql and src/run_sql_queries.py can run against it.
"""
import sqlite3
from collections import Counter
from itertools import combinations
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

    # --- RFM segmentation (Day 4) ------------------------------------------
    # Snapshot is the day after the last cleaned invoice, so recency is
    # measured as at the end of the data, not the start of the next day's run.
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

    # Scores run 1 (weakest) to 5 (strongest). Recency and monetary are
    # quintiles (fifths) of customers; recency is inverted so the most
    # recent buyers score 5. Frequency uses order-count bands instead of
    # quintiles because many customers share the same small order counts
    # (e.g. 1,493 customers ordered once), which would blur the bands.
    rfm["r_score"] = 5 - pd.qcut(
        rfm["recency_days"], 5, labels=False, duplicates="drop"
    )
    rfm["m_score"] = (
        pd.qcut(rfm["monetary_gbp"], 5, labels=False, duplicates="drop") + 1
    )
    rfm["f_score"] = pd.cut(
        rfm["frequency"], bins=[0, 1, 2, 4, 9, float("inf")], labels=[1, 2, 3, 4, 5]
    ).astype(int)
    rfm["rfm_score"] = (
        rfm["r_score"].astype(str)
        + "-"
        + rfm["f_score"].astype(str)
        + "-"
        + rfm["m_score"].astype(str)
    )

    # Segments are assigned in this priority order (first match wins), so
    # every customer lands in exactly one segment. Rules use the scores
    # above: R/F/M 4-5 = recent / frequent / high-spending.
    segment_conditions = [
        (rfm["r_score"] >= 4) & (rfm["f_score"] >= 4) & (rfm["m_score"] >= 4),
        (rfm["r_score"] <= 2) & (rfm["f_score"] >= 4) & (rfm["m_score"] >= 4),
        (rfm["f_score"] >= 4) & (rfm["r_score"] >= 3),
        (rfm["r_score"] >= 4) & (rfm["f_score"] <= 2),
        (rfm["r_score"] <= 2) & (rfm["f_score"] >= 3),
        (rfm["r_score"] <= 2) & (rfm["f_score"] <= 2),
    ]
    segment_labels = [
        "Champions",
        "Can't lose them",
        "Loyal",
        "Promising",
        "At-risk",
        "Hibernating",
    ]
    rfm["segment"] = pd.Series("Occasional repeat buyers", index=rfm.index)
    for condition, label in reversed(list(zip(segment_conditions, segment_labels))):
        rfm.loc[condition, "segment"] = label

    rfm = rfm[
        [
            "CustomerID",
            "last_purchase",
            "recency_days",
            "frequency",
            "monetary_gbp",
            "r_score",
            "f_score",
            "m_score",
            "rfm_score",
            "segment",
        ]
    ]
    rfm = rfm.sort_values("monetary_gbp", ascending=False).reset_index(drop=True)
    rfm.to_csv(OUT / "rfm_customers.csv", index=False)
    rfm.head(20).to_csv(OUT / "rfm_top20_by_monetary.csv", index=False)

    segment_summary = (
        rfm.groupby("segment")
        .agg(
            customers=("CustomerID", "count"),
            revenue_gbp=("monetary_gbp", "sum"),
            avg_recency_days=("recency_days", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary_gbp=("monetary_gbp", "mean"),
        )
        .reset_index()
    )
    segment_summary["customer_share_pct"] = (
        100 * segment_summary["customers"] / len(rfm)
    ).round(2)
    segment_summary["revenue_share_pct"] = (
        100 * segment_summary["revenue_gbp"] / total_revenue
    ).round(2)
    segment_summary["revenue_gbp"] = segment_summary["revenue_gbp"].round(2)
    segment_summary["avg_recency_days"] = segment_summary["avg_recency_days"].round(1)
    segment_summary["avg_frequency"] = segment_summary["avg_frequency"].round(2)
    segment_summary["avg_monetary_gbp"] = segment_summary[
        "avg_monetary_gbp"
    ].round(2)
    segment_summary = segment_summary.sort_values(
        "revenue_gbp", ascending=False
    ).reset_index(drop=True)
    segment_summary.to_csv(OUT / "rfm_segment_summary.csv", index=False)

    chart_data = segment_summary.sort_values("customers")
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(chart_data["segment"], chart_data["customers"])
    ax.set_title("Customers per RFM segment")
    ax.set_xlabel("Customers")
    fig.tight_layout()
    fig.savefig(OUT / "rfm_segment_customers.png", dpi=150)
    plt.close(fig)

    # --- Top products (real products) and baskets (Day 5) ------------------
    # Day 1's top-products table still contains postage/manual lines, so
    # Day 5 re-ranks real products only. These codes are charges/carriage,
    # not stock: POST/DOT postage, C2 carriage, M manual adjustment,
    # BANK CHARGES, and PADS (padding on cushions, £0.00 after rounding).
    non_product_codes = {"POST", "M", "DOT", "C2", "BANK CHARGES", "PADS"}
    # StockCode mixes ints and text in the spreadsheet; normalise to text
    # here only, so the Day 1-4 outputs above stay exactly as before.
    products = clean.assign(
        StockCode=clean["StockCode"].astype(str).str.strip()
    )
    products = products[~products["StockCode"].isin(non_product_codes)]
    product_revenue = float(products["Revenue"].sum())
    non_product_revenue = total_revenue - product_revenue

    product_ranking = (
        products.groupby(["StockCode", "Description"])
        .agg(
            units_sold=("Quantity", "sum"),
            revenue_gbp=("Revenue", "sum"),
            orders=("InvoiceNo", "nunique"),
            customers=("CustomerID", "nunique"),
        )
        .reset_index()
        .sort_values("revenue_gbp", ascending=False)
        .reset_index(drop=True)
    )
    product_ranking["revenue_share_pct"] = (
        100 * product_ranking["revenue_gbp"] / product_revenue
    ).round(2)
    product_ranking["avg_unit_price_gbp"] = (
        product_ranking["revenue_gbp"] / product_ranking["units_sold"]
    ).round(2)
    product_ranking["revenue_gbp"] = product_ranking["revenue_gbp"].round(2)
    product_ranking.to_csv(OUT / "product_ranking.csv", index=False)
    product_ranking.head(20).to_csv(OUT / "top_products_real.csv", index=False)

    top10_products = product_ranking.head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(top10_products["Description"], top10_products["revenue_gbp"])
    ax.set_title("Top 10 products by revenue (real products only, GBP)")
    ax.set_xlabel("Revenue (GBP)")
    fig.tight_layout()
    fig.savefig(OUT / "top_products_real.png", dpi=150)
    plt.close(fig)

    # Basket shape: distinct real products per invoice.
    distinct_per_invoice = products.groupby("InvoiceNo")["StockCode"].nunique()
    basket_summary = {
        "product_revenue_gbp": round(product_revenue, 2),
        "non_product_revenue_gbp": round(non_product_revenue, 2),
        "product_invoices": int(products["InvoiceNo"].nunique()),
        "distinct_products_per_invoice_mean": round(
            float(distinct_per_invoice.mean()), 2
        ),
        "distinct_products_per_invoice_median": round(
            float(distinct_per_invoice.median()), 2
        ),
        "pct_invoices_10plus_distinct_products": round(
            100 * float((distinct_per_invoice >= 10).mean()), 2
        ),
        "pct_invoices_20plus_distinct_products": round(
            100 * float((distinct_per_invoice >= 20).mean()), 2
        ),
    }
    pd.DataFrame(
        basket_summary.items(), columns=["metric", "value"], dtype=object
    ).to_csv(OUT / "basket_summary.csv", index=False)

    # Frequently bought together: pairs among the 50 highest-revenue codes
    # that share an invoice. Restricting to the top 50 keeps the list to
    # commercially relevant pairs instead of every long-tail combination.
    # With baskets this large, a pair means "often stocked together by the
    # same buyer", not proof that one product causes the other to sell.
    top50_codes = set(
        products.groupby("StockCode")["Revenue"].sum().nlargest(50).index
    )
    description_by_code = (
        products.groupby("StockCode")["Description"]
        .agg(lambda descriptions: descriptions.mode().iloc[0])
        .to_dict()
    )
    invoice_counts_by_code = products.groupby("StockCode")["InvoiceNo"].nunique()
    pair_counts: Counter[tuple[str, str]] = Counter()
    for codes in products.groupby("InvoiceNo")["StockCode"].unique():
        top_codes = sorted(set(codes) & top50_codes)
        pair_counts.update(combinations(top_codes, 2))

    n_product_invoices = basket_summary["product_invoices"]
    pair_rows = []
    for (code_a, code_b), together in pair_counts.most_common(20):
        orders_a = int(invoice_counts_by_code[code_a])
        orders_b = int(invoice_counts_by_code[code_b])
        lift = (together / n_product_invoices) / (
            (orders_a / n_product_invoices) * (orders_b / n_product_invoices)
        )
        pair_rows.append(
            {
                "stock_code_a": code_a,
                "description_a": description_by_code[code_a],
                "stock_code_b": code_b,
                "description_b": description_by_code[code_b],
                "orders_together": together,
                "orders_a": orders_a,
                "orders_b": orders_b,
                "pct_a_also_b": round(100 * together / orders_a, 2),
                "pct_b_also_a": round(100 * together / orders_b, 2),
                "lift": round(lift, 2),
            }
        )
    pd.DataFrame(pair_rows).to_csv(
        OUT / "frequently_bought_together.csv", index=False
    )

    repeat_customers = int((rfm["frequency"] > 1).sum())
    print(f"repeat customers: {repeat_customers} of {customers}")
    print(f"outputs written to {OUT}")


if __name__ == "__main__":
    main()
