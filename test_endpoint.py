import requests
import json

url = "http://127.0.0.1:8080/predict-grid"
headers = {"X-API-KEY": "dev-test-key", "Content-Type": "application/json"}
body = {"points": [[12.97, 77.59], [26.14, 91.73]]}

try:
    response = requests.post(url, headers=headers, json=body)
    print(f"Status: {response.status_code}")
    print(json.dumps(response.json(), indent=2))
except Exception as e:
    print(f"Error: {e}")
