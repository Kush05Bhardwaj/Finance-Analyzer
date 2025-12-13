"""
Finance Analyzer API
Main FastAPI application for ML-powered financial analysis
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
from pathlib import Path

# Import route modules
from api.routes import upload, analyze, forecast

# Create FastAPI app
app = FastAPI(
    title="Finance Analyzer API",
    description="ML-powered financial transaction analysis and forecasting",
    version="1.0.0"
)

# Mount static files for frontend
static_path = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(static_path)), name="static")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(upload.router, prefix="/api", tags=["upload"])
app.include_router(analyze.router, prefix="/api", tags=["analysis"])
app.include_router(forecast.router, prefix="/api", tags=["forecasting"])

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Finance Analyzer API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "upload": "/api/upload",
            "analyze": "/api/analyze",
            "clusters": "/api/clusters",
            "forecast": "/api/forecast"
        }
    }

# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Finance Analyzer API"
    }

# Run with: uvicorn api.app:app --reload --port 8000
if __name__ == "__main__":
    uvicorn.run("api.app:app", host="0.0.0.0", port=8000, reload=True)
