"""Day 9: cancellations and returns analysis.

Reads the raw UCI workbook and quantifies C-prefixed cancelled invoices, units
and value by month, country, product and top invoices. Outputs are written to
outputs/ so the analysis can be re-run from the repo.

Run from the repo root after installing requirements and placing
`Online Retail.xlsx` in data/raw/:
    python src/cancellations_analysis.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "Online Retail.xlsx"
OUT = ROOT / "outputs"
KPI_PATH = OUT / "kpi_summary.csv"

# Codes that are fee/manual adjustments rather than stock products. They
# remain in the cancellation totals, but are called out in the summary so a
# value cancellation rate is not mistaken for a physical return rate.
ADJUSTMENT_CODES = {"AMAZONFEE", "M"}


def load_raw() -> pd.DataFrame:
    if not RAW.exists():
        raise FileNotFoundError(
            f"Missing {RAW}. Download 'Online Retail.xlsx' from "
            "https://archive.ics.uci.edu/dataset/352/online+retail into data/raw/"
        )

    raw = pd.read_excel(RAW, engine="openpyxl")
    raw["InvoiceNo"] = raw["InvoiceNo"].astype(str).str.strip()
    raw["StockCode"] = raw["StockCode"].astype(str).str.strip()
    raw["InvoiceDate"] = pd.to_datetime(raw["InvoiceDate"], errors="coerce")
    raw["Revenue"] = raw["Quantity"] * raw["UnitPrice"]
    raw["is_cancellation"] = raw["InvoiceNo"].str.startswith("C")
    raw["month"] = raw["InvoiceDate"].dt.to_period("M").dt.to_timestamp()
    return raw


def round_numeric(df: pd.DataFrame) -> pd.DataFrame:
    rounded = df.copy()
    for col in rounded.select_dtypes(include="number").columns:
        if col.endswith("_gbp") or col.endswith("_pct"):
            rounded[col] = rounded[col].round(2)
    return rounded


def summarise_dimension(
    completed: pd.DataFrame, cancelled: pd.DataFrame, dimension: str
) -> pd.DataFrame:
    completed_agg = completed.groupby(dimension).agg(
        completed_invoices=("InvoiceNo", "nunique"),
        completed_units=("Quantity", "sum"),
        completed_revenue_gbp=("Revenue", "sum"),
    )
    cancelled_agg = cancelled.groupby(dimension).agg(
        cancelled_invoices=("InvoiceNo", "nunique"),
        cancelled_units=("CancelledUnits", "sum"),
        cancelled_value_gbp=("CancelledValue", "sum"),
    )
    out = completed_agg.join(cancelled_agg, how="outer").fillna(0).reset_index()
    count_columns = [
        "completed_invoices",
        "completed_units",
        "cancelled_invoices",
        "cancelled_units",
    ]
    out[count_columns] = out[count_columns].astype(int)

    out["total_invoices"] = out["completed_invoices"] + out["cancelled_invoices"]
    out["cancellation_invoice_rate_pct"] = (
        100 * out["cancelled_invoices"] / out["total_invoices"]
    )
    out["total_units"] = out["completed_units"] + out["cancelled_units"]
    out["cancellation_unit_rate_pct"] = (
        100 * out["cancelled_units"] / out["total_units"]
    )
    out["gross_value_before_cancellations_gbp"] = (
        out["completed_revenue_gbp"] + out["cancelled_value_gbp"]
    )
    out["net_revenue_gbp"] = (
        out["completed_revenue_gbp"] - out["cancelled_value_gbp"]
    )
    out["cancellation_value_rate_pct"] = (
        100
        * out["cancelled_value_gbp"]
        / out["gross_value_before_cancellations_gbp"]
    )
    return round_numeric(out)


def mode_description(descriptions: pd.Series) -> str:
    non_null = descriptions.dropna()
    if non_null.empty:
        return ""
    return str(non_null.mode().iloc[0])


def main() -> None:
    OUT.mkdir(exist_ok=True)
    raw = load_raw()

    valid_date = raw["InvoiceDate"].notna()
    completed = raw.loc[
        ~raw["is_cancellation"]
        & valid_date
        & (raw["Quantity"] > 0)
        & (raw["UnitPrice"] > 0)
    ].drop_duplicates()
    cancelled_before_dedupe = raw.loc[
        raw["is_cancellation"]
        & valid_date
        & (raw["Quantity"] < 0)
        & (raw["UnitPrice"] > 0)
    ]
    cancelled = cancelled_before_dedupe.drop_duplicates().copy()
    duplicate_cancel_rows = len(cancelled_before_dedupe) - len(cancelled)
    cancelled["CancelledUnits"] = -cancelled["Quantity"]
    cancelled["CancelledValue"] = -cancelled["Revenue"]

    # Identified-customer subset matching the headline KPI universe.
    completed_id = completed.loc[completed["CustomerID"].notna()]
    cancelled_id = cancelled.loc[cancelled["CustomerID"].notna()]

    # --- Headline totals and reconciliation -------------------------------
    completed_revenue = float(completed["Revenue"].sum())
    cancelled_value = float(cancelled["CancelledValue"].sum())
    gross_value = completed_revenue + cancelled_value
    net_value = completed_revenue - cancelled_value
    completed_units = int(completed["Quantity"].sum())
    cancelled_units = int(cancelled["CancelledUnits"].sum())
    completed_invoices = int(completed["InvoiceNo"].nunique())
    cancelled_invoices = int(cancelled["InvoiceNo"].nunique())

    completed_id_revenue = float(completed_id["Revenue"].sum())
    cancelled_id_value = float(cancelled_id["CancelledValue"].sum())
    gross_id_value = completed_id_revenue + cancelled_id_value
    net_id_value = completed_id_revenue - cancelled_id_value
    completed_id_invoices = int(completed_id["InvoiceNo"].nunique())
    cancelled_id_invoices = int(cancelled_id["InvoiceNo"].nunique())

    missing_id = cancelled.loc[cancelled["CustomerID"].isna()]
    invoice_values = cancelled.groupby("InvoiceNo")["CancelledValue"].sum()
    top10_invoice_share = (
        100 * float(invoice_values.nlargest(10).sum()) / cancelled_value
    )
    adjustment_value = float(
        cancelled.loc[cancelled["StockCode"].isin(ADJUSTMENT_CODES), "CancelledValue"].sum()
    )

    # Guard against drifting from the cleaned KPI produced by clean_and_analyse.py.
    if KPI_PATH.exists():
        kpi = pd.read_csv(KPI_PATH).set_index("metric")["value"]
        kpi_revenue = float(kpi["total_revenue_gbp"])
        if abs(completed_id_revenue - kpi_revenue) > 0.01:
            raise AssertionError(
                "Identified-customer completed sales do not match "
                f"outputs/kpi_summary.csv ({completed_id_revenue:.2f} vs {kpi_revenue:.2f})"
            )

    summary_rows = [
        ("completed_rows_all", len(completed)),
        ("completed_invoices_all", completed_invoices),
        ("completed_units_all", completed_units),
        ("completed_revenue_all_gbp", round(completed_revenue, 2)),
        ("cancelled_rows", len(cancelled)),
        ("duplicate_cancel_rows_removed", int(duplicate_cancel_rows)),
        ("cancelled_invoices", cancelled_invoices),
        ("cancelled_units", cancelled_units),
        ("cancelled_value_gbp", round(cancelled_value, 2)),
        ("gross_value_before_cancellations_gbp", round(gross_value, 2)),
        ("net_revenue_after_cancellations_gbp", round(net_value, 2)),
        ("cancellation_invoice_rate_pct", round(100 * cancelled_invoices / (completed_invoices + cancelled_invoices), 2)),
        ("cancellation_unit_rate_pct", round(100 * cancelled_units / (completed_units + cancelled_units), 2)),
        ("cancellation_value_rate_pct", round(100 * cancelled_value / gross_value, 2)),
        ("mean_cancelled_invoice_gbp", round(float(invoice_values.mean()), 2)),
        ("median_cancelled_invoice_gbp", round(float(invoice_values.median()), 2)),
        ("top10_cancelled_invoices_value_share_pct", round(top10_invoice_share, 2)),
        ("identified_completed_revenue_gbp", round(completed_id_revenue, 2)),
        ("identified_cancelled_invoices", cancelled_id_invoices),
        ("identified_cancelled_value_gbp", round(cancelled_id_value, 2)),
        ("identified_gross_value_before_cancellations_gbp", round(gross_id_value, 2)),
        ("identified_net_revenue_after_cancellations_gbp", round(net_id_value, 2)),
        ("identified_cancellation_value_rate_pct", round(100 * cancelled_id_value / gross_id_value, 2)),
        ("identified_cancellation_invoice_rate_pct", round(100 * cancelled_id_invoices / (completed_id_invoices + cancelled_id_invoices), 2)),
        ("cancelled_invoices_missing_customer_id", int(missing_id["InvoiceNo"].nunique())),
        ("cancelled_rows_missing_customer_id", len(missing_id)),
        ("cancelled_units_missing_customer_id", int(missing_id["CancelledUnits"].sum())),
        ("cancelled_value_missing_customer_id_gbp", round(float(missing_id["CancelledValue"].sum()), 2)),
        ("fee_manual_adjustment_codes", ", ".join(sorted(ADJUSTMENT_CODES))),
        ("fee_manual_adjustment_value_gbp", round(adjustment_value, 2)),
        ("fee_manual_adjustment_value_share_pct", round(100 * adjustment_value / cancelled_value, 2)),
    ]
    pd.DataFrame(summary_rows, columns=["metric", "value"]).to_csv(
        OUT / "cancellations_summary.csv", index=False
    )

    # --- By month ----------------------------------------------------------
    monthly = summarise_dimension(completed, cancelled, "month").sort_values("month")
    monthly.to_csv(
        OUT / "cancellations_by_month.csv",
        index=False,
        date_format="%Y-%m-%d",
    )

    fig, ax = plt.subplots(figsize=(11, 5))
    x = range(len(monthly))
    labels = monthly["month"].dt.strftime("%b %Y")
    bars = ax.bar(
        x,
        monthly["cancellation_value_rate_pct"],
        color="#c44e52",
        alpha=0.85,
        label="Cancelled value % of gross value",
    )
    ax.plot(
        x,
        monthly["cancellation_invoice_rate_pct"],
        color="#4c72b0",
        marker="o",
        linewidth=2,
        label="Cancelled invoices % of all invoices",
    )
    ax.bar_label(bars, fmt="%.1f", padding=2, fontsize=8)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, rotation=45, ha="right")
    ax.set_ylabel("Cancellation rate (%)")
    ax.set_title("Monthly cancellation rate: value vs invoices (C-prefixed)")
    ax.set_ylim(0, max(monthly["cancellation_invoice_rate_pct"].max(), monthly["cancellation_value_rate_pct"].max()) * 1.18)
    ax.legend(loc="upper left")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(OUT / "monthly_cancellation_rate.png", dpi=150)
    plt.close(fig)

    # --- By country --------------------------------------------------------
    country = summarise_dimension(completed, cancelled, "Country")
    country["share_of_cancelled_value_pct"] = round(
        100 * country["cancelled_value_gbp"] / cancelled_value, 2
    )
    country = country.sort_values("cancelled_value_gbp", ascending=False).reset_index(
        drop=True
    )
    country.to_csv(OUT / "cancellations_by_country.csv", index=False)

    # --- By product (stock code; modal description shown) ------------------
    product = summarise_dimension(completed, cancelled, "StockCode")
    descriptions = (
        pd.concat(
            [
                completed[["StockCode", "Description"]],
                cancelled[["StockCode", "Description"]],
            ]
        )
        .groupby("StockCode")["Description"]
        .agg(mode_description)
    )
    product["Description"] = product["StockCode"].map(descriptions).fillna("")
    product["share_of_cancelled_value_pct"] = round(
        100 * product["cancelled_value_gbp"] / cancelled_value, 2
    )
    product = product.sort_values("cancelled_value_gbp", ascending=False).reset_index(
        drop=True
    )
    product_cols = [
        "StockCode",
        "Description",
        "completed_invoices",
        "cancelled_invoices",
        "completed_units",
        "cancelled_units",
        "completed_revenue_gbp",
        "cancelled_value_gbp",
        "gross_value_before_cancellations_gbp",
        "net_revenue_gbp",
        "cancellation_value_rate_pct",
        "share_of_cancelled_value_pct",
    ]
    product[product_cols].to_csv(OUT / "cancellations_by_product.csv", index=False)
    product[product_cols].head(20).to_csv(
        OUT / "top_cancelled_products.csv", index=False
    )

    # --- Largest cancelled invoices ---------------------------------------
    invoice_desc = (
        cancelled.groupby("InvoiceNo")
        .agg(
            invoice_date=("InvoiceDate", "min"),
            country=("Country", "first"),
            customer_id=("CustomerID", "first"),
            line_count=("StockCode", "size"),
            cancelled_units=("CancelledUnits", "sum"),
            cancelled_value_gbp=("CancelledValue", "sum"),
            main_stock_code=("StockCode", lambda s: s.mode().iloc[0]),
            main_description=("Description", lambda s: mode_description(s)),
        )
        .reset_index()
    )
    invoice_desc["invoice_date"] = invoice_desc["invoice_date"].dt.strftime(
        "%Y-%m-%d %H:%M"
    )
    invoice_desc = invoice_desc.sort_values(
        "cancelled_value_gbp", ascending=False
    ).reset_index(drop=True)
    invoice_desc["share_of_cancelled_value_pct"] = (
        100 * invoice_desc["cancelled_value_gbp"] / cancelled_value
    ).round(2)
    invoice_desc["cancelled_value_gbp"] = invoice_desc["cancelled_value_gbp"].round(2)
    invoice_desc.head(20).to_csv(
        OUT / "top_cancelled_invoices.csv", index=False
    )

    print(f"completed sales (all valid lines): GBP {completed_revenue:,.2f}")
    print(f"cancelled value (C invoices): GBP {cancelled_value:,.2f}")
    print(f"cancellation value rate: {100 * cancelled_value / gross_value:.2f}%")
    print(
        "identified-customer reconciliation: "
        f"GBP {completed_id_revenue:,.2f} completed; "
        f"GBP {cancelled_id_value:,.2f} cancelled "
        f"({100 * cancelled_id_value / gross_id_value:.2f}%)"
    )
    print(f"\noutputs written to {OUT}")


if __name__ == "__main__":
    main()
