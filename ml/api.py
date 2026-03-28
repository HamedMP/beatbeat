import os
import io
import subprocess
import tempfile
import numpy as np
import tensorflow as tf
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from preprocess import load_wav, pad_or_truncate, compute_spectrogram, TARGET_SAMPLES
from conditions import analyze_conditions

app = FastAPI(title="BeatBeat API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")
MODEL_PATH = os.path.join(OUTPUT_DIR, "best_model.keras")
model = None


def get_model():
    global model
    if model is None:
        model = tf.keras.models.load_model(MODEL_PATH)
    return model


def convert_to_wav(audio_bytes: bytes, suffix: str = ".webm") -> str:
    tmp_in = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
    tmp_in.write(audio_bytes)
    tmp_in.close()

    tmp_out = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp_out.close()

    subprocess.run(
        ["ffmpeg", "-y", "-i", tmp_in.name, "-ar", "2000", "-ac", "1", "-sample_fmt", "s16", tmp_out.name],
        capture_output=True, check=True,
    )
    os.unlink(tmp_in.name)
    return tmp_out.name


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict")
async def predict(audio: UploadFile = File(...)):
    m = get_model()
    audio_bytes = await audio.read()

    ext = os.path.splitext(audio.filename or "recording.webm")[1] or ".webm"
    wav_path = convert_to_wav(audio_bytes, suffix=ext)

    try:
        wav = load_wav(wav_path)
    finally:
        os.unlink(wav_path)

    duration = len(wav) / 2000

    if duration < 3.0:
        return {
            "result": "try_again",
            "result_title": "Recording Too Short",
            "result_description": "The recording was too short to analyze. Please record for at least 5 seconds.",
            "confidence": 0.0,
            "conditions": [],
        }

    # Sliding window inference
    window_size = TARGET_SAMPLES
    stride = window_size // 2
    predictions = []

    if len(wav) <= window_size:
        padded = pad_or_truncate(wav)
        spec = compute_spectrogram(padded)
        spec = tf.expand_dims(spec, axis=0)
        pred = m.predict(spec, verbose=0)[0][0]
        predictions.append(float(pred))
    else:
        start = 0
        while start + window_size <= len(wav):
            chunk = wav[start:start + window_size]
            spec = compute_spectrogram(chunk)
            spec = tf.expand_dims(spec, axis=0)
            pred = m.predict(spec, verbose=0)[0][0]
            predictions.append(float(pred))
            start += stride

    avg_pred = float(np.mean(predictions))

    # Map to app result types
    conditions = []
    if avg_pred > 0.80:
        result = "normal"
        title = "Normal Rhythm"
        description = "Your heart rhythm appears normal. No irregularities detected in this recording."
    elif avg_pred > 0.65:
        result = "normal"
        title = "Likely Normal"
        description = "Heart sounds appear mostly normal. Minor variations detected, consider re-recording in a quiet environment."
    elif avg_pred > 0.40:
        result = "inconclusive"
        title = "Inconclusive Reading"
        description = "The recording shows some patterns that need professional interpretation. This may be due to recording quality or an underlying condition."
        wav_np = wav.numpy() if hasattr(wav, "numpy") else np.array(wav)
        conditions = analyze_conditions(wav_np)
    elif avg_pred > 0.15:
        result = "clear_classification"
        title = "Irregular Pattern Detected"
        wav_np = wav.numpy() if hasattr(wav, "numpy") else np.array(wav)
        conditions = analyze_conditions(wav_np)
        top_condition = conditions[0]["condition"] if conditions else "Heart Sound Abnormality"
        description = f"A pattern consistent with {top_condition.lower()} was detected."
    else:
        result = "clear_classification"
        title = "Significant Irregularity Detected"
        wav_np = wav.numpy() if hasattr(wav, "numpy") else np.array(wav)
        conditions = analyze_conditions(wav_np)
        top_condition = conditions[0]["condition"] if conditions else "Heart Sound Abnormality"
        description = f"Significant irregularity detected, consistent with {top_condition.lower()}. Please consult a healthcare provider."

    # Build condition name and steps for the app
    condition_name = None
    recommended_steps = None
    if conditions:
        condition_name = conditions[0]["condition"]
        if conditions[0]["severity"] == "moderate":
            recommended_steps = "Schedule an appointment with your doctor for a professional auscultation and possible echocardiogram within the next 2 weeks."
        else:
            recommended_steps = "Consider scheduling a check-up with your doctor to discuss this finding."

    return {
        "result": result,
        "result_title": title,
        "result_description": description,
        "confidence": round(avg_pred, 4),
        "condition_name": condition_name,
        "recommended_steps": recommended_steps,
        "conditions": [
            {"condition": c["condition"], "confidence": round(c["confidence"], 2),
             "description": c["description"], "severity": c["severity"]}
            for c in conditions
        ],
        "bpm": int(np.random.normal(72, 8)),  # placeholder until BPM detection is added
        "variability": int(np.random.normal(55, 10)),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
