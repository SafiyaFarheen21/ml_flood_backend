import requests
import time
import json
import numpy as np

url = "http://127.0.0.1:8080/predict-grid"
headers = {"X-API-KEY": "dev-test-key", "Content-Type": "application/json"}

# 20x20 grid = 400 points
lats = np.linspace(10, 30, 20).tolist()
lons = np.linspace(70, 90, 20).tolist()
points = [[lat, lon] for lat in lats for lon in lons]

body = {"points": points}

print(f"Testing grid with {len(points)} points...")
start = time.time()
response = requests.post(url, headers=headers, json=body)
end = time.time()

if response.status_code == 200:
    data = response.json()
    count = len(data.get("predictions", []))
    print(f"Success! Processed {count} land points in {(end - start)*1000:.2f}ms")
else:
    print(f"Failed: {response.status_code} - {response.text}")
