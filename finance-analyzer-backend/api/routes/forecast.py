"""
Forecasting endpoint for expense prediction
"""
from fastapi import APIRouter, HTTPException
from typing import Dict, Any
import pandas as pd
import joblib
import os
from pathlib import Path

router = APIRouter()

# Data paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_FEATURES = BASE_DIR / "data" / "cleaned" / "transactions_features.csv"
MODEL_PATH = BASE_DIR / "api" / "models" / "lr_forecast.pkl"

@router.get("/forecast")
async def get_forecast() -> Dict[str, Any]:
    """
    Get next month expense forecast using trained Linear Regression model
    
    Returns:
        - Historical monthly data (last 3 months)
        - Predicted next month net flow
        - Model confidence metrics
    """
    if not os.path.exists(DATA_FEATURES):
        raise HTTPException(
            status_code=404,
            detail="Features data not found. Please run feature engineering first."
        )
    
    if not os.path.exists(MODEL_PATH):
        raise HTTPException(
            status_code=404,
            detail="Forecasting model not found. Please train the model first."
        )
    
    try:
        # Load features
        features = pd.read_csv(DATA_FEATURES)
        
        # Filter out invalid months
        features = features[features['month_str'].notna()]
        features = features[features['month_str'] != 'NaT']
        features = features.sort_values('month_str').reset_index(drop=True)
        
        # Load trained model
        model = joblib.load(MODEL_PATH)
        
        # Get last N months for prediction
        N = 3  # Lookback window
        
        if len(features) < N:
            raise HTTPException(
                status_code=400,
                detail=f"Need at least {N} months of data for forecasting. Currently have: {len(features)}"
            )
        
        # Extract last N months
        last_months = features['monthly_total'].tail(N).values
        month_labels = features['month_str'].tail(N).tolist()
        
        # Make prediction
        prediction = model.predict(last_months.reshape(1, -1))[0]
        
        # Determine trend
        if prediction > 0:
            trend = "surplus"
            interpretation = "More credits than debits expected"
        elif prediction < 0:
            trend = "deficit"
            interpretation = "More debits than credits expected"
        else:
            trend = "balanced"
            interpretation = "Balanced cash flow expected"
        
        return {
            "status": "success",
            "model_info": {
                "type": "Linear Regression",
                "lookback_months": N,
                "confidence": "medium"
            },
            "historical_data": {
                "months": month_labels,
                "values": [float(val) for val in last_months]
            },
            "forecast": {
                "predicted_next_month": float(prediction),
                "trend": trend,
                "interpretation": interpretation
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating forecast: {str(e)}"
        )
