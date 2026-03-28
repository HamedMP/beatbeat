# 003 - Gemma Fine-tuning for Heart Sound Classification

## Goal

Fine-tune a Gemma-family model to classify heart sounds, leveraging the DeepMind hackathon context. Evaluate two approaches: PaliGemma 2 (spectrogram-as-image) and a lightweight CNN baseline.

## Why Gemma?

- DeepMind hackathon - using their model family is a strong narrative
- PaliGemma 2 has proven medical imaging fine-tuning results (brain tumor detection, etc.)
- Can provide multimodal reasoning: "describe what you see in this spectrogram" + classification
- Hackathon differentiation over a generic CNN

## Approach: PaliGemma 2 (spectrogram as image)

### How it works

1. Convert heart sound WAV -> mel spectrogram -> PNG image (224x224)
2. Fine-tune PaliGemma 2 3B with LoRA/QLoRA on spectrogram images
3. Classification prompt: image + "Classify this heart sound spectrogram as healthy or unhealthy"

### Model

- **PaliGemma 2 3B** (smallest variant)
  - Architecture: SigLIP-So400m image encoder + Gemma 2 2B decoder
  - Input resolution: 224x224
  - Fine-tuning: QLoRA (4-bit quantization) to fit on single GPU

### Spectrogram Image Generation

```python
import librosa
import librosa.display
import matplotlib.pyplot as plt

def wav_to_spectrogram_image(wav_path: str, output_path: str):
    y, sr = librosa.load(wav_path, sr=2000, mono=True)
    y = bandpass_filter(y, 25, 400, sr)

    mel = librosa.feature.melspectrogram(
        y=y, sr=2000, n_mels=64, n_fft=256,
        hop_length=64, fmin=25, fmax=400
    )
    log_mel = librosa.power_to_db(mel, ref=np.max)

    fig, ax = plt.subplots(figsize=(2.24, 2.24), dpi=100)
    ax.axis('off')
    librosa.display.specshow(log_mel, ax=ax)
    fig.savefig(output_path, bbox_inches='tight', pad_inches=0)
    plt.close()
```

### Fine-tuning Setup

```python
from transformers import PaliGemmaForConditionalGeneration, AutoProcessor
from peft import LoraConfig, get_peft_model

model = PaliGemmaForConditionalGeneration.from_pretrained(
    "google/paligemma2-3b-pt-224",
    torch_dtype=torch.bfloat16,
    device_map="auto",
    quantization_config=BitsAndBytesConfig(load_in_4bit=True),
)

lora_config = LoraConfig(
    r=8,
    lora_alpha=16,
    target_modules=["q_proj", "v_proj", "k_proj", "o_proj"],
    task_type="CAUSAL_LM",
)
model = get_peft_model(model, lora_config)
```

### Training Data Format

Each sample is an image-text pair:

```json
{
  "image": "spectrograms/a0007.png",
  "prompt": "Classify this heart sound spectrogram.",
  "completion": "healthy"
}
```

### Training Parameters

- Epochs: 10-20 (small dataset)
- Batch size: 4 (limited by VRAM)
- Learning rate: 2e-4
- LoRA rank: 8
- GPU: T4 (16GB) or better, via Colab/Kaggle free tier

### Estimated Training Time

- Spectrogram generation: ~10 minutes for 3,543 images
- QLoRA fine-tuning: ~1-2 hours on T4 for 20 epochs

## Approach: Lightweight CNN Baseline

See spec 001 for full details. Key difference:

| | PaliGemma 2 | CNN |
|---|---|---|
| Parameters | ~3B (QLoRA trains ~1M) | ~30K |
| Training time | 1-2 hours | 10-20 minutes |
| Inference time | ~500ms-1s | <5ms |
| Expected accuracy | Good (proven on medical imaging) | Very good (proven on heart sounds) |
| Deployment size | ~2GB quantized | <1MB |
| Hackathon narrative | Strong (Google/DeepMind model) | Generic |
| Explainability | Can generate text explanations | Needs GradCAM or similar |

## Recommended Strategy

**Do both.** Train in parallel:

1. **CNN baseline first** (~20 min) - get a working model fast, deploy it, have a functioning demo
2. **PaliGemma 2 fine-tune** (~2 hours) - the hackathon showcase piece

Use the CNN for the live demo API (fast inference). Show PaliGemma results for the pitch ("we fine-tuned Gemma to understand heart sounds").

If PaliGemma outperforms the CNN, swap it into the API (accepting slower inference) or serve both and compare.

## Deployment Considerations for PaliGemma

PaliGemma 2 3B is too large for the simple Modal/Cloud Run setup in spec 002. Options:

1. **Modal with GPU** - Modal supports T4/A10G, ~$0.60/hr. Cold start ~15s
2. **Replicate** - Cog container with GPU, pay-per-prediction
3. **Keep CNN for API, PaliGemma for demo only** - most practical for hackathon

## Required Resources

- Google Colab Pro or Kaggle notebook (free T4 GPU)
- HuggingFace account (model download)
- ~4GB disk for model weights + spectrograms

## Dependencies (additional to spec 001)

- transformers
- peft (LoRA)
- bitsandbytes (4-bit quantization)
- accelerate
- pillow (spectrogram images)
