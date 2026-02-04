import requests
import json
import base64
import os

ENDPOINT_URL = "http://127.0.0.1:8000/detect"
API_KEY = "test-secret-key"

def create_sample_submission():
    # Create a 2KB dummy audio file (zeros) to bypass the "minimum 1KB" check.
    # Data is not valid audio, so "Invalid Base64" or "Analysis Failed" is expected,
    # but "File size too small" should go away.
    dummy_data = b"\x00" * 2048
    b64_str = base64.b64encode(dummy_data).decode()
    
    return {
        "Language": "en",
        "Audio Format": "mp3",
        "Audio Base64 Format": b64_str
    }

def test_endpoint():
    headers = {
        "x-api-key": API_KEY,
        "Content-Type": "application/json"
    }
    
    payload = create_sample_submission()
    
    try:
        print(f"Sending request to {ENDPOINT_URL}...")
        response = requests.post(ENDPOINT_URL, json=payload, headers=headers)
        
        print(f"Status Code: {response.status_code}")
        print(f"Response Body: {response.text}")
        
        if response.status_code == 200:
            data = response.json()
            required_keys = ["classification", "confidence_score", "explanation"]
            missing = [k for k in required_keys if k not in data]
            if missing:
                print(f"FAIL: Missing keys in response: {missing}")
            else:
                print("PASS: Response structure is correct.")
        elif response.status_code == 403:
            print("FAIL: Auth failed.")
        else:
            print("FAIL: Unexpected error.")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_endpoint()
