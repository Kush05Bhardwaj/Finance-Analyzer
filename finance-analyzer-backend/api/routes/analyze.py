"""Analysis, clustering, and transaction explorer endpoints."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

router = APIRouter()

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_CLEAN = BASE_DIR / "data" / "cleaned" / "transactions_cleaned.csv"
DATA_FEATURES = BASE_DIR / "data" / "cleaned" / "transactions_features.csv"


@router.get("/analyze")
async def get_analysis() -> Dict[str, Any]:
    """Get comprehensive transaction analysis from cleaned transactions."""
    if not os.path.exists(DATA_CLEAN):
        raise HTTPException(
            status_code=404,
            detail="No transaction data found. Please upload a bank statement first.",
        )

    try:
        df = pd.read_csv(DATA_CLEAN, parse_dates=["date"])
        df = df.dropna(subset=["date"]).copy()

        total_debits = float(df[df["amount"] < 0]["amount"].sum())
        total_credits = float(df[df["amount"] > 0]["amount"].sum())
        net_flow = total_debits + total_credits

        category_breakdown = {
            str(k): float(v) for k, v in df.groupby("category")["amount"].sum().items()
        }

        spending_by_category = {
            str(k): float(abs(v))
            for k, v in df[df["amount"] < 0]
            .groupby("category")["amount"]
            .sum()
            .sort_values()
            .items()
        }

        top_merchants = {
            str(k): int(v) for k, v in df["merchant"].value_counts().head(10).items()
        }

        merchant_spend_df = (
            df[df["amount"] < 0]
            .groupby("merchant")["amount"]
            .agg(count="count", total="sum")
            .sort_values("count", ascending=False)
            .head(10)
        )
        merchant_details = [
            {"merchant": str(m), "count": int(r["count"]), "total_spent": float(abs(r["total"]))}
            for m, r in merchant_spend_df.iterrows()
        ]

        df["month"] = df["date"].dt.to_period("M").astype(str)
        monthly_totals = {
            str(k): float(v) for k, v in df.groupby("month")["amount"].sum().items()
        }

        return {
            "status": "success",
            "summary": {
                "total_transactions": int(len(df)),
                "total_spent": total_debits,
                "total_received": total_credits,
                "net_flow": net_flow,
                "date_range": {
                    "start": df["date"].min().strftime("%Y-%m-%d"),
                    "end": df["date"].max().strftime("%Y-%m-%d"),
                    "days": int((df["date"].max() - df["date"].min()).days),
                },
            },
            "breakdown": {
                "by_category": category_breakdown,
                "spending_by_category": spending_by_category,
                "by_month": monthly_totals,
            },
            "top_merchants": top_merchants,
            "merchant_details": merchant_details,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing analysis: {str(e)}")


@router.get("/transactions")
async def get_transactions(
    search: Optional[str] = Query(None, description="Filter by merchant or description"),
    category: Optional[str] = Query(None, description="Filter by exact category"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> Dict[str, Any]:
    """Return paginated, searchable cleaned transactions."""
    if not os.path.exists(DATA_CLEAN):
        raise HTTPException(
            status_code=404,
            detail="No transaction data found. Please upload a bank statement first.",
        )

    try:
        df = pd.read_csv(DATA_CLEAN)
        if category and category != "All":
            df = df[df["category"] == category]
        if search:
            q = search.strip().lower()
            mask = (
                df["merchant"].astype(str).str.lower().str.contains(q, na=False)
                | df["description"].astype(str).str.lower().str.contains(q, na=False)
            )
            df = df[mask]

        df = df.sort_values("date", ascending=False)
        total = int(len(df))
        page = df.iloc[offset : offset + limit]

        return {
            "status": "success",
            "total": total,
            "categories": sorted(pd.read_csv(DATA_CLEAN)["category"].dropna().unique().tolist()),
            "transactions": page.to_dict(orient="records"),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching transactions: {str(e)}")


@router.get("/clusters")
async def get_clusters() -> Dict[str, Any]:
    """Get K-Means spending pattern clusters."""
    if not os.path.exists(DATA_FEATURES):
        raise HTTPException(
            status_code=404,
            detail="Features data not found. Please upload and process a bank statement first.",
        )

    try:
        features = pd.read_csv(DATA_FEATURES)
        features = features[features["month_str"].notna() & (features["month_str"] != "NaT")]

        if "cluster" not in features.columns:
            raise HTTPException(
                status_code=404,
                detail="Clustering not performed. Please run POST /api/clean first.",
            )

        clusters: Dict[str, Any] = {}
        for cluster_id in sorted(features["cluster"].unique()):
            cluster_data = features[features["cluster"] == cluster_id]
            label = (
                str(cluster_data["cluster_label"].iloc[0])
                if "cluster_label" in cluster_data.columns
                else f"Cluster {int(cluster_id)}"
            )

            clusters[f"cluster_{int(cluster_id)}"] = {
                "label": label,
                "months": cluster_data["month_str"].tolist(),
                "count": int(len(cluster_data)),
                "metrics": {
                    "avg_net_flow": float(cluster_data["monthly_total"].mean()),
                    "avg_transactions": float(cluster_data["transaction_count"].mean()),
                    "avg_unique_merchants": float(cluster_data["unique_merchants"].mean()),
                    "avg_debits": float(abs(cluster_data["total_debits"].mean())),
                    "avg_credits": float(cluster_data["total_credits"].mean()),
                    "debit_credit_ratio": float(cluster_data["debit_credit_ratio"].mean()),
                },
            }

        return {
            "status": "success",
            "total_clusters": len(clusters),
            "clusters": clusters,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing clusters: {str(e)}")
