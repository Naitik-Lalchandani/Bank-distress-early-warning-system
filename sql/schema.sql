CREATE TABLE IF NOT EXISTS banks (
    bank_id INTEGER PRIMARY KEY,
    name TEXT,
    ticker TEXT,
    bank_type TEXT,
    hq_state TEXT,
    failed_flag INTEGER,
    failure_date TEXT
);

CREATE TABLE IF NOT EXISTS quarterly_financials (
    bank_id INTEGER,
    quarter TEXT,
    total_assets REAL,
    total_deposits REAL,
    total_loans REAL,
    tier1_capital_ratio REAL,
    roe REAL,
    roa REAL,
    nim REAL,
    npl_ratio REAL,
    efficiency_ratio REAL,
    htm_securities REAL,
    afs_securities REAL,
    uninsured_deposit_pct REAL,
    FOREIGN KEY(bank_id) REFERENCES banks(bank_id)
);

CREATE TABLE IF NOT EXISTS macro_indicators (
    quarter TEXT PRIMARY KEY,
    fed_funds_rate REAL,
    treasury_10yr_yield REAL,
    gdp_growth REAL
);

CREATE TABLE IF NOT EXISTS labels (
    bank_id INTEGER,
    quarter TEXT,
    distress_flag INTEGER,
    distress_date TEXT,
    FOREIGN KEY(bank_id) REFERENCES banks(bank_id)
);
