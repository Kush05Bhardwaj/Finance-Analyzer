"""Feature engineering for monthly spending and cash-flow ML models."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def build_monthly_features(df_clean: pd.DataFrame) -> pd.DataFrame:
    """Aggregate cleaned transactions into monthly behavioral & cash-flow features."""
    df = df_clean.copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"]).copy()

    if df.empty:
        raise ValueError("No valid dated transactions available for feature engineering.")

    df["month_str"] = df["date"].dt.to_period("M").astype(str)
    df["is_weekend"] = df["date"].dt.dayofweek >= 5

    monthly = df.groupby("month_str").agg(
        monthly_total=("amount", "sum"),
        avg_transaction=("amount", "mean"),
        std_transaction=("amount", "std"),
        transaction_count=("amount", "count"),
        min_transaction=("amount", "min"),
        max_transaction=("amount", "max"),
        weekend_transactions=("is_weekend", "sum"),
        unique_merchants=("merchant", "nunique"),
    )
    monthly["std_transaction"] = monthly["std_transaction"].fillna(0.0)

    debits = (
        df[df["amount"] < 0]
        .groupby("month_str")["amount"]
        .agg(total_debits="sum", debit_count="count")
    )
    credits = (
        df[df["amount"] > 0]
        .groupby("month_str")["amount"]
        .agg(total_credits="sum", credit_count="count")
    )

    cat_pivot = (
        df.pivot_table(
            index="month_str",
            columns="category",
            values="amount",
            aggfunc="sum",
            fill_value=0.0,
        )
    )

    features = monthly.join(debits, how="left").join(credits, how="left").join(cat_pivot, how="left")
    for col in ("total_debits", "debit_count", "total_credits", "credit_count"):
        features[col] = features[col].fillna(0.0)

    features = features.sort_index().reset_index()

    # Rolling 3-month trends
    features["monthly_total_3ma"] = features["monthly_total"].rolling(3, min_periods=1).mean()
    features["avg_transaction_3ma"] = features["avg_transaction"].rolling(3, min_periods=1).mean()
    features["transaction_count_3ma"] = features["transaction_count"].rolling(3, min_periods=1).mean()

    # Month-over-month deltas
    features["monthly_pct_change"] = (
        features["monthly_total"].pct_change().replace([np.inf, -np.inf], 0.0).fillna(0.0)
    )
    features["transaction_count_pct_change"] = (
        features["transaction_count"].pct_change().replace([np.inf, -np.inf], 0.0).fillna(0.0)
    )

    features["transactions_per_day"] = features["transaction_count"] / 30.0
    features["debit_credit_ratio"] = np.where(
        features["total_credits"] > 0,
        features["total_debits"].abs() / features["total_credits"],
        features["total_debits"].abs() / 1.0,
    )

    return features


def run_feature_pipeline(clean_path: str | Path, features_path: str | Path) -> pd.DataFrame:
    """Load cleaned transactions, build monthly features, and save to features_path."""
    df_clean = pd.read_csv(clean_path)
    features = build_monthly_features(df_clean)
    out = Path(features_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    features.to_csv(out, index=False)
    return features
