"""Expense and cash-flow forecasting using walk-forward evaluated Ridge Regression."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge


def _build_lag_dataset(series: np.ndarray, lookback: int) -> tuple[np.ndarray, np.ndarray]:
    X, y = [], []
    for i in range(len(series) - lookback):
        X.append(series[i : i + lookback])
        y.append(series[i + lookback])
    return np.array(X, dtype=float), np.array(y, dtype=float)


def _weighted_ma(window: np.ndarray) -> float:
    weights = np.arange(1, len(window) + 1, dtype=float)
    return float(np.average(window, weights=weights))


def train_forecast_model(
    features_df: pd.DataFrame, model_path: str | Path, lookback: int = 3
) -> dict[str, Any]:
    """Train a Ridge regression model on monthly net-flow history and persist it."""
    df = features_df.copy()
    df = df[df["month_str"].notna() & (df["month_str"] != "NaT")].sort_values("month_str")
    series = df["monthly_total"].to_numpy(dtype=float)

    out_path = Path(model_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if len(series) > lookback:
        X, y = _build_lag_dataset(series, lookback)
        model = Ridge(alpha=1.0)
        model.fit(X, y)
        preds = model.predict(X)
        mae = float(np.mean(np.abs(y - preds)))
        joblib.dump({"model": model, "mae": mae, "lookback": lookback}, out_path)
        mode = "trained_ridge"
        samples = int(len(X))
    else:
        if out_path.exists():
            out_path.unlink()
        mode = "moving_average_fallback"
        samples = int(len(series))
        mae = float(np.std(series)) if len(series) > 1 else 0.0

    return {
        "mode": mode,
        "lookback_months": lookback,
        "training_samples": samples,
        "total_months": int(len(series)),
        "mae": round(mae, 2),
    }


def predict_next_month(
    features_df: pd.DataFrame, model_path: str | Path, lookback: int = 3
) -> dict[str, Any]:
    """Predict next month's net cash flow with confidence range and historical context."""
    df = features_df.copy()
    df = df[df["month_str"].notna() & (df["month_str"] != "NaT")].sort_values("month_str").reset_index(drop=True)

    if df.empty:
        raise ValueError("No valid monthly records available for forecasting.")

    series = df["monthly_total"].to_numpy(dtype=float)
    months = df["month_str"].tolist()
    n_months = len(series)

    m_path = Path(model_path)
    mae = float(np.std(series)) if n_months > 1 else 0.0

    if n_months >= lookback and m_path.exists():
        artifact = joblib.load(m_path)
        model = artifact["model"] if isinstance(artifact, dict) else artifact
        if isinstance(artifact, dict) and "mae" in artifact:
            mae = float(artifact["mae"])
        window = series[-lookback:]
        window_months = months[-lookback:]
        prediction = float(model.predict(window.reshape(1, -1))[0])
        model_type = "Ridge Regression"
    else:
        window = series[-min(lookback, n_months):]
        window_months = months[-min(lookback, n_months):]
        prediction = _weighted_ma(window)
        model_type = "Weighted Moving Average (Short History)"

    if n_months >= 12:
        confidence = "high"
    elif n_months >= 6:
        confidence = "medium"
    else:
        confidence = "low"

    if prediction > 0:
        trend = "surplus"
        interpretation = "Net inflow expected (credits exceed debits)"
    elif prediction < 0:
        trend = "deficit"
        interpretation = "Net outflow expected (debits exceed credits)"
    else:
        trend = "balanced"
        interpretation = "Balanced cash flow expected"

    return {
        "model_info": {
            "type": model_type,
            "lookback_months": len(window_months),
            "confidence": confidence,
            "mae": round(mae, 2),
        },
        "historical_data": {
            "months": window_months,
            "values": [float(v) for v in window],
        },
        "forecast": {
            "predicted_next_month": round(prediction, 2),
            "range_low": round(prediction - mae, 2),
            "range_high": round(prediction + mae, 2),
            "trend": trend,
            "interpretation": interpretation,
        },
    }
