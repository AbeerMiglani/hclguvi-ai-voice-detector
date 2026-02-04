import { useEffect, useRef, useState } from "react"
import { Mic, Upload, AlertTriangle, CheckCircle, Loader, Zap } from "lucide-react"

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000"

export function VoiceScanner() {
  const [isRecording, setIsRecording] = useState(false)
  const [audioUrl, setAudioUrl] = useState(null)
  const [audioBlob, setAudioBlob] = useState(null)
  const [file, setFile] = useState(null)
  const [audioMimeType, setAudioMimeType] = useState("")
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const mediaRecorderRef = useRef(null)
  const chunksRef = useRef([])

  useEffect(() => {
    return () => {
      if (audioUrl) {
        URL.revokeObjectURL(audioUrl)
      }
    }
  }, [audioUrl])

  // --- Recording Logic ---
  const startRecording = async () => {
    try {
      if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
        setError("Recording is not supported in this browser.")
        return
      }

      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const preferredMimeTypes = [
        "audio/webm;codecs=opus",
        "audio/webm",
        "audio/ogg;codecs=opus",
        "audio/ogg",
        "audio/mp4",
      ]
      const supportedMimeType = MediaRecorder.isTypeSupported
        ? preferredMimeTypes.find((type) => MediaRecorder.isTypeSupported(type))
        : null
      const recorderOptions = supportedMimeType ? { mimeType: supportedMimeType } : undefined
      mediaRecorderRef.current = new MediaRecorder(stream, recorderOptions)
      chunksRef.current = []

      mediaRecorderRef.current.ondataavailable = (e) => {
        if (e.data.size > 0) {
          chunksRef.current.push(e.data)
        }
      }

      mediaRecorderRef.current.onstop = () => {
        if (!chunksRef.current || chunksRef.current.length === 0) {
          console.error("No audio chunks available.")
          return
        }
        const effectiveMimeType = mediaRecorderRef.current?.mimeType || supportedMimeType || "audio/webm"
        const blob = new Blob(chunksRef.current, { type: effectiveMimeType })
        const url = URL.createObjectURL(blob)
        setAudioBlob(blob)
        setAudioUrl(url)
        setFile(null) // Clear file if recording
        setAudioMimeType(blob.type || effectiveMimeType)
        setResult(null)
      }

      mediaRecorderRef.current.start()
      setIsRecording(true)
      setError(null)
    } catch (err) {
      console.error(err)
      setError("Microphone access denied or not supported.")
    }
  }

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      // Small delay to ensure last chunk is captured
      setTimeout(() => {
        if (mediaRecorderRef.current.state === "recording") {
          mediaRecorderRef.current.stop()
          setIsRecording(false)
          // Stop all tracks
          if (mediaRecorderRef.current.stream) {
            mediaRecorderRef.current.stream.getTracks().forEach(track => track.stop())
          }
        }
      }, 500)
    }
  }

  // --- File Upload Logic ---
  const handleFileUpload = (e) => {
    const selectedFile = e.target.files[0]
    if (selectedFile) {
      setFile(selectedFile)
      setAudioBlob(null) // Clear recording if file selected
      setAudioUrl(URL.createObjectURL(selectedFile))
      setAudioMimeType(selectedFile.type || "")
      setResult(null)
      setError(null)
    }
  }

  // --- Helper ---
  const blobToBase64 = (blob) => {
    return new Promise((resolve, reject) => {
      const reader = new FileReader()
      reader.onloadend = () => resolve(reader.result)
      reader.onerror = reject
      reader.readAsDataURL(blob)
    })
  }

  // --- Analysis Logic ---
  const handleAnalyze = async () => {
    if (!audioBlob && !file) return

    setIsAnalyzing(true)
    setError(null)
    setResult(null)

    try {
      let b64 = ""
      if (file) {
        b64 = await blobToBase64(file)
      } else if (audioBlob) {
        b64 = await blobToBase64(audioBlob)
      }

      const extension = file?.name?.includes(".") ? file.name.split(".").pop() : ""
      const audioFormat = (audioMimeType || extension || "").trim()

      const response = await fetch(`${API_BASE}/detect`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "x-api-key": "test-secret-key", // Use the dev key
        },
        body: JSON.stringify({
          language: "en", // Default language
          audio_base64: b64,
          audio_format: audioFormat,
        }),
      })

      const data = await response.json().catch(() => null)
      if (!response.ok) {
        const detail = data?.detail || "Analysis failed. Ensure backend is running."
        throw new Error(detail)
      }

      setResult(data)
    } catch (err) {
      console.error(err)
      setError(err?.message || "Analysis failed.")
    } finally {
      setIsAnalyzing(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Input Section */}
      <div className="grid md:grid-cols-2 gap-4">
        {/* Record Card */}
        <div className={`p-6 rounded-xl border-2 border-dashed flex flex-col items-center justify-center gap-4 transition-colors ${isRecording ? "border-red-500 bg-red-500/5" : "border-border bg-card"}`}>
          <div className={`p-4 rounded-full ${isRecording ? "bg-red-500 animate-pulse" : "bg-primary/20"}`}>
            <Mic className={`h-8 w-8 ${isRecording ? "text-white" : "text-primary"}`} />
          </div>
          <div className="text-center">
            <h3 className="font-semibold">Record Voice</h3>
            <p className="text-xs text-muted-foreground">Speak clearly for 10-30 seconds</p>
          </div>
          {!isRecording ? (
            <button
              onClick={startRecording}
              className="px-6 py-2 rounded-full bg-primary text-primary-foreground font-bold hover:bg-primary/90"
            >
              Start Recording
            </button>
          ) : (
            <button
              onClick={stopRecording}
              className="px-6 py-2 rounded-full bg-red-500 text-white font-bold hover:bg-red-600"
            >
              Stop Recording
            </button>
          )}
        </div>

        {/* Upload Card */}
        <div className="p-6 rounded-xl border-2 border-dashed border-border bg-card flex flex-col items-center justify-center gap-4">
          <div className="p-4 rounded-full bg-muted">
            <Upload className="h-8 w-8 text-muted-foreground" />
          </div>
          <div className="text-center">
            <h3 className="font-semibold">Upload Audio</h3>
            <p className="text-xs text-muted-foreground">MP3, WAV, M4A up to 10MB</p>
          </div>
          <input
            type="file"
            accept="audio/*"
            onChange={handleFileUpload}
            className="hidden"
            id="audio-upload"
          />
          <label
            htmlFor="audio-upload"
            className="px-6 py-2 rounded-full border border-primary text-primary font-bold hover:bg-primary/10 cursor-pointer"
          >
            Select File
          </label>
        </div>
      </div>

      {/* Preview & Action Section */}
      {(audioUrl || file) && (
        <div className="p-4 rounded-lg bg-card border border-border flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-primary/20 rounded-lg">
              <Mic className="h-6 w-6 text-primary" />
            </div>
            <div>
              <p className="text-sm font-bold">{file ? file.name : "Recorded Audio"}</p>
              <p className="text-xs text-muted-foreground">Ready for analysis</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <audio src={audioUrl} controls className="h-8 w-32 md:w-48" />
            <button
              onClick={handleAnalyze}
              disabled={isAnalyzing}
              className="px-6 py-2 rounded-lg bg-primary text-primary-foreground font-bold hover:bg-primary/90 disabled:opacity-50 flex items-center gap-2"
            >
              {isAnalyzing ? (
                <>
                  <Loader className="h-4 w-4 animate-spin" /> Analyzing...
                </>
              ) : (
                <>
                  <Zap className="h-4 w-4" /> Analyze
                </>
              )}
            </button>
          </div>
        </div>
      )}

      {/* Error Message */}
      {error && (
        <div className="p-4 rounded-lg bg-red-500/10 border border-red-500/50 flex items-center gap-3 text-red-500">
          <AlertTriangle className="h-5 w-5" />
          <p className="text-sm">{error}</p>
        </div>
      )}

      {/* Results Section */}
      {result && (
        <div className={`p-6 rounded-xl border-l-4 ${result.classification === "AI-Generated" ? "bg-red-500/10 border-red-500" : "bg-green-500/10 border-green-500"}`}>
          <div className="flex items-start gap-4">
            <div className={`p-3 rounded-full ${result.classification === "AI-Generated" ? "bg-red-500/20 text-red-500" : "bg-green-500/20 text-green-500"}`}>
              {result.classification === "AI-Generated" ? <AlertTriangle className="h-8 w-8" /> : <CheckCircle className="h-8 w-8" />}
            </div>
            <div>
              <h3 className={`text-xl font-bold ${result.classification === "AI-Generated" ? "text-red-500" : "text-green-500"}`}>
                {result.classification === "AI-Generated" ? "AI-GENERATED VOICE DETECTED" : "HUMAN VOICE DETECTED"}
              </h3>
              <p className="text-sm text-foreground/80 mt-1">
                Confidence Score: <span className="font-mono font-bold">{(result.confidence_score * 100).toFixed(1)}%</span>
              </p>

              {/* Gemini Explanation */}
              {result.explanation && (
                <div className="mt-4 p-4 bg-background/80 rounded-lg border border-border">
                  <div className="flex items-center gap-2 mb-2">
                    <Zap className="h-4 w-4 text-yellow-500" />
                    <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">Gemini Analysis</span>
                  </div>
                  <p className="text-sm italic text-foreground/90">"{result.explanation}"</p>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
