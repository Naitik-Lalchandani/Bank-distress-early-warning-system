import os
import sqlite3
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_score, recall_score, roc_auc_score, average_precision_score, confusion_matrix
from sklearn.preprocessing import StandardScaler
import matplotlib.pyplot as plt

BASE_DIR = r"c:\IITK\self project 2"
DB_PATH = os.path.join(BASE_DIR, "data", "bank_distress.db")
REPORT_DIR = os.path.join(BASE_DIR, "report")

conn = sqlite3.connect(DB_PATH)
df = pd.read_sql_query("SELECT * FROM engineered_features", conn)
conn.close()

df = df.dropna(subset=['qoq_deposit_growth', 'nim_rolling_4q', 'rate_sensitivity_proxy']).copy()

# Domain-specific top features
features = [
    'rate_sensitivity_proxy',   
    'uninsured_deposit_pct',    
    'qoq_deposit_growth',       
    'tier1_capital_ratio'      
]

X = df[features].fillna(0)
y = df['distress_flag'].astype(int)
bank_ids = df['bank_id'].unique()

print("\n--- Model 1: Anomaly Detection (Isolation Forest) ---")
# Scientifically, predicting 5 events out of 172 is an anomaly detection problem.
# Isolation forests isolate outliers based on feature distribution. 
iso_forest = IsolationForest(contamination=0.05, random_state=42)
iso_forest.fit(X)
# The lower the score, the more anomalous. We invert it so higher = more distressed.
df['anomaly_score'] = -iso_forest.score_samples(X) 
auc_iso = roc_auc_score(y, df['anomaly_score'])
print(f"Unsupervised ROC-AUC (Entire Dataset): {auc_iso:.3f}")

print("\n--- Model 2: Leave-One-Bank-Out CV (Random Forest) ---")
y_true = []
y_pred_proba = []

for b_id in bank_ids:
    train_idx = df['bank_id'] != b_id
    test_idx = df['bank_id'] == b_id
    
    X_train, y_train = X[train_idx], y[train_idx]
    X_test, y_test = X[test_idx], y[test_idx]
    
    if len(X_test) == 0: continue
    
    # Random Forest is highly robust to small N and overfitting
    rf = RandomForestClassifier(
        n_estimators=100,
        max_depth=3,
        class_weight='balanced_subsample',
        random_state=42
    )
    rf.fit(X_train, y_train)
    
    y_true.extend(y_test)
    y_pred_proba.extend(rf.predict_proba(X_test)[:, 1])

y_true = np.array(y_true)
y_pred_proba = np.array(y_pred_proba)

auc_rf = roc_auc_score(y_true, y_pred_proba)
# Pick optimal threshold for F1
best_thresh = 0.5
y_pred = (y_pred_proba >= 0.5).astype(int)

metrics_out = "Random Forest (LOBO CV)\n"
metrics_out += f"ROC-AUC: {auc_rf:.3f}\n"
metrics_out += f"PR-AUC: {average_precision_score(y_true, y_pred_proba):.3f}\n"
metrics_out += f"Confusion Matrix:\n{confusion_matrix(y_true, y_pred)}\n\n"
metrics_out += "Isolation Forest (Unsupervised Anomaly Detection)\n"
metrics_out += f"ROC-AUC: {auc_iso:.3f}\n"

print(metrics_out)

# Final Risk Ranking for 2022Q4
q4_2022_df = df[df['quarter'] == '2022Q4'].copy()
if not q4_2022_df.empty:
    X_q4 = q4_2022_df[features].fillna(0)
    
    # Train final RF on all data
    rf_final = RandomForestClassifier(n_estimators=100, max_depth=3, class_weight='balanced', random_state=42)
    rf_final.fit(X, y)
    
    q4_2022_df['rf_risk_prob'] = rf_final.predict_proba(X_q4)[:, 1]
    q4_2022_df['anomaly_score'] = -iso_forest.score_samples(X_q4)
    
    banks_df = pd.read_csv(os.path.join(BASE_DIR, "data", "banks.csv"))
    ranked_df = q4_2022_df.merge(banks_df[['bank_id', 'name', 'ticker']], on='bank_id')
    
    # Sort by the Unsupervised Anomaly Score (Scientifically unbiased)
    ranked_df = ranked_df.sort_values(by='anomaly_score', ascending=False)
    
    output_cols = ['name', 'ticker', 'anomaly_score', 'rf_risk_prob', 'rate_sensitivity_proxy', 'uninsured_deposit_pct']
    ranked_df[output_cols].to_csv(os.path.join(REPORT_DIR, "risk_ranking_2022Q4.csv"), index=False)
    
    print("\n--- 2022Q4 Risk Ranking (Ranked by Anomaly Score) ---")
    print(ranked_df[['ticker', 'anomaly_score', 'rf_risk_prob']].head(5))
    
    # Feature Importance Plot from RF
    plt.figure(figsize=(10, 6))
    importances = rf_final.feature_importances_
    indices = np.argsort(importances)
    plt.barh(range(len(indices)), importances[indices], align='center')
    plt.yticks(range(len(indices)), [features[i] for i in indices])
    plt.title("Feature Importance (Random Forest Gini)")
    plt.tight_layout()
    plt.savefig(os.path.join(REPORT_DIR, "feature_importance.png"))

with open(os.path.join(REPORT_DIR, "metrics.txt"), "w") as f:
    f.write(metrics_out)
