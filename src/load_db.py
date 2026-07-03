import sqlite3
import pandas as pd
import os

DATA_DIR = r"c:\IITK\self project 2\data"
SQL_DIR = r"c:\IITK\self project 2\sql"
DB_PATH = os.path.join(DATA_DIR, "bank_distress.db")

# Delete DB if exists to start fresh
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)

conn = sqlite3.connect(DB_PATH)

# Execute schema.sql
with open(os.path.join(SQL_DIR, "schema.sql"), "r") as f:
    conn.executescript(f.read())

# Load CSVs to DataFrames
banks_df = pd.read_csv(os.path.join(DATA_DIR, "banks.csv"))
q_fin_df = pd.read_csv(os.path.join(DATA_DIR, "quarterly_financials.csv"))
macro_df = pd.read_csv(os.path.join(DATA_DIR, "macro_indicators.csv"))
labels_df = pd.read_csv(os.path.join(DATA_DIR, "labels.csv"))

# Write to SQLite
banks_df.to_sql("banks", conn, if_exists="append", index=False)
q_fin_df.to_sql("quarterly_financials", conn, if_exists="append", index=False)
macro_df.to_sql("macro_indicators", conn, if_exists="append", index=False)
labels_df.to_sql("labels", conn, if_exists="append", index=False)

# Execute feature_queries.sql to create the view
with open(os.path.join(SQL_DIR, "feature_queries.sql"), "r") as f:
    conn.executescript(f.read())

print("Database loaded successfully at", DB_PATH)
conn.close()
