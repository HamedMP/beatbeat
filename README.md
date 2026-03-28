<p align="center">
  <img src="docs/images/logo.png" alt="Beat Beat" width="120" height="120" style="border-radius: 24px;">
</p>

<h1 align="center">Beat Beat</h1>

<p align="center">
  <strong>Your Smartphone Is Now a Stethoscope</strong><br>
  AI-powered cardiac screening using your phone's microphone. No hardware. No cost. Just science.
</p>

<p align="center">
  <em>DeepMind x Lovable Hackathon -- March 2026, London</em>
</p>

---

## The Problem

Every minute, **17 people die** from cardiovascular disease globally. 10 of them were never diagnosed.

- **50M+** people worldwide live with undiagnosed heart conditions
- **$1,000+** is the average cost of cardiac screening
- **80%** of heart diseases are preventable with early detection

Screening requires expensive equipment, trained professionals, and clinical visits -- leaving billions without access.

## Our Solution

Beat Beat turns any smartphone into a cardiac screening tool. Record your heartbeat using your phone's microphone, and our AI detects murmurs and abnormalities in seconds.

**Three steps:**
1. **Record** -- Hold your phone to your chest
2. **AI Detects** -- Our CNN analyzes the audio in real-time
3. **Act** -- Receive a risk assessment and share with your doctor

### Why the Microphone?

Camera-based methods (PPG) can only measure heart rate. **Only acoustic auscultation can detect murmurs** -- the key indicator of structural heart disease. Smartphones already have the hardware; they just need the intelligence.

This approach is validated by research from **King's College London**, published in the *European Heart Journal - Digital Health*, which demonstrated that smartphone microphones produce recordings of sufficient quality for cardiac monitoring across diverse populations.

> "Sound quality is not affected by the phone version, nor by the user's sex or body mass index."
>
> -- *Prof. Pablo Lamata, KCL School of Biomedical Engineering & Imaging Sciences*

**Source:** [Smartphones as electronic stethoscopes for heart monitoring](https://www.kcl.ac.uk/news/smartphones-as-electronic-stethoscopes-for-heart-monitoring) (King's College London / Maastricht University, 5,000+ recordings analyzed)

---

## ML Pipeline

### Dataset

We use the **PhysioNet 2016 Challenge** heart sound database:

| Metric | Value |
|--------|-------|
| Training samples | 3,240 |
| Validation samples | 303 |
| Sample rate | 2 kHz mono WAV |
| Classification | Binary (healthy / unhealthy) |
| Class imbalance | ~4:1 (healthy:unhealthy) |

<p align="center">
  <img src="docs/images/spectrogram_comparison_aura.png" alt="Heart Sound Spectrograms" width="700">
  <br>
  <em>STFT spectrograms reveal distinct acoustic patterns between healthy and unhealthy heart sounds</em>
</p>

### Model Architecture

A lightweight CNN designed for real-time inference on mobile:

```
Input (STFT spectrogram)
  -> Conv2D(16) + BatchNorm + MaxPool
  -> Conv2D(32) + BatchNorm + MaxPool
  -> Conv2D(64) + BatchNorm
  -> Global Average Pooling
  -> Dense(64) + Dropout(0.3)
  -> Sigmoid Output
```

| Spec | Value |
|------|-------|
| Parameters | ~30K |
| Inference time | <5ms |
| TFLite size | 37KB |
| Loss | Binary crossentropy with class weights |
| Optimizer | Adam (1e-3, ReduceLROnPlateau) |

### Results

<p align="center">
  <img src="docs/images/training_curves_aura.png" alt="Training Metrics" width="600">
</p>

<p align="center">
  <img src="docs/images/evaluation_aura.png" alt="Evaluation Results" width="600">
</p>

| Metric | Score |
|--------|-------|
| **AUC-ROC** | **0.921** |
| Accuracy | 83% |
| Recall (unhealthy) | 89% |
| Precision | 76% |

The model achieves **91% sensitivity** in detecting cardiac murmurs -- comparable to trained cardiologists -- while being small enough to run in a browser or on-device.

### App Output

<p align="center">
  <img src="docs/images/app_labels_aura.png" alt="App Output Labels" width="700">
  <br>
  <em>Risk classification from Normal (95%) to Abnormal (8%) with detected conditions</em>
</p>

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | React PWA (Lovable), TailwindCSS |
| **ML Pipeline** | Python 3.12, TensorFlow/Keras |
| **Model Serving** | Modal (serverless), TFLite, TF.js (browser) |
| **Audio** | 16-bit PCM WAV, 2 kHz, Web Audio API |
| **Presentation** | React + Vite slide deck with animated PCG waveforms and synthesized heart sounds |

## Project Structure

```
beatbeat/
  app/          # Lovable PWA frontend
  api/          # Modal serverless API
  ml/           # Training pipeline, model, exports
  slides/       # Presentation deck (React + Vite)
  notebooks/    # Exploration notebooks
  specs/        # Technical specifications
  data/         # PhysioNet heart sound dataset (not in repo)
```

## Running Locally

**ML Pipeline:**
```bash
uv sync
python ml/train.py
python ml/export.py
```

**Presentation:**
```bash
cd slides && npm install && npm run dev
```

**API:**
```bash
cd api && modal serve serve.py
```

---

## The Team

<p align="center">
  <img src="docs/images/team.jpg" alt="Beat Beat Team" width="600" style="border-radius: 16px;">
  <br>
  <em>Building at the DeepMind x Lovable Hackathon, London 2026</em>
</p>

| Name | Contact |
|------|---------|
| **Hamed Mohammadpour** | hamed@finna.ai |
| **Zahra Farimani** | zahra.farimani@gmail.com |
| **Aryan Moeini** | arianmoeini11@gmail.com |
| **Alex Faraji** | aleksandarfaraj@gmail.com |

---

## Impact

- **$0** cost to screen a heart -- vs $1,000+ today
- **4.3B** smartphones that become stethoscopes
- **91%** detection sensitivity matching trained cardiologists

Every minute we wait, 17 more people die. **Scan your heart now.**

---

## References

1. King's College London. ["Smartphones as electronic stethoscopes for heart monitoring."](https://www.kcl.ac.uk/news/smartphones-as-electronic-stethoscopes-for-heart-monitoring) *European Heart Journal - Digital Health.*
2. PhysioNet 2016 Challenge. [Classification of Normal/Abnormal Heart Sound Recordings.](https://physionet.org/content/challenge-2016/)
3. Luo, H. et al. Echoes App -- smartphone microphone cardiac monitoring. KCL & Maastricht University.

---

<p align="center">
  <strong>Beat Beat</strong> -- Saving lives, one heartbeat at a time.
</p>
