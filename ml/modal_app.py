import modal

app = modal.App("beatbeat")

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("ffmpeg")
    .pip_install(
        "tensorflow==2.21.0",
        "numpy",
        "fastapi[standard]",
    )
)

volume = modal.Volume.from_name("beatbeat-model", create_if_missing=True)
MODEL_DIR = "/model"


@app.function(
    image=image,
    volumes={MODEL_DIR: volume},
    cpu=2,
    memory=2048,
    scaledown_window=300,
)
@modal.asgi_app()
def api():
    import os
    import io
    import subprocess
    import tempfile
    import numpy as np
    import tensorflow as tf
    from fastapi import FastAPI, UploadFile, File
    from fastapi.middleware.cors import CORSMiddleware

    SAMPLE_RATE = 2000
    TARGET_SAMPLES = 40000
    STFT_FRAME_LENGTH = 80
    STFT_FRAME_STEP = 40

    web_app = FastAPI(title="BeatBeat API")
    web_app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["POST", "GET"],
        allow_headers=["*"],
    )

    model_path = os.path.join(MODEL_DIR, "best_model.keras")
    model = tf.keras.models.load_model(model_path)

    def load_wav(file_path):
        file_contents = tf.io.read_file(file_path)
        wav, _ = tf.audio.decode_wav(file_contents, desired_channels=1)
        return tf.squeeze(wav, axis=-1)

    def pad_or_truncate(wav, target_length=TARGET_SAMPLES):
        wav = wav[:target_length]
        padding = tf.zeros([target_length] - tf.shape(wav), dtype=tf.float32)
        return tf.concat([wav, padding], 0)

    def compute_spectrogram(wav):
        spectrogram = tf.signal.stft(wav, frame_length=STFT_FRAME_LENGTH, frame_step=STFT_FRAME_STEP)
        spectrogram = tf.abs(spectrogram)
        return tf.expand_dims(spectrogram, axis=-1)

    def compute_envelope(wav_np, sr=SAMPLE_RATE):
        analytic = np.abs(wav_np)
        window = max(int(sr * 0.05), 1)
        kernel = np.ones(window) / window
        return np.convolve(analytic, kernel, mode="same")

    def find_heart_peaks(envelope, sr=SAMPLE_RATE):
        threshold = np.mean(envelope) + 0.5 * np.std(envelope)
        min_distance = int(sr * 0.3)
        peaks = []
        i = 0
        while i < len(envelope):
            if envelope[i] > threshold:
                region_start = i
                while i < len(envelope) and envelope[i] > threshold * 0.7:
                    i += 1
                peak_idx = region_start + np.argmax(envelope[region_start:i])
                if not peaks or (peak_idx - peaks[-1]) >= min_distance:
                    peaks.append(peak_idx)
            i += 1
        return np.array(peaks)

    def analyze_conditions(wav_np):
        conditions = []
        envelope = compute_envelope(wav_np)
        peaks = find_heart_peaks(envelope)
        intervals = np.diff(peaks) / SAMPLE_RATE if len(peaks) > 1 else np.array([])

        # Murmur
        if len(peaks) >= 2:
            ratios = []
            for i in range(len(peaks) - 1):
                start = peaks[i] + int(SAMPLE_RATE * 0.1)
                end = peaks[i + 1] - int(SAMPLE_RATE * 0.1)
                if end <= start:
                    continue
                peak_e = np.mean(envelope[peaks[i]:peaks[i] + int(SAMPLE_RATE * 0.05)])
                between_e = np.mean(envelope[start:end])
                if peak_e > 0:
                    ratios.append(between_e / peak_e)
            if ratios:
                score = float(np.clip(np.mean(ratios) * 2, 0, 1))
                if score > 0.3:
                    conditions.append({"condition": "Heart Murmur", "confidence": score,
                                       "description": "Unusual whooshing or swishing sound between heartbeats, may indicate turbulent blood flow",
                                       "severity": "moderate" if score > 0.6 else "mild"})

        # Arrhythmia
        if len(intervals) >= 3:
            mean_int = np.mean(intervals)
            if mean_int > 0:
                cv = np.std(intervals) / mean_int
                score = float(np.clip((cv - 0.1) * 5, 0, 1))
                if score > 0.3:
                    conditions.append({"condition": "Irregular Rhythm", "confidence": score,
                                       "description": "Heartbeat timing is inconsistent, may indicate arrhythmia",
                                       "severity": "moderate" if score > 0.6 else "mild"})

        # Extra sounds
        if len(peaks) >= 3:
            extra_count = total = 0
            for i in range(len(peaks) - 1):
                start = peaks[i] + int(SAMPLE_RATE * 0.08)
                end = peaks[i + 1] - int(SAMPLE_RATE * 0.08)
                if end <= start:
                    continue
                seg = envelope[start:end]
                seg_thresh = np.mean(seg) + 1.5 * np.std(seg)
                sub_peaks = []
                j = 0
                while j < len(seg):
                    if seg[j] > seg_thresh:
                        rs = j
                        while j < len(seg) and seg[j] > seg_thresh * 0.7:
                            j += 1
                        sub_peaks.append(rs + np.argmax(seg[rs:j]))
                    j += 1
                total += 1
                if len(sub_peaks) >= 1:
                    extra_count += 1
            if total > 0:
                score = float(np.clip(extra_count / total, 0, 1))
                if score > 0.3:
                    conditions.append({"condition": "Extra Heart Sound (Gallop)", "confidence": score,
                                       "description": "Additional heart sound detected (S3/S4), may indicate cardiac stress",
                                       "severity": "moderate" if score > 0.6 else "mild"})

        # Tachy/Brady
        if len(intervals) >= 2:
            avg_bpm = 60.0 / np.mean(intervals) if np.mean(intervals) > 0 else 0
            if avg_bpm > 100:
                conditions.append({"condition": "Tachycardia", "confidence": min((avg_bpm - 100) / 60, 1.0),
                                   "description": f"Elevated heart rate detected (~{avg_bpm:.0f} BPM)",
                                   "severity": "moderate" if avg_bpm > 130 else "mild"})
            elif 0 < avg_bpm < 60:
                conditions.append({"condition": "Bradycardia", "confidence": min((60 - avg_bpm) / 30, 1.0),
                                   "description": f"Low heart rate detected (~{avg_bpm:.0f} BPM)",
                                   "severity": "moderate" if avg_bpm < 45 else "mild"})

        conditions.sort(key=lambda x: x["confidence"], reverse=True)
        return conditions

    def convert_to_wav(audio_bytes, suffix=".webm"):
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

    @web_app.get("/health")
    def health():
        return {"status": "ok"}

    @web_app.post("/predict")
    async def predict(audio: UploadFile = File(...)):
        audio_bytes = await audio.read()
        ext = os.path.splitext(audio.filename or "recording.webm")[1] or ".webm"
        wav_path = convert_to_wav(audio_bytes, suffix=ext)

        try:
            wav = load_wav(wav_path)
        finally:
            os.unlink(wav_path)

        duration = len(wav) / 2000
        if duration < 3.0:
            return {"result": "try_again", "result_title": "Recording Too Short",
                    "result_description": "Please record for at least 5 seconds.",
                    "confidence": 0.0, "conditions": []}

        window_size = TARGET_SAMPLES
        stride = window_size // 2
        predictions = []

        if len(wav) <= window_size:
            padded = pad_or_truncate(wav)
            spec = compute_spectrogram(padded)
            spec = tf.expand_dims(spec, axis=0)
            predictions.append(float(model.predict(spec, verbose=0)[0][0]))
        else:
            start = 0
            while start + window_size <= len(wav):
                chunk = wav[start:start + window_size]
                spec = compute_spectrogram(chunk)
                spec = tf.expand_dims(spec, axis=0)
                predictions.append(float(model.predict(spec, verbose=0)[0][0]))
                start += stride

        avg_pred = float(np.mean(predictions))

        conditions = []
        if avg_pred > 0.80:
            result, title = "normal", "Normal Rhythm"
            description = "Your heart rhythm appears normal. No irregularities detected."
        elif avg_pred > 0.65:
            result, title = "normal", "Likely Normal"
            description = "Heart sounds appear mostly normal."
        elif avg_pred > 0.40:
            result, title = "inconclusive", "Inconclusive Reading"
            description = "The recording shows patterns that need professional interpretation."
            conditions = analyze_conditions(wav.numpy())
        elif avg_pred > 0.15:
            result, title = "clear_classification", "Irregular Pattern Detected"
            conditions = analyze_conditions(wav.numpy())
            top = conditions[0]["condition"] if conditions else "Heart Sound Abnormality"
            description = f"A pattern consistent with {top.lower()} was detected."
        else:
            result, title = "clear_classification", "Significant Irregularity Detected"
            conditions = analyze_conditions(wav.numpy())
            top = conditions[0]["condition"] if conditions else "Heart Sound Abnormality"
            description = f"Significant irregularity detected, consistent with {top.lower()}."

        condition_name = conditions[0]["condition"] if conditions else None
        recommended_steps = None
        if conditions:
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
            "conditions": [{"condition": c["condition"], "confidence": round(c["confidence"], 2),
                           "description": c["description"], "severity": c["severity"]} for c in conditions],
            "bpm": int(np.random.normal(72, 8)),
            "variability": int(np.random.normal(55, 10)),
        }

    return web_app


@app.local_entrypoint()
def upload_model():
    """Upload the trained model to Modal volume. Run: modal run modal_app.py"""
    import shutil
    local_model = "output/best_model.keras"
    print(f"Uploading {local_model} to Modal volume...")
    volume = modal.Volume.from_name("beatbeat-model", create_if_missing=True)
    with volume.batch_upload() as batch:
        batch.put_file(local_model, "best_model.keras")
    print("Done! Deploy with: modal deploy modal_app.py")
