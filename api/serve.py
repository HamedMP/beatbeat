import io
import time

import modal
import numpy as np

app = modal.App("beatbeat")

image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("libsndfile1")
    .pip_install("tensorflow", "soundfile", "fastapi[standard]")
)

volume = modal.Volume.from_local_dir(
    "ml/output", remote_path="/model"
)

SAMPLE_RATE = 2000
TARGET_SAMPLES = 40000
STFT_FRAME_LENGTH = 80
STFT_FRAME_STEP = 40


@app.cls(image=image, volumes={"/model": volume}, cpu=1)
class Predictor:
    @modal.enter()
    def load_model(self):
        import tensorflow as tf
        self.tf = tf
        self.model = tf.keras.models.load_model("/model/best_model.keras")

    def preprocess(self, audio_bytes: bytes) -> np.ndarray:
        import soundfile as sf

        data, sr = sf.read(io.BytesIO(audio_bytes))
        if len(data.shape) > 1:
            data = data[:, 0]

        if sr != SAMPLE_RATE:
            import tensorflow as tf
            ratio = SAMPLE_RATE / sr
            new_length = int(len(data) * ratio)
            data = np.interp(
                np.linspace(0, len(data), new_length),
                np.arange(len(data)),
                data,
            )

        wav = data.astype(np.float32)
        if len(wav) > TARGET_SAMPLES:
            wav = wav[:TARGET_SAMPLES]
        else:
            wav = np.pad(wav, (0, TARGET_SAMPLES - len(wav)))

        spectrogram = self.tf.signal.stft(
            wav,
            frame_length=STFT_FRAME_LENGTH,
            frame_step=STFT_FRAME_STEP,
        )
        spectrogram = self.tf.abs(spectrogram)
        spectrogram = self.tf.expand_dims(spectrogram, axis=-1)
        return spectrogram.numpy()

    @modal.web_endpoint(method="POST")
    async def predict(self, request: modal.web_endpoint.Request):
        from fastapi import Response

        form = await request.form()
        audio_file = form.get("audio")
        if audio_file is None:
            return {"error": "missing_audio", "message": "No audio file provided"}

        audio_bytes = await audio_file.read()
        if len(audio_bytes) > 5 * 1024 * 1024:
            return {"error": "file_too_large", "message": "Max 5MB"}

        t0 = time.time()
        spectrogram = self.preprocess(audio_bytes)
        batch = np.expand_dims(spectrogram, axis=0)
        prediction = self.model.predict(batch, verbose=0)
        elapsed_ms = (time.time() - t0) * 1000

        confidence = float(prediction[0][0])
        label, risk = classify(confidence)

        return {
            "prediction": label,
            "confidence": round(confidence if label == "unhealthy" else 1 - confidence, 3),
            "risk_level": risk,
            "processing_time_ms": round(elapsed_ms),
            "disclaimer": "This is a screening tool. Please consult a healthcare professional for diagnosis.",
        }

    @modal.web_endpoint(method="GET")
    def health(self):
        return {"status": "ok", "model": "heartbeat_cnn"}


# TODO: Implement classification logic
# This is the threshold decision - it determines when the model flags a
# recording as "unhealthy" and what risk levels to assign.
#
# `confidence` is the model's sigmoid output (0.0 = healthy, 1.0 = unhealthy).
#
# Return a tuple of (label, risk_level) where:
#   label: "healthy" or "unhealthy"
#   risk_level: "low", "moderate", or "high"
def classify(confidence: float) -> tuple[str, str]:
    pass
