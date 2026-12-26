"""Day 13: simple monthly revenue forecast baselines with a walk-forward backtest.

Builds the monthly net revenue series from the cleaned orders (same rules as
clean_and_analyse.py) and keeps only complete months. The data ends on
9 Dec 2011, so Dec 2011 is excluded: it is a partial month, not a real drop.

Two transparent baselines are compared, each forecasting one month ahead using
only months that came before it:
    naive      next month = last complete month's revenue
    moving_avg next month = average of the last 3 complete months

Outputs (written to outputs/):
    forecast_backtest.csv  month-by-month actual vs forecast, with absolute errors

Run from the repo root after installing requirements and placing
`Online Retail.xlsx` in data/raw/:
    python src/forecast_baseline.py
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_and_analyse import load_clean  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
BACKTEST_PATH = OUT / "forecast_backtest.csv"
MA_WINDOW = 3
FIRST_TEST_POSITION = MA_WINDOW  # first month forecast from a full 3-month window


def monthly_revenue(clean: pd.DataFrame) -> pd.Series:
    """Net revenue per calendar month, indexed by month start."""
    months = clean["InvoiceDate"].dt.to_period("M").dt.to_timestamp()
    return clean.groupby(months)["Revenue"].sum().sort_index()


def complete_months(series: pd.Series, last_invoice: pd.Timestamp) -> pd.Series:
    """Drop the final month if the data stops before its last day."""
    last_month = last_invoice.to_period("M").to_timestamp()
    month_end = last_month + pd.offsets.MonthEnd(0)
    if last_invoice.normalize() < month_end.normalize():
        return series[series.index < last_month]
    return series


def walk_forward_backtest(series: pd.Series) -> pd.DataFrame:
    """Forecast each month from the months before it; no future data is used."""
    values = series.to_numpy(dtype=float)
    rows = []
    for i in range(FIRST_TEST_POSITION, len(values)):
        actual = values[i]
        naive = values[i - 1]
        moving_avg = values[i - MA_WINDOW : i].mean()
        rows.append(
            {
                "month": series.index[i].strftime("%Y-%m"),
                "actual_gbp": round(actual, 2),
                "naive_forecast_gbp": round(naive, 2),
                "moving_avg_forecast_gbp": round(moving_avg, 2),
                "naive_abs_error_gbp": round(abs(actual - naive), 2),
                "moving_avg_abs_error_gbp": round(abs(actual - moving_avg), 2),
            }
        )
    return pd.DataFrame(rows)


def error_summary(backtest: pd.DataFrame) -> pd.DataFrame:
    """Mean absolute error (GBP) and MAPE (%) for each baseline."""
    rows = []
    for name, col, fc_col in [
        ("naive", "naive_abs_error_gbp", "naive_forecast_gbp"),
        ("moving_avg", "moving_avg_abs_error_gbp", "moving_avg_forecast_gbp"),
    ]:
        mae = backtest[col].mean()
        mape = 100 * (backtest[col] / backtest["actual_gbp"]).mean()
        rows.append({"method": name, "mae_gbp": round(mae, 2), "mape_pct": round(mape, 2)})
    return pd.DataFrame(rows)


def main() -> None:
    clean, _ = load_clean()
    series = complete_months(monthly_revenue(clean), clean["InvoiceDate"].max())
    backtest = walk_forward_backtest(series)
    summary = error_summary(backtest)

    OUT.mkdir(exist_ok=True)
    backtest.to_csv(BACKTEST_PATH, index=False)

    print(f"Complete months used: {len(series)} ({series.index[0]:%Y-%m} to {series.index[-1]:%Y-%m})")
    print(f"Backtest months: {len(backtest)} ({backtest['month'].iloc[0]} to {backtest['month'].iloc[-1]})")
    for _, row in summary.iterrows():
        print(f"{row['method']:>10}: MAE £{row['mae_gbp']:,.2f}, MAPE {row['mape_pct']:.2f}%")
    print(f"Wrote {BACKTEST_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
