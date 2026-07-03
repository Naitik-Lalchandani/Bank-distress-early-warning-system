# Bank Distress Early-Warning System

This project is a SQL-driven feature pipeline and machine learning classifier designed to flag banks showing early signs of distress, validated against the 2023 US Regional Banking Crisis (SVB, Signature, First Republic).

## Architecture

- **Data Fetching (`src/fetch_data.py`)**: Pulls real quarterly Call Report data directly from the FDIC API and macroeconomic indicators from FRED (via `pandas_datareader`).
- **Database & Schema (`sql/schema.sql`, `src/load_db.py`)**: Loads the raw CSV data into a SQLite database (`bank_distress.db`) containing `banks`, `quarterly_financials`, `macro_indicators`, and `labels` tables.
- **Feature Engineering (`sql/feature_queries.sql`)**: Complex analytical queries (window functions, rolling averages, peer ranking) implemented entirely in SQL to build the ML features (e.g., QoQ deposit growth, rate-sensitivity proxy).
- **Modeling (`src/train_model.py`)**: A Python script that uses `xgboost` and `scikit-learn` to train a classifier using Leave-One-Bank-Out Cross-Validation.

## How to Reproduce

1. Install requirements: `pip install pandas pandas-datareader requests scikit-learn xgboost shap matplotlib`
2. Fetch the data: `python src/fetch_data.py` (Outputs to `/data`)
3. Load the database: `python src/load_db.py` (Outputs to `/data/bank_distress.db`)
4. Train the model and generate reports: `python src/train_model.py` (Outputs charts and metrics to `/report`)

## Results
See the `/report` directory for the final memo, risk-ranking tables, and feature importance charts.
