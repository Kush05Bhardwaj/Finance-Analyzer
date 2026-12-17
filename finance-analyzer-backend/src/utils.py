"""End-to-end ML pipeline runner for bank statement processing."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.cleaning import run_cleaning_pipeline
from src.clustering import run_clustering_pipeline
from src.features import run_feature_pipeline
from src.forecasting import train_forecast_model


def run_full_pipeline(
    raw_path: str | Path,
    clean_path: str | Path,
    features_path: str | Path,
    model_path: str | Path,
    password: str | None = None,
) -> dict[str, Any]:
    """Execute cleaning -> feature engineering -> K-Means clustering -> forecast training."""
    df_clean = run_cleaning_pipeline(raw_path, clean_path, password=password)
    run_feature_pipeline(clean_path, features_path)
    df_clustered = run_clustering_pipeline(features_path)
    train_summary = train_forecast_model(df_clustered, model_path)

    return {
        "transactions_processed": int(len(df_clean)),
        "months_aggregated": int(len(df_clustered)),
        "clusters_created": int(df_clustered["cluster"].nunique()),
        "forecast_model": train_summary,
    }
