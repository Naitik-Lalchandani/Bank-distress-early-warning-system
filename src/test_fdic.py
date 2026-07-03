import requests
import json

url = "https://banks.data.fdic.gov/api/financials?filters=CERT:33954&limit=1"
response = requests.get(url)
print("Status:", response.status_code)
if response.status_code == 200:
    data = response.json()
    if data['data']:
        keys = list(data['data'][0]['data'].keys())
        print("Total keys:", len(keys))
        interest_keys = [k for k in keys if any(x in k for x in ['ASSET', 'DEP', 'LOAN', 'LNL', 'EQ', 'INC', 'ROA', 'ROE', 'NIM', 'CAP', 'RBC', 'NON', 'NPL', 'HTM', 'AFS', 'SEC', 'UNINS'])]
        print("Interesting keys:", interest_keys)
    else:
        print("No data found")
else:
    print(response.text)
