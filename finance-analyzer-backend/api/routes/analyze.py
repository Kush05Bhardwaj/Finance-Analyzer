"""
Analysis endpoints for transaction insights and spending patterns
"""
from fastapi import APIRouter, HTTPException
from typing import Dict, Any
import pandas as pd
import os
from pathlib import Path

router = APIRouter()

# Data paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_CLEAN = BASE_DIR / "data" / "cleaned" / "transactions_cleaned.csv"
DATA_FEATURES = BASE_DIR / "data" / "cleaned" / "transactions_features.csv"

@router.get("/analyze")
async def get_analysis() -> Dict[str, Any]:
    """
    Get comprehensive transaction analysis
    
    Returns:
        - Total transactions count
        - Total spent and received amounts
        - Date range coverage
        - Category-wise breakdown
        - Top merchants
    """
    if not os.path.exists(DATA_CLEAN):
        raise HTTPException(
            status_code=404,
            detail="No transaction data found. Please upload transactions first."
        )
    
    try:
        # Load cleaned transactions
        df = pd.read_csv(DATA_CLEAN, parse_dates=['date'])
        
        # Calculate metrics
        total_debits = float(df[df['amount'] < 0]['amount'].sum())
        total_credits = float(df[df['amount'] > 0]['amount'].sum())
        net_flow = total_debits + total_credits
        
        # Category breakdown
        category_breakdown = df.groupby('category')['amount'].sum().to_dict()
        category_breakdown = {k: float(v) for k, v in category_breakdown.items()}
        
        # Top merchants
        top_merchants = df['merchant'].value_counts().head(10).to_dict()
        
        # Monthly trends
        df['month'] = df['date'].dt.to_period('M').astype(str)
        monthly_totals = df.groupby('month')['amount'].sum().to_dict()
        monthly_totals = {k: float(v) for k, v in monthly_totals.items()}
        
        return {
            "status": "success",
            "summary": {
                "total_transactions": int(len(df)),
                "total_spent": total_debits,
                "total_received": total_credits,
                "net_flow": net_flow,
                "date_range": {
                    "start": df['date'].min().strftime('%Y-%m-%d'),
                    "end": df['date'].max().strftime('%Y-%m-%d'),
                    "days": int((df['date'].max() - df['date'].min()).days)
                }
            },
            "breakdown": {
                "by_category": category_breakdown,
                "by_month": monthly_totals
            },
            "top_merchants": top_merchants
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing analysis: {str(e)}"
        )

@router.get("/clusters")
async def get_clusters() -> Dict[str, Any]:
    """
    Get spending pattern clusters
    
    Returns:
        - Cluster assignments for each month
        - Average spending per cluster
        - Cluster characteristics
    """
    if not os.path.exists(DATA_FEATURES):
        raise HTTPException(
            status_code=404,
            detail="Features data not found. Please run feature engineering first."
        )
    
    try:
        # Load features with clusters
        features = pd.read_csv(DATA_FEATURES)
        
        # Filter out invalid months
        features = features[features['month_str'].notna()]
        features = features[features['month_str'] != 'NaT']
        
        if 'cluster' not in features.columns:
            raise HTTPException(
                status_code=404,
                detail="Clustering not performed. Please run clustering analysis first."
            )
        
        # Build cluster response
        clusters = {}
        for cluster_id in sorted(features['cluster'].unique()):
            cluster_data = features[features['cluster'] == cluster_id]
            
            clusters[f"cluster_{int(cluster_id)}"] = {
                "months": cluster_data['month_str'].tolist(),
                "count": int(len(cluster_data)),
                "metrics": {
                    "avg_net_flow": float(cluster_data['monthly_total'].mean()),
                    "avg_transactions": float(cluster_data['transaction_count'].mean()),
                    "avg_unique_merchants": float(cluster_data['unique_merchants'].mean()),
                    "avg_debits": float(abs(cluster_data['total_debits'].mean())),
                    "avg_credits": float(cluster_data['total_credits'].mean()),
                    "debit_credit_ratio": float(cluster_data['debit_credit_ratio'].mean())
                }
            }
        
        return {
            "status": "success",
            "total_clusters": len(clusters),
            "clusters": clusters
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing clusters: {str(e)}"
        )
