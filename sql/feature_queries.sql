-- Core analytical queries to engineer features for the ML model

CREATE VIEW IF NOT EXISTS engineered_features AS 
WITH base AS (
    SELECT 
        q.bank_id,
        q.quarter,
        q.total_assets,
        q.total_deposits,
        q.total_loans,
        q.tier1_capital_ratio,
        q.roe,
        q.roa,
        q.nim,
        q.npl_ratio,
        q.efficiency_ratio,
        q.htm_securities,
        q.afs_securities,
        q.uninsured_deposit_pct,
        m.fed_funds_rate,
        m.treasury_10yr_yield,
        l.distress_flag
    FROM quarterly_financials q
    LEFT JOIN macro_indicators m ON q.quarter = m.quarter
    LEFT JOIN labels l ON q.bank_id = l.bank_id AND q.quarter = l.quarter
),
calc AS (
    SELECT 
        *,
        -- 1. Quarter-over-Quarter Deposit Growth
        -- Measures deposit flight, the primary immediate cause of failure for SVB and Signature.
        -- Large negative values indicate a run on the bank.
        (total_deposits - LAG(total_deposits, 1) OVER (PARTITION BY bank_id ORDER BY quarter)) / NULLIF(LAG(total_deposits, 1) OVER (PARTITION BY bank_id ORDER BY quarter), 0) AS qoq_deposit_growth,
        
        -- 2. Rolling Average Net Interest Margin (4 quarters)
        -- Smooths out short-term fluctuations to show the underlying profitability trend of the lending business.
        AVG(nim) OVER (PARTITION BY bank_id ORDER BY quarter ROWS BETWEEN 3 PRECEDING AND CURRENT ROW) AS nim_rolling_4q,
        
        -- 3. Capital Strength Rank relative to Peers
        -- Ranks the bank's Tier 1 Capital Ratio against all other banks in the same quarter.
        -- 1 = Highest Capital, N = Lowest Capital. Identifies the weakest links in the system.
        RANK() OVER (PARTITION BY quarter ORDER BY tier1_capital_ratio DESC) AS capital_strength_rank,
        
        -- 4. Rate-Sensitivity Proxy (HTM / Assets * 10yr Yield Change)
        -- A rough proxy for unrealized losses. If a bank holds a large % of HTM securities, 
        -- and the 10-year yield rises sharply (like in 2022-2023), the unrecorded unrealized losses grow.
        -- This directly models the SVB balance sheet trap.
        (htm_securities / NULLIF(total_assets, 0)) * (treasury_10yr_yield - LAG(treasury_10yr_yield, 4) OVER (PARTITION BY bank_id ORDER BY quarter)) AS rate_sensitivity_proxy
        
    FROM base
)
SELECT * FROM calc;
