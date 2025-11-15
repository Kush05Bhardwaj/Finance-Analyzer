# Finance Analyzer — Backend

> Personal Finance Analyzer — backend-first, notebook-driven ML pipeline to clean user bank statements, cluster spending, and forecast future expenses.

---

## Project overview

This repository contains the backend code and notebooks for **Finance Analyzer** — an ML-powered pipeline that:

* Cleans and normalizes bank/payment transaction CSVs (various formats)
* Extracts merchant names and maps transactions to categories
* Produces feature-engineered datasets for ML
* Clusters spending behavior (KMeans) and explains clusters
* Forecasts next-month expenses using regression/time-series models
* Generates charts and JSON summaries suitable for a frontend dashboard

The project is intentionally notebook-first: develop and validate in Jupyter notebooks, then extract reusable functions into `src/` and wrap them in a lightweight API in `api/`.

---

## Key features

* Robust CSV ingestion to support bank statements, UPI, wallets (Google Pay, PhonePe, Paytm) and exported CSV/PDF-derived tables
* Automatic cleaning: date parsing, debit/credit → signed `amount`, merchant extraction, category mapping
* Configurable `CATEGORY_KEYWORDS` mapping for quick iteration
* Notebook-driven development: each major step has its own notebook for reproducibility and demo
* Exportable cleaned CSV and saved model artifacts for easy deployment

---

## Folder structure

```
finance-analyzer-backend/

├── data/
│   ├── raw/                   # uploaded user CSVs (temporary)
│   ├── cleaned/               # cleaned CSV outputs
│   └── sample/                # sample CSV for testing
│
├── notebooks/
│   ├── 01_data_cleaning.ipynb
│   ├── 02_feature_engineering.ipynb
│   ├── 03_kmeans_clustering.ipynb
│   ├── 04_expense_forecasting.ipynb
│   └── 05_api_integration.ipynb
│
├── src/
│   ├── cleaning.py            # clean_transactions() function
│   ├── features.py            # feature engineering helpers
│   ├── clustering.py          # KMeans utilities
│   ├── forecasting.py         # forecasting and model training
│   ├── visualizer.py          # plotting helpers
│   └── utils.py               # helpers
│
├── api/
│   ├── app.py                 # Flask/FastAPI entrypoint
│   ├── routes/
│   │   ├── upload.py
│   │   └── analyze.py
│   └── models/                # saved ML models (.pkl)
│
├── requirements.txt
└── README.md
```

---

## Quickstart (run locally)

1. Clone this repo.
2. Create a virtual environment (recommended) and install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate   # macOS/Linux
.\.venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

3. Open `notebooks/01_data_cleaning.ipynb` and either place your CSV at `data/raw/transactions.csv` or update the path inside the notebook.
4. Run the cleaning notebook to produce `data/cleaned/transactions_cleaned.csv` and inspect results.
5. Continue to `02_feature_engineering.ipynb` → `03_kmeans_clustering.ipynb` → `04_expense_forecasting.ipynb`.

---

## CSV requirements & behavior

* The cleaning pipeline expects common column names: date (`Tran Date`, `Date`), description/particulars (`Particulars`, `Description`), `Debit`, and `Credit`.
* If your CSV uses a different format, the cleaning notebook contains heuristics to detect the date/description/amount columns automatically.
* Debit values are converted to **negative** amounts and credit values to **positive** amounts.
* The pipeline will create a `merchant` column (heuristic extraction) and a `category` column (keyword-mapped). You can edit `CATEGORY_KEYWORDS` to improve mapping.

---

## Development workflow

1. **Prototype in notebooks** — experiment with parsing heuristics, category keywords, feature engineering and models.
2. **Refactor reusable code into `src/`** — small, well-tested functions (e.g., `clean_transactions()` in `cleaning.py`).
3. **Expose backend endpoints** in `api/` by importing `src` functions.
4. **Frontend** later consumes API endpoints `/upload`, `/analyze`, `/forecast` and renders results.

---

## Notes & next steps

* Next I will generate the `notebooks/01_data_cleaning.ipynb` (done if you used the earlier step) and create the folder skeleton in `/mnt/data` if you want.
* After cleaning, we will iterate on category keywords and merchant extraction to maximize accuracy for your bank formats.
* Final step: wrap the pipeline in a Streamlit app or Flask/FastAPI + React frontend.

---

If you want, I can now:

* Generate the full folder skeleton inside `/mnt/data/finance-analyzer-backend/` with placeholder files, or
* Create `src/cleaning.py` from the notebook code, or
* Run the cleaning notebook on the CSV you uploaded and show cleaned results.

Reply with which option to do next.
