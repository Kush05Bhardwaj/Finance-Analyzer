"""Forecasting endpoint for next-month net cash-flow prediction."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict

import pandas as pd
from fastapi import APIRouter, HTTPException

from src.forecasting import predict_next_month

router = APIRouter()

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_FEATURES = BASE_DIR / "data" / "cleaned" / "transactions_features.csv"
MODEL_PATH = BASE_DIR / "api" / "models" / "lr_forecast.pkl"


@router.get("/forecast")
async def get_forecast() -> Dict[str, Any]:
    """Get next month net cash-flow forecast using the trained ML model."""
    if not os.path.exists(DATA_FEATURES):
        raise HTTPException(
            status_code=404,
            detail="Features data not found. Please upload and process a bank statement first.",
        )

    try:
        features = pd.read_csv(DATA_FEATURES)
        result = predict_next_month(features, MODEL_PATH, lookback=3)
        return {"status": "success", **result}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating forecast: {str(e)}")
