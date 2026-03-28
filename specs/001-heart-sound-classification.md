# 001 - Heart Sound Classification Model

## Goal

Binary classifier: given a heart sound recording (PCG), predict **healthy** vs **unhealthy** (abnormal). Optimized for smartphone-captured audio with fast inference.

## Dataset

Source: PhysioNet/CinC Challenge 2016 heart sound database.

| Split | Healthy | Unhealthy | Total |
|-------|---------|-----------|-------|
| Train | 2,575 | 665 | 3,240 |
| Val | 151 | 152 | 303 |

- Format: 16-bit mono WAV, 2000 Hz sample rate
- Duration: variable (~5-30 seconds per recording)
- Class imbalance: ~3.9:1 ratio

## Audio Processing Pipeline

### 1. Preprocessing

```
Raw WAV (2kHz) -> Normalize amplitude -> Trim silence -> Pad/truncate to fixed length
```

- **Target duration**: 5 seconds (10,000 samples at 2kHz)
- **Normalization**: peak normalization to [-1, 1]
- **Padding**: zero-pad shorter clips, random-crop longer ones (with full-length at inference)
- **Noise handling**: bandpass filter 25-400 Hz to isolate heart sounds and reject ambient noise

### 2. Feature Extraction

**Primary: Mel Spectrogram**
- n_mels: 64
- n_fft: 256 (128ms window at 2kHz)
- hop_length: 64 (32ms hop)
- fmin: 25 Hz, fmax: 400 Hz
- Power spectrogram -> log-mel scale

This produces a (64 x ~156) feature map for 5 seconds of audio - compact enough for a small CNN.

**Optional additional features:**
- MFCCs (13 coefficients) - as secondary input or for an ensemble
- Envelope features (Shannon energy envelope for S1/S2 detection)

### 3. Augmentation (training only)

- Time shift: +/- 0.5 seconds
- Time stretch: 0.9x - 1.1x
- Add background noise (low SNR gaussian)
- Frequency masking (SpecAugment-style)
- Mixup between samples (alpha=0.2)

## Model Architecture

### Option A: Lightweight CNN (recommended for hackathon speed)

```
Input: (1, 64, 156) mel spectrogram

Conv2d(1, 16, 3x3) -> BN -> ReLU -> MaxPool(2x2)
Conv2d(16, 32, 3x3) -> BN -> ReLU -> MaxPool(2x2)
Conv2d(32, 64, 3x3) -> BN -> ReLU -> GlobalAvgPool

Linear(64, 32) -> ReLU -> Dropout(0.3)
Linear(32, 1) -> Sigmoid
```

- ~30K parameters
- Inference: <5ms on CPU
- Good baseline, easy to export to ONNX

### Option B: 1D CNN on raw waveform

Skip spectrogram, work directly on the time-domain signal. Simpler pipeline but typically needs more data.

### Option C: Pre-trained audio model (transfer learning)

Fine-tune a small pre-trained model (e.g., AudioSet-pretrained EfficientNet-B0 or a distilled AST). Better accuracy but larger model, slower inference.

**Recommendation**: Start with Option A. If accuracy is insufficient, try Option C.

## Training

- **Loss**: Binary cross-entropy with class weights (weight unhealthy class ~3.9x)
- **Optimizer**: AdamW, lr=1e-3, weight_decay=1e-4
- **Scheduler**: CosineAnnealingLR over 50 epochs
- **Batch size**: 32
- **Early stopping**: patience=10 on validation AUC-ROC

### Metrics

Primary: **AUC-ROC** (handles class imbalance well)

Secondary:
- Sensitivity (recall on unhealthy) - we want high recall, miss fewer sick people
- Specificity (recall on healthy)
- F1 score
- Confusion matrix

**Target**: AUC-ROC > 0.85, Sensitivity > 0.80

## Inference Pipeline

```
Smartphone audio (variable length, variable sample rate)
  -> Resample to 2kHz
  -> Bandpass filter 25-400 Hz
  -> Segment into 5-second windows (overlapping)
  -> Mel spectrogram per window
  -> Model prediction per window
  -> Average predictions across windows
  -> Output: probability score [0, 1] + binary classification
```

For recordings longer than 5 seconds, use sliding window with majority voting or probability averaging for robustness.

## Output Format

```json
{
  "prediction": "healthy" | "unhealthy",
  "confidence": 0.87,
  "risk_level": "low" | "medium" | "high",
  "disclaimer": "This is a screening tool. Please consult a healthcare professional for diagnosis."
}
```

Risk levels:
- **low**: confidence in healthy > 0.8
- **medium**: confidence in either class 0.5-0.8
- **high**: confidence in unhealthy > 0.8

## Project Structure

```
ml/
  data/
    preprocess.py       # Audio preprocessing and feature extraction
    dataset.py          # PyTorch Dataset class
    augment.py          # Audio augmentations
  models/
    cnn.py              # Model architecture(s)
  train.py              # Training loop
  evaluate.py           # Evaluation and metrics
  export.py             # Export to ONNX
  inference.py          # Inference pipeline
  requirements.txt
```

## Dependencies

- torch, torchaudio
- librosa (audio processing)
- scikit-learn (metrics)
- numpy, matplotlib
- onnx, onnxruntime (export/inference)

## Risks and Mitigations

| Risk | Mitigation |
|------|------------|
| Small dataset (3,240 samples) | Heavy augmentation, transfer learning fallback |
| Class imbalance | Weighted loss, oversampling unhealthy class |
| Smartphone vs stethoscope quality gap | Train with noise augmentation, bandpass filtering |
| Variable recording length | Sliding window inference with averaging |
| False negatives (missing disease) | Optimize for high sensitivity, accept lower specificity |
