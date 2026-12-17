"""Upload and processing endpoints for bank statement files."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any, Dict

import pandas as pd
from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile

from src.utils import run_full_pipeline

router = APIRouter()

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_RAW_DIR = BASE_DIR / "data" / "raw"
DATA_CLEAN = BASE_DIR / "data" / "cleaned" / "transactions_cleaned.csv"
DATA_FEATURES = BASE_DIR / "data" / "cleaned" / "transactions_features.csv"
MODEL_PATH = BASE_DIR / "api" / "models" / "lr_forecast.pkl"

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".pdf"}


def _latest_raw_file() -> Path | None:
    candidates = [
        DATA_RAW_DIR / f"transactions{ext}"
        for ext in (".csv", ".xlsx", ".xls", ".pdf")
        if (DATA_RAW_DIR / f"transactions{ext}").exists()
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.stat().st_mtime)


@router.post("/upload")
async def upload_transactions(
    file: UploadFile = File(...),
    password: str | None = Form(None),
    auto_process: bool = Query(True, description="Run ML pipeline immediately after upload"),
) -> Dict[str, Any]:
    """Upload a bank statement (.csv, .xlsx, .xls, .pdf) and optionally run the ML pipeline."""
    filename = file.filename or ""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    try:
        DATA_RAW_DIR.mkdir(parents=True, exist_ok=True)
        target_path = DATA_RAW_DIR / f"transactions{ext}"

        with open(target_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        file_size = os.path.getsize(target_path)
        pipeline_result = None
        if auto_process:
            pipeline_result = run_full_pipeline(
                raw_path=target_path,
                clean_path=DATA_CLEAN,
                features_path=DATA_FEATURES,
                model_path=MODEL_PATH,
                password=password,
            )

        return {
            "status": "success",
            "message": "File uploaded and processed successfully" if auto_process else "File uploaded successfully",
            "file_info": {
                "filename": filename,
                "saved_as": str(target_path.name),
                "size_bytes": file_size,
                "size_kb": round(file_size / 1024, 2),
            },
            "pipeline": pipeline_result,
        }
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")


@router.post("/clean")
async def process_latest_statement() -> Dict[str, Any]:
    """Run the full ML pipeline (clean -> features -> K-Means -> forecast) on the latest uploaded file."""
    raw_file = _latest_raw_file()
    if raw_file is None:
        raise HTTPException(
            status_code=404,
            detail="No uploaded bank statement found. Please upload a file via POST /api/upload first.",
        )

    try:
        pipeline_result = run_full_pipeline(
            raw_path=raw_file,
            clean_path=DATA_CLEAN,
            features_path=DATA_FEATURES,
            model_path=MODEL_PATH,
        )
        return {
            "status": "success",
            "source_file": raw_file.name,
            "pipeline": pipeline_result,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error running ML pipeline: {str(e)}")


@router.get("/upload/status")
async def get_upload_status() -> Dict[str, Any]:
    """Check if transaction data and cleaned outputs exist."""
    files_status: Dict[str, Any] = {}
    raw_file = _latest_raw_file()

    if raw_file is not None:
        files_status["raw_data"] = {
            "exists": True,
            "path": str(raw_file),
            "size_kb": round(os.path.getsize(raw_file) / 1024, 2),
        }
    else:
        files_status["raw_data"] = {"exists": False}

    if DATA_CLEAN.exists():
        df_clean = pd.read_csv(DATA_CLEAN, nrows=5)
        files_status["cleaned_data"] = {
            "exists": True,
            "path": str(DATA_CLEAN),
            "size_kb": round(os.path.getsize(DATA_CLEAN) / 1024, 2),
            "columns": list(df_clean.columns),
        }
    else:
        files_status["cleaned_data"] = {"exists": False}

    return {"status": "success", "files": files_status}
