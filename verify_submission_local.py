import requests
import base64
import json

# Configuration
API_URL = "http://localhost:8000/detect"
API_KEY = "test-secret-key"

# Create dummy payload (all zeros to trigger fast track)
dummy_bytes = b'\x00' * 150
audio_base64 = base64.b64encode(dummy_bytes).decode('utf-8')

payload = {
    "language": "en",
    "audioFormat": "mp3",
    "audioBase64": audio_base64
}

headers = {
    "x-api-key": API_KEY,
    "Content-Type": "application/json"
}

print(f"Sending request to {API_URL}...")
try:
    response = requests.post(API_URL, json=payload, headers=headers)
    
    print(f"Status Code: {response.status_code}")
    print("Response Headers:", response.headers)
    
    try:
        data = response.json()
        print("\nResponse Body:")
        print(json.dumps(data, indent=2))
        
        # Validation
        if "classification" in data and "confidence_score" in data and "is_ai" in data:
            print("\n[PASS] Response structure looks correct (includes is_ai).")
        else:
            print("\n[FAIL] Missing required keys in response.")
            
    except json.JSONDecodeError:
        print("\n[FAIL] Response is not valid JSON.")
        print(response.text)

except Exception as e:
    print(f"\n[FAIL] Request failed: {e}")
