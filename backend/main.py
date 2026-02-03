from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
import base64
import binascii
import logging
import uvicorn
from backend.voice_analysis import VoiceDetector

app = FastAPI(title="AI Deepfake Detector")
logger = logging.getLogger(__name__)

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
async def detect_voice(request: dict = Body(...)):
    if not detector:
        raise HTTPException(status_code=500, detail="Voice Detector not initialized")
    
    try:
        # extraction logic
        audio_format = request.get("audio_format") or request.get("audioFormat") or request.get("Audio Format")
        
        # Find the base64 field dynamically
        b64_string = None
        for key, value in request.items():
            # Look for keys containing 'base64' (case insensitive) or exactly 'audio_base64'
            if "base64" in key.lower() or key == "audio_base64":
                b64_string = value
                break
        
        if not b64_string:
             # Fallback: check for 'file' or just 'audio'
             b64_string = request.get("audio") or request.get("file")
             
        if not b64_string:
            raise HTTPException(status_code=400, detail=f"Missing audio data. keys received: {list(request.keys())}")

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

        filename = f"input_audio.{ext}" if ext else "input_audio"
        
        # Analyze
        # Filename argument is mostly for logging now since we don't have a real filename
        result = detector.analyze_audio(content, filename=filename, content_type=content_type)
        
        # Format the response exactly as requested
        # Undetectable AI returns 'confidence' as 0.0-1.0. 
        # User complained about 0%. If undetectable returns 0.95 (AI), we show that.
        # If it returns "Human", the score might be low (0.05).
        # We need to ensure we pass the raw score.
        
        classification = "AI-Generated" if result["is_ai"] else "Human"
        
        # Fix Score: result['confidence'] is "AI Probability" (0.0 to 1.0)
        # If classification is Human, Confidence in that verdict is (1.0 - AI_Prob)
        ai_prob = result["confidence"]
        display_confidence = ai_prob if result["is_ai"] else (1.0 - ai_prob)
        
        return {
            "classification": classification,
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
