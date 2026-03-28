# 002 - Model Deployment and API

## Goal

Deploy the trained heart sound classification model as a REST API that the Lovable PWA can call. Prioritize simplicity and speed for hackathon scope.

## Architecture

```
Lovable PWA (browser)
  -> Records audio via MediaRecorder API
  -> Sends WAV/WebM audio blob to API
  -> Receives prediction JSON

API Server
  -> Receives audio upload
  -> Preprocesses (resample, filter, spectrogram)
  -> Runs ONNX model inference
  -> Returns prediction + confidence
```

## API Design

### POST /predict

**Request:**
- Content-Type: multipart/form-data
- Body: audio file (WAV or WebM, max 30 seconds, max 5MB)

**Response:**
```json
{
  "prediction": "healthy",
  "confidence": 0.92,
  "risk_level": "low",
  "processing_time_ms": 45,
  "disclaimer": "This is a screening tool. Please consult a healthcare professional for diagnosis."
}
```

**Error responses:**
```json
{
  "error": "audio_too_short",
  "message": "Recording must be at least 3 seconds long"
}
```

### GET /health

Health check endpoint for monitoring.

## Deployment Options

### Option A: Modal (recommended for hackathon)

[Modal](https://modal.com) - serverless Python, free tier, zero infrastructure.

```python
import modal

app = modal.App("beatbeat")
image = modal.Image.debian_slim().pip_install(
    "fastapi", "onnxruntime", "librosa", "numpy", "soundfile"
)

@app.function(image=image, gpu=None)  # CPU-only, model is tiny
@modal.web_endpoint(method="POST")
def predict(audio: bytes):
    # preprocess + inference
    ...
```

Pros:
- Zero infrastructure setup
- Free tier sufficient for hackathon
- Auto-scales to zero
- HTTPS out of the box

### Option B: Google Cloud Run

Containerized FastAPI app. More control, slightly more setup.

```dockerfile
FROM python:3.11-slim
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8080"]
```

### Option C: Replicate

Package model as a Cog container, get hosted API automatically. Good for ML models but more opinionated.

### Option D: HuggingFace Spaces (Gradio)

Quick demo-able but less suitable as a pure API backend.

**Recommendation**: Option A (Modal) for speed. Fallback to Option B (Cloud Run) if Modal has limitations.

## Model Format

Export trained PyTorch model to **ONNX** for inference:

```python
torch.onnx.export(
    model,
    dummy_input,      # (1, 1, 64, 156) mel spectrogram
    "model.onnx",
    input_names=["audio_features"],
    output_names=["prediction"],
    dynamic_axes={"audio_features": {0: "batch_size"}}
)
```

ONNX Runtime inference is 2-5x faster than PyTorch on CPU and has no CUDA dependency.

## Audio Processing on Server

The API must handle browser-recorded audio:

1. **Accept WebM/Opus** (Chrome default from MediaRecorder) and WAV
2. **Convert to WAV** using ffmpeg or pydub if needed
3. **Resample to 2kHz** (browser records at 44.1kHz or 48kHz typically)
4. **Apply preprocessing pipeline** from spec 001

```python
import librosa
import soundfile as sf

def preprocess_upload(audio_bytes: bytes) -> np.ndarray:
    # Load and resample
    y, sr = librosa.load(io.BytesIO(audio_bytes), sr=2000, mono=True)

    # Bandpass filter 25-400 Hz
    y = bandpass_filter(y, 25, 400, sr)

    # Normalize
    y = y / np.max(np.abs(y))

    # Compute mel spectrogram
    mel = librosa.feature.melspectrogram(
        y=y, sr=2000, n_mels=64, n_fft=256,
        hop_length=64, fmin=25, fmax=400
    )
    log_mel = librosa.power_to_db(mel, ref=np.max)

    return log_mel
```

## CORS Configuration

The PWA runs on a different domain than the API. Configure CORS:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://*.lovable.app", "http://localhost:*"],
    allow_methods=["POST"],
    allow_headers=["*"],
)
```

## Performance Targets

| Metric | Target |
|--------|--------|
| API response time (end-to-end) | < 500ms |
| Model inference only | < 50ms |
| Audio preprocessing | < 200ms |
| Cold start (serverless) | < 5 seconds |
| Max audio upload size | 5 MB |

## Security Considerations

- Rate limiting: max 10 requests per IP per minute
- File validation: reject non-audio files, enforce size limits
- No PII stored: audio is processed and discarded, not saved
- HTTPS only
- Medical disclaimer on every response

## Project Structure (API)

```
api/
  main.py              # FastAPI app + /predict endpoint
  preprocess.py         # Audio preprocessing (shared with training)
  model.py              # ONNX model loading + inference
  config.py             # Settings (CORS origins, limits, etc.)
  model.onnx            # Exported model artifact
  requirements.txt
  Dockerfile            # For Cloud Run fallback
  modal_app.py          # Modal deployment alternative
```

## PWA Integration Notes (for Lovable)

The Lovable PWA needs to:

1. **Record audio**: Use `MediaRecorder` API with `audio/webm` or `audio/wav`
2. **Minimum duration**: Enforce 3-second minimum recording
3. **Upload**: POST the audio blob to the API endpoint
4. **Display results**: Show prediction, confidence, risk level, and disclaimer
5. **Offline handling**: Show clear message when API is unreachable

```typescript
// Example client-side call
const formData = new FormData();
formData.append('audio', audioBlob, 'recording.webm');

const response = await fetch('https://beatbeat-api.modal.run/predict', {
  method: 'POST',
  body: formData,
});
const result = await response.json();
```
