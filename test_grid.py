import requests
import json
import numpy as np

url = "http://127.0.0.1:8080/predict-grid"
headers = {"X-API-KEY": "dev-test-key", "Content-Type": "application/json"}

# Generate a 10x10 grid over India
lats = np.linspace(8, 35, 10).tolist()
lons = np.linspace(68, 95, 10).tolist()
points = []
for lat in lats:
    for lon in lons:
        points.append([lat, lon])

body = {"points": points}

try:
    response = requests.post(url, headers=headers, json=body)
    print(f"Status: {response.status_code}")
    data = response.json()
    preds = data.get("predictions", [])
    print(f"Total Predictions: {len(preds)}")
    
    levels = [p['risk_level'] for p in preds]
    from collections import Counter
    print("Risk Levels:", Counter(levels))
    
    # Check Bangalore specific point
    # Search for point near Bangalore
    def dist(p): return np.sqrt((p['lat']-12.97)**2 + (p['lon']-77.59)**2)
    bangalore_pt = min(preds, key=dist)
    print(f"Bangalore-like Pt: Lat={bangalore_pt['lat']:.2f}, Lon={bangalore_pt['lon']:.2f}, Risk={bangalore_pt['risk_score']:.2f}, Level={bangalore_pt['risk_level']}")

except Exception as e:
    print(f"Error: {e}")
