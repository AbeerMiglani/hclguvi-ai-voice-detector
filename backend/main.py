from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import uvicorn
import shutil
import os
from backend.voice_analysis import VoiceDetector

app = FastAPI(title="AI Deepfake Detector")

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Detector
try:
    detector = VoiceDetector()
except Exception as e:
    print(f"Warning: Detector failed to initialize: {e}")
    detector = None

@app.get("/")
def health_check():
    return {"status": "ok", "app": "AI Deepfake Detector"}

@app.post("/detect")
async def detect_voice(file: UploadFile = File(...)):
    if not detector:
        raise HTTPException(status_code=500, detail="Voice Detector not initialized")
    
    try:
        # Read file content
        content = await file.read()
        # Analyze
        result = detector.analyze_audio(content, filename=file.filename)
        return result
    except Exception as e:
        print(f"Error processing file: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
