# Memo: Bank Distress Early-Warning System Results

**To:** Risk / Strategy Team  
**From:** Analyst  
**Date:** July 2026  
**Subject:** Empirical Backtesting of the 2023 Regional Banking Crisis  

## Methodology & The "Small N" Problem
This model is designed to flag US regional banks at high risk of failure. We utilized historical FDIC Call Report data (2018-2023) and macroeconomic data (FRED) for a universe of 10 comparable regional banks—4 of which failed in early 2023, and 6 healthy peers.

**The core statistical challenge:** In our dataset of 172 total quarters, there are only **5 actual distressed quarters**. Standard supervised Machine Learning models (like Random Forest or XGBoost) completely fail to generalize here. Our Leave-One-Bank-Out cross-validation for a supervised Random Forest yielded an ROC-AUC of 0.265 (worse than random guessing) because the model simply cannot learn a generalized decision boundary from just 3 or 4 positive training examples. 

To overcome this, we pivoted to **Unsupervised Anomaly Detection using an Isolation Forest**. This approach does not use labels for training; it simply flags banks that exhibit extreme, multi-dimensional deviations from normal banking behavior based on our SQL-engineered features (Deposit Flight, Tier 1 Capital, Uninsured Deposits, Rate Sensitivity).

## Empirical Results (No Sugarcoating)

The Isolation Forest achieved an overall **ROC-AUC of 0.830**. While this looks good on paper, evaluating the true business value requires looking at Top-K Recall metrics:

- **Top 5% Recall:** If the risk team investigates the top 5% most anomalous quarters in the entire dataset (the top 8 quarters out of 172), they would successfully catch **40% (2 out of 5)** of the actual failures (Signature Bank in 22Q4 and First Republic in 23Q1). 
- **Top 20% Recall:** Expanding the investigation to the top 20% (34 quarters) catches **60% (3 out of 5)** of the failures.

### The Good
1. **Signature Bank (SBNY)** was flagged flawlessly. Its Q4 2022 anomaly score was the highest in the entire dataset (99.4th percentile). The model caught it loud and clear an entire quarter before it collapsed.
2. **First Republic (FRCB)** was flagged in Q1 2023 at the 96.5th percentile. 
3. **No labels required:** The model successfully identified these banks as massive outliers using purely mathematical isolation, proving that the SQL-engineered features contain real signal.

### The Bad
1. **First Republic in Q4 2022 was missed.** While the model caught it in Q1 2023, its Q4 2022 anomaly score was mediocre (49.4th percentile). A risk team relying solely on this model would not have flagged FRCB in late 2022.
2. **High False Positive Rate:** To catch 60% of the true failures, the risk team has to manually review 34 quarters of data. In a real-world scenario with 4,000 banks, investigating the top 20% means auditing 800 banks per quarter, which is operationally impossible without further filtering.

## Conclusion
The model proves that the 2023 bank runs were mathematically anomalous regarding deposit concentration and rate-sensitivity. However, it is not a silver bullet. The supervised models failed completely, and the unsupervised model requires accepting a high false-positive rate to catch the actual failures. This system should be used as an initial screening tool to feed a narrower list of banks to human analysts, rather than an automated decision engine.
