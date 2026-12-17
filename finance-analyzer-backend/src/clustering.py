"""K-Means clustering for monthly spending behavior segmentation."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

CLUSTER_FEATURE_COLS = [
    "monthly_total",
    "total_debits",
    "total_credits",
    "transaction_count",
    "unique_merchants",
    "debit_credit_ratio",
]


def _label_cluster(row: pd.Series, median_tx: float) -> str:
    net = row["monthly_total"]
    tx_count = row["transaction_count"]
    if net > 0 and tx_count >= median_tx:
        return "Surplus & Active"
    if net > 0:
        return "Surplus & Moderate"
    if net < 0 and tx_count >= median_tx:
        return "High Spending"
    return "Deficit / Low Activity"


def cluster_spending_patterns(
    features_df: pd.DataFrame, max_k: int = 4, random_state: int = 42
) -> pd.DataFrame:
    """Fit K-Means on monthly features and assign cluster IDs and human-readable labels."""
    df = features_df.copy()
    n_samples = len(df)
    if n_samples == 0:
        raise ValueError("Cannot cluster an empty features DataFrame.")

    cols = [c for c in CLUSTER_FEATURE_COLS if c in df.columns]
    X = df[cols].fillna(0.0).to_numpy(dtype=float)

    if n_samples == 1:
        df["cluster"] = 0
    else:
        k = min(max_k, n_samples)
        if n_samples <= 4:
            k = min(2, n_samples)
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        kmeans = KMeans(n_clusters=k, random_state=random_state, n_init=10)
        df["cluster"] = kmeans.fit_predict(X_scaled)

    median_tx = float(df["transaction_count"].median()) if "transaction_count" in df.columns else 0.0
    cluster_means = df.groupby("cluster")[["monthly_total", "transaction_count"]].mean()
    label_map = {
        cid: _label_cluster(row, median_tx)
        for cid, row in cluster_means.iterrows()
    }
    df["cluster_label"] = df["cluster"].map(label_map)
    return df


def run_clustering_pipeline(features_path: str | Path, max_k: int = 4) -> pd.DataFrame:
    """Load features CSV, run K-Means clustering, and overwrite features CSV with cluster labels."""
    path = Path(features_path)
    features = pd.read_csv(path)
    clustered = cluster_spending_patterns(features, max_k=max_k)
    clustered.to_csv(path, index=False)
    return clustered
