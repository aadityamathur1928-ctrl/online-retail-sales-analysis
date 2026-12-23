"""Day 8: RFM + K-Means clustering (optional extension from the project overview).

Reads the per-customer RFM table produced by `src/clean_and_analyse.py`,
clusters customers on log-transformed Recency, Frequency and Monetary values,
and compares the data-driven clusters with the rule-based RFM segments.

Run from the repo root after `python src/clean_and_analyse.py`:
    python src/kmeans_segments.py
Outputs (CSV + PNG) are written to outputs/.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
RFM_PATH = OUT / "rfm_customers.csv"
FEATURES = ["recency_days", "frequency", "monetary_gbp"]

# The silhouette score is highest at k=2 (a coarse active/lapsed split), and
# inertia keeps falling as k grows. We use k=4: smaller k gives only coarse
# groups, while from k=5 onward the smallest cluster drops below 8% of
# customers and silhouette does not improve. We still report every k in
# kmeans_k_selection.csv so the choice is transparent.
N_CLUSTERS = 4
K_RANGE = range(2, 9)


def load_features() -> tuple[pd.DataFrame, np.ndarray]:
    rfm = pd.read_csv(RFM_PATH)
    # RFM features are heavily right-skewed (a few wholesale-sized orders and
    # spenders). log1p shrinks that skew, then StandardScaler puts the three
    # features on the same scale so monetary does not dominate the distance.
    log_features = np.log1p(rfm[FEATURES])
    scaled = StandardScaler().fit_transform(log_features)
    return rfm, scaled


def name_clusters(summary: pd.DataFrame) -> dict[int, str]:
    """Name clusters deterministically from their average monetary value."""
    by_monetary = summary.sort_values("avg_monetary_gbp", ascending=False)
    names = [
        "High-value frequent buyers",
        "Mid-value regulars",
        "Recent low-spend buyers",
        "Lapsed low-spend buyers",
    ]
    return {
        int(cluster): names[rank]
        for rank, cluster in enumerate(by_monetary["kmeans_cluster"])
    }


def main() -> None:
    OUT.mkdir(exist_ok=True)
    rfm, scaled = load_features()

    # --- Choose k: elbow (inertia) + silhouette ----------------------------
    selection_rows = []
    for k in K_RANGE:
        model = KMeans(n_clusters=k, n_init=10, random_state=42).fit(scaled)
        selection_rows.append(
            {
                "k": k,
                "inertia": round(float(model.inertia_), 2),
                "silhouette": round(float(silhouette_score(scaled, model.labels_)), 4),
                "smallest_cluster_pct": round(
                    100 * float(np.bincount(model.labels_).min()) / len(rfm), 2
                ),
            }
        )
    selection = pd.DataFrame(selection_rows)
    selection.to_csv(OUT / "kmeans_k_selection.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].plot(selection["k"], selection["inertia"], marker="o")
    axes[0].set_title("Elbow: inertia by number of clusters")
    axes[0].set_xlabel("k (clusters)")
    axes[0].set_ylabel("Inertia")
    axes[1].plot(selection["k"], selection["silhouette"], marker="o")
    axes[1].set_title("Silhouette score by number of clusters")
    axes[1].set_xlabel("k (clusters)")
    axes[1].set_ylabel("Silhouette score")
    fig.tight_layout()
    fig.savefig(OUT / "kmeans_k_selection.png", dpi=150)
    plt.close(fig)

    # --- Final model (k=4) and cluster profiles ----------------------------
    model = KMeans(n_clusters=N_CLUSTERS, n_init=10, random_state=42).fit(scaled)
    rfm["kmeans_cluster"] = model.labels_

    total_revenue = float(rfm["monetary_gbp"].sum())
    raw_summary = (
        rfm.groupby("kmeans_cluster")
        .agg(
            customers=("CustomerID", "size"),
            revenue_gbp=("monetary_gbp", "sum"),
            avg_recency_days=("recency_days", "mean"),
            median_recency_days=("recency_days", "median"),
            avg_frequency=("frequency", "mean"),
            median_frequency=("frequency", "median"),
            avg_monetary_gbp=("monetary_gbp", "mean"),
            median_monetary_gbp=("monetary_gbp", "median"),
        )
        .reset_index()
    )
    cluster_names = name_clusters(raw_summary)
    rfm["cluster_name"] = rfm["kmeans_cluster"].map(cluster_names)
    raw_summary["cluster_name"] = raw_summary["kmeans_cluster"].map(cluster_names)

    # Which rule-based RFM segment dominates each cluster?
    rule_mix = pd.crosstab(rfm["cluster_name"], rfm["segment"])
    top_segment = rule_mix.idxmax(axis=1)
    top_segment_share = (
        100 * rule_mix.max(axis=1) / rule_mix.sum(axis=1)
    ).round(1)
    champions_share = (
        100 * rule_mix.get("Champions", pd.Series(0, index=rule_mix.index))
        / rule_mix.sum(axis=1)
    ).round(1)

    summary = raw_summary.copy()
    summary["customer_share_pct"] = (100 * summary["customers"] / len(rfm)).round(2)
    summary["revenue_share_pct"] = (100 * summary["revenue_gbp"] / total_revenue).round(2)
    summary["avg_recency_days"] = summary["avg_recency_days"].round(1)
    summary["avg_frequency"] = summary["avg_frequency"].round(2)
    summary["avg_monetary_gbp"] = summary["avg_monetary_gbp"].round(2)
    summary["median_monetary_gbp"] = summary["median_monetary_gbp"].round(2)
    summary["revenue_gbp"] = summary["revenue_gbp"].round(2)
    summary["most_common_rfm_segment"] = summary["cluster_name"].map(top_segment)
    summary["most_common_rfm_segment_share_pct"] = summary["cluster_name"].map(
        top_segment_share
    )
    summary["pct_rule_based_champions"] = summary["cluster_name"].map(champions_share)
    summary = summary.sort_values("avg_monetary_gbp", ascending=False).reset_index(
        drop=True
    )
    summary.to_csv(OUT / "kmeans_cluster_summary.csv", index=False)

    # Cluster x rule-based segment comparison table (counts and row shares).
    mix = rule_mix.copy()
    mix["total"] = mix.sum(axis=1)
    mix = mix.loc[summary["cluster_name"]].reset_index()
    mix.to_csv(OUT / "kmeans_vs_rfm_segments.csv", index=False)

    # Per-customer assignments for auditability.
    rfm[
        [
            "CustomerID",
            "recency_days",
            "frequency",
            "monetary_gbp",
            "segment",
            "kmeans_cluster",
            "cluster_name",
        ]
    ].to_csv(OUT / "rfm_kmeans_customers.csv", index=False)

    # --- Chart: average profile of each cluster ----------------------------
    chart = summary.sort_values("avg_monetary_gbp")
    fig, axes = plt.subplots(1, 3, figsize=(14, 5))
    panels = [
        ("avg_recency_days", "Avg recency (days)", "Lower = bought more recently"),
        ("avg_frequency", "Avg orders", "Invoices per customer"),
        ("avg_monetary_gbp", "Avg monetary value (GBP)", "Revenue per customer"),
    ]
    for ax, (col, title, xlabel) in zip(axes, panels):
        ax.barh(chart["cluster_name"], chart[col])
        ax.set_title(title)
        ax.set_xlabel(xlabel)
    fig.suptitle("K-Means customer profiles (k=4, RFM features)")
    fig.tight_layout()
    fig.savefig(OUT / "kmeans_cluster_profiles.png", dpi=150)
    plt.close(fig)

    print(selection.to_string(index=False))
    print()
    print(
        summary[
            [
                "cluster_name",
                "customers",
                "customer_share_pct",
                "revenue_share_pct",
                "avg_recency_days",
                "avg_frequency",
                "avg_monetary_gbp",
                "most_common_rfm_segment",
                "most_common_rfm_segment_share_pct",
            ]
        ].to_string(index=False)
    )
    print(f"\noutputs written to {OUT}")


if __name__ == "__main__":
    main()
