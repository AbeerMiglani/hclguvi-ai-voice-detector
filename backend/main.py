from fastapi import FastAPI, HTTPException, Security, Depends
from fastapi.security import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import base64
import binascii
import logging
import uvicorn
import os
from backend.voice_analysis import VoiceDetector

app = FastAPI(title="AI Deepfake Detector")
logger = logging.getLogger(__name__)

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Authentication Schema
API_KEY_NAME = "x-api-key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=True)

# Expect the API key to be set in environment variables
EXPECTED_API_KEY = os.getenv("API_KEY", "test-secret-key")

async def get_api_key(api_key: str = Security(api_key_header)):
    if api_key != EXPECTED_API_KEY:
        raise HTTPException(
            status_code=403,
            detail="Could not validate credentials",
        )
    return api_key

# Input Schema
class VoiceSubmission(BaseModel):
    # The evaluator sends camelCase keys based on the error log
    language: str
    # alias handles 'audioFormat' from client mapping to 'audio_format'
    audio_format: str = Field(..., alias="audioFormat")
    # alias handles 'audioBase64'
    audio_base64: str = Field(..., alias="audioBase64")
    
    class Config:
        # Allow population by field name so we can also just send snake_case if needed
        populate_by_name = True
        # For Pydantic V1 compat (if installed):
        allow_population_by_field_name = True

# Initialize Detector
try:
    detector = VoiceDetector()
except Exception as e:
    logger.warning("Detector failed to initialize: %s", e)
    detector = None

MIME_TO_EXT = {
    "audio/mpeg": "mp3",
    "audio/mp3": "mp3",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/webm": "webm",
    "audio/ogg": "ogg",
    "audio/mp4": "m4a",
    "audio/x-m4a": "m4a",
    "audio/flac": "flac",
    "audio/opus": "opus",
}

EXT_TO_MIME = {
    "mp3": "audio/mpeg",
    "mpeg": "audio/mpeg",
    "wav": "audio/wav",
    "webm": "audio/webm",
    "ogg": "audio/ogg",
    "m4a": "audio/mp4",
    "mp4": "audio/mp4",
    "flac": "audio/flac",
    "opus": "audio/opus",
}


def _normalize_mime_type(value):
    if not value:
        return None
    return value.split(";", 1)[0].strip().lower()


def _extract_data_url(value):
    if not value or not value.strip().startswith("data:"):
        return value, None
    header, data = value.split(",", 1)
    mime_type = header.split(";", 1)[0].split(":", 1)[1]
    return data, mime_type


@app.get("/")
def health_check():
    return {"status": "ok", "app": "AI Deepfake Detector"}

@app.post("/detect")
async def detect_voice(submission: VoiceSubmission, api_key: str = Depends(get_api_key)):
    if not detector:
        raise HTTPException(status_code=500, detail="Voice Detector not initialized")
    
    try:
        # Extract data from Pydantic model
        audio_format = submission.audio_format
        b64_string = submission.audio_base64
        
        # Decode Base64 to bytes
        # Handle data:audio/mp3;base64,... prefix if present
        b64_string, data_url_mime = _extract_data_url(str(b64_string).strip())
        b64_string = b64_string.strip()
        if not b64_string:
            raise HTTPException(status_code=400, detail="Missing audio payload after parsing.")

        # Pad base64 if needed
        padding = len(b64_string) % 4
        if padding:
            b64_string += "=" * (4 - padding)

        try:
            content = base64.b64decode(b64_string, validate=True)
        except binascii.Error:
            raise HTTPException(status_code=400, detail="Invalid base64 audio data.")

        normalized_format = _normalize_mime_type(audio_format) if audio_format else None
        
        # If user explicitly sends "Base64" as format, treat it as unknown/default
        if normalized_format == "base64":
            normalized_format = None

        content_type = normalized_format
        if normalized_format and "/" not in normalized_format:
            content_type = EXT_TO_MIME.get(normalized_format)
        if not content_type and data_url_mime:
            content_type = _normalize_mime_type(data_url_mime)

        ext = None
        if content_type:
            ext = MIME_TO_EXT.get(content_type)
        elif normalized_format and "/" not in normalized_format:
            ext = normalized_format
        
        # Default to mp3 if extension is still unknown
        if not ext:
            ext = "mp3"

        filename = f"input_audio.{ext}"
        
        # Analyze
        result = detector.analyze_audio(content, filename=filename, content_type=content_type)
        
        classification = "AI-Generated" if result["is_ai"] else "Human"
        
        ai_prob = result["confidence"]
        display_confidence = ai_prob if result["is_ai"] else (1.0 - ai_prob)
        
        return {
            "classification": classification,
            "is_ai": result["is_ai"],
            "confidence_score": display_confidence,
            "explanation": result.get("explanation", "No explanation provided.")
        }
        
    except Exception as e:
        logger.error("Error processing file: %s", e)
        # Re-raise HTTP exceptions so they propagate correctly
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
