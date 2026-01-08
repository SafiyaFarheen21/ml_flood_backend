import requests
import json

url = "http://127.0.0.1:8080/predict-grid"
headers = {"X-API-KEY": "dev-test-key", "Content-Type": "application/json"}

points = [
    [19.07, 72.87], # Mumbai (India Coast)
    [14.00, 72.50], # Arabian Sea (Offshore - should be skipped)
    [10.00, 78.00], # Madurai (South India - should be KEPT)
    [31.52, 74.35], # Lahore (Pakistan - should be skipped)
    [27.71, 85.32], # Kathmandu (Nepal - should be skipped)
    [35.14, 85.12], # Tibet/China (should be skipped)
    [21.91, 95.95], # Myanmar (should be skipped)
    [15.00, 85.00], # Bay of Bengal (Offshore - should be skipped)
    [26.11, 91.73], # Guwahati (Assam - should be KEPT)
]

body = {"points": points}

print("Verifying Geofencing and Coastal Risk...")
response = requests.post(url, headers=headers, json=body)

if response.status_code == 200:
    data = response.json()
    preds = data.get("predictions", [])
    print(f"Total points returned: {len(preds)}")
    
    for p in preds:
        print(f"Returned Pt: ({p['lat']:.2f}, {p['lon']:.2f}) Risk: {p['risk_score']:.2f} Level: {p['risk_level']} Depth: {p['depth']:.2f}")
        
    mumbai_risk = next((p for p in preds if abs(p['lat'] - 19.07) < 0.5), None)
    if mumbai_risk:
        print(f"Mumbai Found! Risk: {mumbai_risk['risk_score']:.2f}")
        if mumbai_risk['risk_score'] > 0.1:
            print(f"SUCCESS: Coastal Risk detected ({mumbai_risk['risk_level']})")
        else:
            print("FAILED: Mumbai risk score too low.")
    else:
        print("FAILED: Mumbai point was SKIPPED by backend filters.")
else:
    print(f"Error: {response.status_code} - {response.text}")
