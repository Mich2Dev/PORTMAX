import requests
import json

URL = "http://localhost:8081/api/vessels"

try:
    response = requests.get(URL)
    vessels = response.json()
    print(f"Total Vessels in API: {len(vessels)}")
    
    # Check spatial distribution
    baq = [v for v in vessels if 10.85 <= v['lat'] <= 11.60 and -75.30 <= v['lon'] <= -74.40]
    ctg = [v for v in vessels if 10.10 <= v['lat'] <= 10.75 and -76.10 <= v['lon'] <= -75.30]
    smr = [v for v in vessels if 11.00 <= v['lat'] <= 11.45 and -74.45 <= v['lon'] <= -74.05]
    
    print(f"BAQ Vessels: {len(baq)}")
    print(f"CTG Vessels: {len(ctg)}")
    print(f"SMR Vessels: {len(smr)}")
    
    if ctg:
        print("Sample CTG Vessel:", ctg[0])
    if smr:
        print("Sample SMR Vessel:", smr[0])

except Exception as e:
    print(f"Error checking API: {e}")
