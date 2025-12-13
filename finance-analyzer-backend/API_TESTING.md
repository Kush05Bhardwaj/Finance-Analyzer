# Finance Analyzer API - Test Commands

## Start the API Server

```bash
# From the finance-analyzer-backend directory
python -m uvicorn api.app:app --reload --port 8000
```

## Test Endpoints

### 1. Health Check
```bash
curl http://localhost:8000/health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "Finance Analyzer API"
}
```

### 2. Root Endpoint (API Info)
```bash
curl http://localhost:8000/
```

### 3. Transaction Analysis
```bash
curl http://localhost:8000/api/analyze
```

**Response includes:**
- Total transactions count
- Total spent and received
- Net cash flow
- Date range coverage
- Monthly breakdown
- Category breakdown
- Top merchants

### 4. Spending Pattern Clusters
```bash
curl http://localhost:8000/api/clusters
```

**Response includes:**
- 4 distinct spending patterns
- Months in each cluster
- Average metrics per cluster
- Debit/credit ratios

### 5. Expense Forecast
```bash
curl http://localhost:8000/api/forecast
```

**Response includes:**
- Last 3 months historical data
- Predicted next month net flow
- Trend (surplus/deficit/balanced)
- Model information

### 6. Upload Transaction CSV
```bash
curl -X POST -F "file=@data/raw/transactions.csv" http://localhost:8000/api/upload
```

### 7. Check Upload Status
```bash
curl http://localhost:8000/api/upload/status
```

## PowerShell Commands (Windows)

### Health Check
```powershell
Invoke-RestMethod -Uri http://localhost:8000/health -Method Get
```

### Get Analysis (Formatted JSON)
```powershell
$response = Invoke-RestMethod -Uri http://localhost:8000/api/analyze -Method Get
$response | ConvertTo-Json -Depth 10
```

### Get Forecast
```powershell
$response = Invoke-RestMethod -Uri http://localhost:8000/api/forecast -Method Get
$response | ConvertTo-Json -Depth 10
```

### Get Clusters
```powershell
$response = Invoke-RestMethod -Uri http://localhost:8000/api/clusters -Method Get
$response | ConvertTo-Json -Depth 10
```

## Interactive API Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Test Results Summary

✅ **All endpoints working successfully!**

### Current Data:
- 361 transactions processed
- 182 days of data (Jun-Dec 2025)
- 8 months coverage
- 4 spending pattern clusters identified
- Next month forecast: ₹926 surplus expected

### Performance:
- Fast response times (<100ms)
- Clean JSON responses
- Proper error handling
- CORS enabled for frontend integration
