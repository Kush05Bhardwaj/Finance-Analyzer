"""
Upload endpoint for transaction CSV files
"""
from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import Dict, Any
import pandas as pd
import os
from pathlib import Path
import shutil

router = APIRouter()

# Data paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_RAW_DIR = BASE_DIR / "data" / "raw"
DATA_RAW = DATA_RAW_DIR / "transactions.csv"

@router.post("/upload")
async def upload_transactions(file: UploadFile = File(...)) -> Dict[str, Any]:
    """
    Upload transaction CSV file
    
    Args:
        file: CSV file containing bank transactions
    
    Returns:
        Upload status and basic file info
    """
    # Validate file type
    if not file.filename.endswith('.csv'):
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are supported"
        )
    
    try:
        # Ensure data directory exists
        DATA_RAW_DIR.mkdir(parents=True, exist_ok=True)
        
        # Save uploaded file
        with open(DATA_RAW, 'wb') as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Validate CSV can be read
        df = pd.read_csv(DATA_RAW, dtype=str, encoding='utf-8', nrows=10)
        
        # Get file info
        file_size = os.path.getsize(DATA_RAW)
        
        # Count total lines (rough estimate)
        with open(DATA_RAW, 'r', encoding='utf-8') as f:
            total_lines = sum(1 for _ in f)
        
        return {
            "status": "success",
            "message": "File uploaded successfully",
            "file_info": {
                "filename": file.filename,
                "size_bytes": file_size,
                "size_kb": round(file_size / 1024, 2),
                "total_lines": total_lines,
                "columns_detected": len(df.columns)
            },
            "next_steps": [
                "Run data cleaning: POST /api/clean",
                "Or manually run notebook 01_data_cleaning.ipynb"
            ]
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error uploading file: {str(e)}"
        )

@router.get("/upload/status")
async def get_upload_status() -> Dict[str, Any]:
    """
    Check if transaction data has been uploaded
    
    Returns:
        Status of uploaded data files
    """
    files_status = {}
    
    # Check raw data
    if os.path.exists(DATA_RAW):
        df = pd.read_csv(DATA_RAW, dtype=str, encoding='utf-8', nrows=5)
        files_status["raw_data"] = {
            "exists": True,
            "path": str(DATA_RAW),
            "size_kb": round(os.path.getsize(DATA_RAW) / 1024, 2),
            "columns": len(df.columns)
        }
    else:
        files_status["raw_data"] = {"exists": False}
    
    # Check cleaned data
    cleaned_path = BASE_DIR / "data" / "cleaned" / "transactions_cleaned.csv"
    if os.path.exists(cleaned_path):
        df_clean = pd.read_csv(cleaned_path, nrows=5)
        files_status["cleaned_data"] = {
            "exists": True,
            "path": str(cleaned_path),
            "size_kb": round(os.path.getsize(cleaned_path) / 1024, 2)
        }
    else:
        files_status["cleaned_data"] = {"exists": False}
    
    return {
        "status": "success",
        "files": files_status
    }
