import os
import time
import requests
import json
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

class VoiceDetector:
    BASE_URL = "https://ai-audio-detect.undetectable.ai"
    API_KEY = os.getenv("UNDETECTABLE_API_KEY")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

    def __init__(self):
        if not self.API_KEY:
            raise ValueError("UNDETECTABLE_API_KEY not found in environment variables")
        self.headers = {
            "apikey": self.API_KEY,
            "Content-Type": "application/json"
        }
        
        if self.GEMINI_API_KEY:
            genai.configure(api_key=self.GEMINI_API_KEY)
            self.model = genai.GenerativeModel('gemini-2.5-flash')
        else:
            print("Warning: GEMINI_API_KEY not set. Explanation feature disabled.")
            self.model = None

    def analyze_audio(self, file_content: bytes, filename: str = "audio.mp3") -> dict:
        """
        Orchestrates the full analysis workflow:
        1. Get Presigned URL
        2. Upload File
        3. Start Detection
        4. Poll for Results
        5. (Parallel) Ask Gemini for explanation
        """
        print(f"Starting analysis for {filename}...")
        
        # Step 1: Undetectable AI Flow
        presigned_data = self._get_presigned_url(filename)
        upload_url = presigned_data['presigned_url']
        file_path_reference = presigned_data['file_path']
        
        self._upload_file(upload_url, file_content)
        detection_id = self._start_detection(file_path_reference)
        undetectable_result = self._poll_result(detection_id)
        
        # Step 2: Gemini Analysis (Parallel or Sequential)
        gemini_explanation = "Gemini API Key missing. Unable to generate explanation."
        if self.model:
            try:
                gemini_explanation = self._analyze_with_gemini(file_content)
            except Exception as e:
                print(f"Gemini Error: {e}")
                gemini_explanation = f"Error generating explanation: {str(e)}"

        # Combine Results
        undetectable_result['explanation'] = gemini_explanation
        return undetectable_result

    def _analyze_with_gemini(self, file_content: bytes) -> str:
        # Create a temporary file for Gemini upload (since it accepts file paths or uploaded file objects)
        # Actually, genai.upload_file expects a path.
        temp_filename = "temp_gemini_audio.mp3"
        with open(temp_filename, "wb") as f:
            f.write(file_content)
            
        try:
            audio_file = genai.upload_file(path=temp_filename)
            
            # Wait for processing? Audio is usually fast.
            while audio_file.state.name == "PROCESSING":
                time.sleep(1)
                audio_file = genai.get_file(audio_file.name)

            prompt = (
                "Listen to this audio clip. Analyze if it sounds AI-generated or Human. "
                "Explain your reasoning based on intonation, breathing, background noise, and robotic artifacts. "
                "Keep the explanation short (2-3 sentences)."
            )
            
            response = self.model.generate_content([prompt, audio_file])
            return response.text
        finally:
            if os.path.exists(temp_filename):
                os.remove(temp_filename)

    def _get_presigned_url(self, filename: str) -> dict:
        url = f"{self.BASE_URL}/get-presigned-url"
        # Remove spaces as per doc requirements
        clean_filename = filename.replace(" ", "_")
        params = {"file_name": clean_filename}
        
        # Header for this specific request (API key is a header here based on docs?)
        # Docs say: --header 'apikey: YOUR API KEY'
        headers = {"apikey": self.API_KEY}
        
        response = requests.get(url, params=params, headers=headers)
        if response.status_code != 200:
            raise Exception(f"Failed to get presigned URL: {response.text}")
        
        return response.json()

    def _upload_file(self, upload_url: str, file_content: bytes):
        # Docs say: PUT request with Content-Type. 
        # Content-Type should match the file. Assuming mp3/wav/etc.
        # Let's verify file header or just assume generic audio for now.
        headers = {
            "Content-Type": "audio/mpeg", # Defaulting to mp3 content type for safety, or we could detect.
            "x-amz-acl": "private"
        }
        
        response = requests.put(upload_url, data=file_content, headers=headers)
        if response.status_code != 200:
            raise Exception(f"Failed to upload file: {response.status_code} - {response.text}")
            
    def _start_detection(self, file_path_ref: str) -> str:
        url = f"{self.BASE_URL}/detect"
        
        # Docs say: Body includes 'key', 'url', 'document_type', 'analyzeUpToSeconds'
        payload = {
            "key": self.API_KEY,
            "url": file_path_ref,
            "document_type": "Audio",
            "analyzeUpToSeconds": 60 # Analyze first 60 seconds
        }
        
        # Docs say: POST with Content-Type: application/json
        headers = {"Content-Type": "application/json"}
        
        response = requests.post(url, json=payload, headers=headers)
        if response.status_code != 200:
             raise Exception(f"Failed to start detection: {response.text}")
             
        data = response.json()
        return data['id']

    def _poll_result(self, detection_id: str, timeout: int = 60) -> dict:
        url = f"{self.BASE_URL}/query"
        payload = {"id": detection_id}
        headers = {"Content-Type": "application/json"}
        
        start_time = time.time()
        while time.time() - start_time < timeout:
            response = requests.post(url, json=payload, headers=headers)
            if response.status_code != 200:
                print(f"Polling error: {response.status_code}")
                time.sleep(2)
                continue
                
            data = response.json()
            status = data.get("status")
            
            if status == "done":
                return self._format_result(data)
            elif status == "failed":
                raise Exception("Detection failed on server side.")
            
            time.sleep(2) # Wait before retry
            
        raise Exception("Detection timed out")

    def _format_result(self, data: dict) -> dict:
        # Docs example: {..., "result": 0.873, "result_details": { "mean_ai_prob": 0.873, ... }}
        ai_probability = data.get("result", 0)
        details = data.get("result_details", {})
        
        is_ai = ai_probability > 0.5
        
        return {
            "is_ai": is_ai,
            "confidence": ai_probability, # 0.0 to 1.0 (Higher = More likely AI)
            "details": details
        }
