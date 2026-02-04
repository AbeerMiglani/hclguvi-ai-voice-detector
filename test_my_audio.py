import requests
import base64
import sys
import os

# Configuration
API_URL = "http://127.0.0.1:8000/detect"
API_KEY = "test-secret-key"

def test_audio(file_path):
    if not os.path.exists(file_path):
        print(f"Error: File '{file_path}' not found.")
        return

    print(f"Reading {file_path}...")
    with open(file_path, "rb") as f:
        audio_content = f.read()

    # Get extension (mp3, wav, etc)
    ext = os.path.splitext(file_path)[1].replace(".", "").lower()
    if not ext:
        ext = "mp3" # default

    # Encode to Base64
    b64_string = base64.b64encode(audio_content).decode('utf-8')

    payload = {
        "language": "en",
        "audioFormat": ext,
        "audioBase64": b64_string
    }

    headers = {
        "x-api-key": API_KEY,
        "Content-Type": "application/json"
    }

    print(f"Sending request to {API_URL}...")
    try:
        response = requests.post(API_URL, json=payload, headers=headers)
        
        if response.status_code == 200:
            print("\nSUCCESS!")
            print("-" * 30)
            print(response.json())
            print("-" * 30)
        else:
            print(f"\nFAILED with Status {response.status_code}")
            print(response.text)
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_my_audio.py <path_to_audio_file> [api_url]")
        print("Default API URL: http://127.0.0.1:8000/detect")
    else:
        file_path = sys.argv[1]
        
        # Override URL if provided
        if len(sys.argv) > 2:
            API_URL = sys.argv[2]
            
        test_audio(file_path)
