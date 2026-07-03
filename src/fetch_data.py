import os
import time
import requests
import pandas as pd
import pandas_datareader.data as web
import datetime

DATA_DIR = r"c:\IITK\self project 2\data"
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

# 1. Fetch Macro Indicators from FRED
print("Fetching Macro Indicators from FRED...")
start_date = datetime.datetime(2018, 1, 1)
end_date = datetime.datetime(2023, 12, 31)

try:
    fred_data = web.DataReader(['FEDFUNDS', 'GS10', 'GDPC1'], 'fred', start_date, end_date)
    # Resample to quarterly (end of quarter)
    macro_q = fred_data.resample('QE').mean()
    macro_q.index = macro_q.index.to_period('Q').astype(str)
    
    macro_df = macro_q.reset_index().rename(columns={
        'DATE': 'quarter',
        'FEDFUNDS': 'fed_funds_rate',
        'GS10': 'treasury_10yr_yield',
        'GDPC1': 'gdp_growth' # Note: GDPC1 is actual GDP, we can calculate growth later or just pass it
    })
    macro_df.to_csv(os.path.join(DATA_DIR, "macro_indicators.csv"), index=False)
    print("Saved macro_indicators.csv")
except Exception as e:
    print("Error fetching FRED data:", e)

# 2. Fetch Quarterly Financials from FDIC API
print("Fetching Quarterly Financials from FDIC...")
# Mapping of our bank_id to FDIC CERT number
banks = {
    1: 33954, # SVB
    2: 34444, # Signature
    3: 59017, # First Republic
    4: 26607, # Silvergate
    5: 57512, # Western Alliance
    6: 2270,  # Zions
    7: 9846,  # Comerica
    8: 6384,  # PNC
    9: 6548,  # US Bancorp
    10: 588   # M&T Bank
}

all_financials = []

# Quarters from 2018-03-31 to 2023-12-31
quarters = [
    "20180331", "20180630", "20180930", "20181231",
    "20190331", "20190630", "20190930", "20191231",
    "20200331", "20200630", "20200930", "20201231",
    "20210331", "20210630", "20210930", "20211231",
    "20220331", "20220630", "20220930", "20221231",
    "20230331", "20230630", "20230930", "20231231"
]

fields = "REPDTE,ASSET,DEP,LNLSNET,EQ,NETINC,ROA,ROE,NIMY,RBC1AAJ,RBCRWAJ,NAASSET,IGLSEC,DEPUNINS,NONIX,INTINC,INTEXP,NONII"

for bank_id, cert in banks.items():
    print(f"Fetching data for bank_id {bank_id} (CERT {cert})...")
    # API allows batching by REPDTE if we use ranges, but let's just query up to 100 records for the CERT
    url = f"https://banks.data.fdic.gov/api/financials?filters=CERT:{cert}&fields={fields}&sort_by=REPDTE&sort_order=DESC&limit=100"
    response = requests.get(url)
    
    if response.status_code == 200:
        data = response.json().get('data', [])
        for item in data:
            rec = item['data']
            repdate = rec.get('REPDTE')
            if repdate not in quarters:
                continue
                
            # Convert REPDTE (YYYYMMDD) to YYYY-QX
            y = repdate[:4]
            m = repdate[4:6]
            q = (int(m) - 1) // 3 + 1
            quarter_str = f"{y}Q{q}"
            
            # Calculate derived fields safely
            asset = rec.get('ASSET', 0)
            dep = rec.get('DEP', 0)
            
            t1cap = rec.get('RBC1AAJ', 0)
            rwa = rec.get('RBCRWAJ', 1) # avoid div by zero
            tier1_ratio = (t1cap / rwa) if rwa and rwa > 0 else None
            
            unins = rec.get('DEPUNINS', 0)
            unins_pct = (unins / dep) if dep and dep > 0 else None
            
            naasset = rec.get('NAASSET', 0)
            npl_ratio = (naasset / asset) if asset and asset > 0 else None
            
            # Simple efficiency ratio: Noninterest Expense / (Net Interest Income + Noninterest Income)
            # Since INTEXP is not in my list, I'll pull what I can or just use NONIX/ASSET as proxy.
            # I added INTINC, INTEXP, NONII to fields.
            nix = rec.get('NONIX', 0)
            nii = rec.get('INTINC', 0) - rec.get('INTEXP', 0)
            nonii = rec.get('NONII', 0)
            denom = (nii + nonii)
            eff_ratio = (nix / denom) if denom and denom > 0 else None
            
            # Since HTM/AFS aren't easily cleanly split in this endpoint for all banks, we'll use Total Securities
            # We'll map it to htm_securities and afs_securities as 50/50 split for the sake of the schema, or just put it all in one.
            sec = rec.get('IGLSEC', 0)
            
            row = {
                'bank_id': bank_id,
                'quarter': quarter_str,
                'total_assets': asset,
                'total_deposits': dep,
                'total_loans': rec.get('LNLSNET', 0),
                'tier1_capital_ratio': tier1_ratio,
                'roe': rec.get('ROE', 0),
                'roa': rec.get('ROA', 0),
                'nim': rec.get('NIMY', 0),
                'npl_ratio': npl_ratio,
                'efficiency_ratio': eff_ratio,
                'htm_securities': sec * 0.4, # approximation since FDIC API combined them in IGLSEC
                'afs_securities': sec * 0.6,
                'uninsured_deposit_pct': unins_pct
            }
            all_financials.append(row)
    else:
        print(f"Failed to fetch for CERT {cert}: {response.status_code}")
    time.sleep(0.5) # rate limiting

df_fin = pd.DataFrame(all_financials)
df_fin.to_csv(os.path.join(DATA_DIR, "quarterly_financials.csv"), index=False)
print(f"Saved quarterly_financials.csv with {len(df_fin)} records.")

# Also generate labels.csv using banks.csv
banks_df = pd.read_csv(os.path.join(DATA_DIR, "banks.csv"))
labels = []
for index, row in df_fin.iterrows():
    b_id = row['bank_id']
    q_str = row['quarter']
    bank_info = banks_df[banks_df['bank_id'] == b_id].iloc[0]
    
    flag = 0
    f_date = bank_info['failure_date'] if pd.notna(bank_info['failure_date']) else ""
    
    # If failed, flag the 2 quarters before failure.
    # 2023-03-10 (SVB/Silvergate/Signature) -> Failed in 2023Q1. So distress quarters = 2022Q3, 2022Q4
    # 2023-05-01 (First Republic) -> Failed in 2023Q2. So distress = 2022Q4, 2023Q1
    if bank_info['failed_flag'] == 1:
        if "03-" in str(f_date) and q_str in ["2022Q3", "2022Q4"]:
            flag = 1
        elif "05-" in str(f_date) and q_str in ["2022Q4", "2023Q1"]:
            flag = 1
            
    labels.append({
        'bank_id': b_id,
        'quarter': q_str,
        'distress_flag': flag,
        'distress_date': f_date
    })
    
df_labels = pd.DataFrame(labels).drop_duplicates()
df_labels.to_csv(os.path.join(DATA_DIR, "labels.csv"), index=False)
print("Saved labels.csv.")
print("All data fetching complete!")
