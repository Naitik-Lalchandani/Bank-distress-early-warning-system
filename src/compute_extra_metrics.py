import os
import sqlite3
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.metrics import precision_score, recall_score, roc_auc_score, average_precision_score, confusion_matrix
import matplotlib.pyplot as plt

BASE_DIR = r"c:\IITK\self project 2"
DB_PATH = os.path.join(BASE_DIR, "data", "bank_distress.db")
REPORT_DIR = os.path.join(BASE_DIR, "report")

conn = sqlite3.connect(DB_PATH)
df = pd.read_sql_query("SELECT * FROM engineered_features", conn)
conn.close()

df = df.dropna(subset=['qoq_deposit_growth', 'nim_rolling_4q', 'rate_sensitivity_proxy']).copy()

features = [
    'rate_sensitivity_proxy',   
    'uninsured_deposit_pct',    
    'qoq_deposit_growth',       
    'tier1_capital_ratio'      
]

X = df[features].fillna(0)
y = df['distress_flag'].astype(int)

# Isolation Forest
iso_forest = IsolationForest(contamination=0.05, random_state=42)
iso_forest.fit(X)
df['anomaly_score'] = -iso_forest.score_samples(X) 
auc_iso = roc_auc_score(y, df['anomaly_score'])

# Top-K Recall Analysis
# Sort all 172 quarters by anomaly score
df_sorted = df.sort_values(by='anomaly_score', ascending=False).reset_index(drop=True)

top_5_pct_cutoff = int(len(df) * 0.05) # ~8 quarters
top_10_pct_cutoff = int(len(df) * 0.10) # ~17 quarters
top_20_pct_cutoff = int(len(df) * 0.20) # ~34 quarters

distressed_total = y.sum() # 5

captured_in_top_5 = df_sorted.iloc[:top_5_pct_cutoff]['distress_flag'].sum()
captured_in_top_10 = df_sorted.iloc[:top_10_pct_cutoff]['distress_flag'].sum()
captured_in_top_20 = df_sorted.iloc[:top_20_pct_cutoff]['distress_flag'].sum()

print("--- Empirical Evaluation of Isolation Forest ---")
print(f"Total Quarters Evaluated: {len(df)}")
print(f"Total Distressed Quarters: {distressed_total}")
print(f"Overall ROC-AUC: {auc_iso:.3f}")
print(f"\nTop-K Recall (Business Value Metric):")
print(f"If we investigate the top 5% most anomalous quarters ({top_5_pct_cutoff} quarters), we catch {captured_in_top_5}/{distressed_total} failures ({(captured_in_top_5/distressed_total)*100:.1f}%).")
print(f"If we investigate the top 10% most anomalous quarters ({top_10_pct_cutoff} quarters), we catch {captured_in_top_10}/{distressed_total} failures ({(captured_in_top_10/distressed_total)*100:.1f}%).")
print(f"If we investigate the top 20% most anomalous quarters ({top_20_pct_cutoff} quarters), we catch {captured_in_top_20}/{distressed_total} failures ({(captured_in_top_20/distressed_total)*100:.1f}%).")

print("\n--- Detailed look at the 5 distressed quarters ---")
distressed_df = df[df['distress_flag'] == 1].copy()
# get their percentile rank
df['percentile_rank'] = df['anomaly_score'].rank(pct=True)
distressed_ranks = df[df['distress_flag'] == 1][['bank_id', 'quarter', 'percentile_rank', 'anomaly_score']]
banks_df = pd.read_csv(os.path.join(BASE_DIR, "data", "banks.csv"))
distressed_ranks = distressed_ranks.merge(banks_df[['bank_id', 'ticker']], on='bank_id')
print(distressed_ranks.sort_values(by='percentile_rank', ascending=False))
