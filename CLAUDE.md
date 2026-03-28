# BeatBeat - Heart Sound Disease Detection

Hackathon project (DeepMind x Lovable, March 2026) - PWA that records heartbeats via smartphone microphone and detects heart diseases using ML.

## Architecture

- **Frontend**: Lovable-built PWA (React) - handles audio recording, UI, results display
- **ML Backend**: Python (PyTorch/TensorFlow) - heart sound classification model
- **API**: Model served as REST API the PWA calls with recorded audio
- **Dataset**: PhysioNet 2016 Challenge heart sound database (3,240 train / 303 val, 2kHz mono WAV, binary: healthy/unhealthy)

## Model Strategy

Dual approach - build both, use CNN for live API, PaliGemma for pitch/showcase:

1. **Lightweight CNN** (primary API model) - ~30K params, <5ms inference, ONNX export
2. **PaliGemma 2 3B** (fine-tuned via QLoRA) - spectrogram-as-image classification, DeepMind hackathon narrative

## Tech Stack

- Python 3.11+ for ML pipeline
- TensorFlow / Keras for model training (DeepMind ecosystem)
- KerasHub for PaliGemma fine-tuning
- TFLite or SavedModel for inference in production
- FastAPI / Modal for model serving
- Audio: 16-bit PCM WAV, 2000 Hz sample rate

## Data

- `data/heart_sound/train/healthy/` - 2,575 healthy heart recordings
- `data/heart_sound/train/unhealthy/` - 665 unhealthy heart recordings
- `data/heart_sound/val/healthy/` - 151 healthy validation samples
- `data/heart_sound/val/unhealthy/` - 152 unhealthy validation samples

## Conventions

- Specs live in `specs/` with format `NNN-title.md`
- TypeScript strict mode for any JS/TS code
- ES modules over CommonJS
- Keep model small enough for fast API inference (<50ms target)

## Key Constraints

- Smartphone microphones capture lower quality audio than stethoscopes - model must be robust to noise
- Class imbalance ~4:1 healthy:unhealthy - use weighted loss or oversampling
- PWA sends audio over network - model API latency matters
- This is a screening tool, not a diagnostic device - always recommend professional follow-up
