import os
import sys
import subprocess
import tempfile
import numpy as np
import tensorflow as tf
from preprocess import load_wav, pad_or_truncate, compute_spectrogram, TARGET_SAMPLES, STFT_FRAME_STEP
from conditions import analyze_conditions

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")
MODEL_PATH = os.path.join(OUTPUT_DIR, "best_model.keras")


def convert_to_wav(input_path: str) -> str:
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp.close()
    subprocess.run(
        ["ffmpeg", "-y", "-i", input_path, "-ar", "2000", "-ac", "1", "-sample_fmt", "s16", tmp.name],
        capture_output=True, check=True,
    )
    return tmp.name


def predict_file(audio_path: str, model=None):
    if model is None:
        model = tf.keras.models.load_model(MODEL_PATH)

    ext = os.path.splitext(audio_path)[1].lower()
    if ext != ".wav":
        print(f"Converting {ext} to WAV (2kHz mono)...")
        wav_path = convert_to_wav(audio_path)
    else:
        wav_path = audio_path

    wav = load_wav(wav_path)
    duration = len(wav) / 2000
    print(f"Audio duration: {duration:.1f}s ({len(wav)} samples)")

    # Sliding window over the full recording
    window_size = TARGET_SAMPLES
    stride = window_size // 2  # 50% overlap
    predictions = []

    if len(wav) <= window_size:
        padded = pad_or_truncate(wav)
        spec = compute_spectrogram(padded)
        spec = tf.expand_dims(spec, axis=0)
        pred = model.predict(spec, verbose=0)[0][0]
        predictions.append(pred)
    else:
        start = 0
        while start + window_size <= len(wav):
            chunk = wav[start:start + window_size]
            spec = compute_spectrogram(chunk)
            spec = tf.expand_dims(spec, axis=0)
            pred = model.predict(spec, verbose=0)[0][0]
            predictions.append(pred)
            start += stride

        # Also process the last window if there's remaining audio
        if start < len(wav):
            chunk = pad_or_truncate(wav[-window_size:])
            spec = compute_spectrogram(chunk)
            spec = tf.expand_dims(spec, axis=0)
            pred = model.predict(spec, verbose=0)[0][0]
            predictions.append(pred)

    avg_pred = np.mean(predictions)

    # Map score to 5-tier labels
    if avg_pred > 0.80:
        label = "Normal"
        risk = "low"
    elif avg_pred > 0.65:
        label = "Likely Normal"
        risk = "low"
    elif avg_pred > 0.40:
        label = "Inconclusive"
        risk = "medium"
    elif avg_pred > 0.20:
        label = "Possible Abnormality"
        risk = "elevated"
    else:
        label = "Abnormal"
        risk = "high"

    # Condition analysis only when abnormality detected
    conditions = []
    if avg_pred <= 0.65:
        wav_np = wav.numpy() if hasattr(wav, "numpy") else np.array(wav)
        conditions = analyze_conditions(wav_np)

    print(f"\n{'='*55}")
    print(f"  Result:      {label.upper()}")
    print(f"  Confidence:  {avg_pred:.1%} healthy")
    print(f"  Risk level:  {risk}")
    print(f"  Windows:     {len(predictions)}")
    print(f"  Per-window:  {[f'{p:.2f}' for p in predictions]}")

    if conditions:
        print(f"\n  Detected conditions:")
        for c in conditions:
            bar = int(c['confidence'] * 10)
            print(f"    {'*' * bar}{'.' * (10-bar)} {c['confidence']:.0%}  {c['condition']} ({c['severity']})")
            print(f"      {c['description']}")
    else:
        print(f"\n  No specific conditions detected.")

    print(f"\n{'='*55}")
    print(f"  This is a screening tool only.")
    print(f"  Please consult a healthcare professional.")
    print(f"{'='*55}")

    if ext != ".wav":
        os.unlink(wav_path)

    return {
        "prediction": label,
        "confidence": float(avg_pred),
        "risk_level": risk,
        "conditions": conditions,
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: python predict.py <audio_file>")
        print(f"  Supports: .wav, .m4a, .mp3, .ogg, .webm (requires ffmpeg)")
        sys.exit(1)

    predict_file(sys.argv[1])
