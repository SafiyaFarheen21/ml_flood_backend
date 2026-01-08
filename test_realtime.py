import requests
import json

url = "http://127.0.0.1:8080/predict-realtime"
params = {"lat": 26.14, "lon": 91.73} # Guwahati
headers = {"X-API-KEY": "dev-test-key"}

try:
    response = requests.get(url, headers=headers, params=params)
    print(f"Status: {response.status_code}")
    data = response.json()
    print(json.dumps(data, indent=2))
except Exception as e:
    print(f"Error: {e}")
