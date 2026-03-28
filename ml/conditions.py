import numpy as np
import tensorflow as tf
from preprocess import SAMPLE_RATE


def analyze_conditions(wav: np.ndarray, sr: int = SAMPLE_RATE) -> list[dict]:
    """Analyze heart sound waveform for specific abnormality patterns.

    Returns a ranked list of detected conditions with confidence scores.
    """
    conditions = []

    envelope = compute_envelope(wav, sr)
    peaks = find_heart_peaks(envelope, sr)
    intervals = np.diff(peaks) / sr if len(peaks) > 1 else np.array([])

    # Murmur detection: sustained energy between heartbeats
    murmur_score = detect_murmur(wav, envelope, peaks, sr)
    if murmur_score > 0.3:
        conditions.append({
            "condition": "Heart Murmur",
            "confidence": murmur_score,
            "description": "Unusual whooshing or swishing sound between heartbeats, may indicate turbulent blood flow",
            "severity": "moderate" if murmur_score > 0.6 else "mild",
        })

    # Arrhythmia detection: irregular intervals
    arrhythmia_score = detect_arrhythmia(intervals)
    if arrhythmia_score > 0.3:
        conditions.append({
            "condition": "Irregular Rhythm",
            "confidence": arrhythmia_score,
            "description": "Heartbeat timing is inconsistent, may indicate arrhythmia",
            "severity": "moderate" if arrhythmia_score > 0.6 else "mild",
        })

    # Extra heart sounds (S3/S4 gallop)
    gallop_score = detect_extra_sounds(envelope, peaks, sr)
    if gallop_score > 0.3:
        conditions.append({
            "condition": "Extra Heart Sound (Gallop)",
            "confidence": gallop_score,
            "description": "Additional heart sound detected (S3/S4), may indicate cardiac stress",
            "severity": "moderate" if gallop_score > 0.6 else "mild",
        })

    # Tachycardia / Bradycardia
    if len(intervals) >= 2:
        avg_bpm = 60.0 / np.mean(intervals) if np.mean(intervals) > 0 else 0
        if avg_bpm > 100:
            conditions.append({
                "condition": "Tachycardia",
                "confidence": min((avg_bpm - 100) / 60, 1.0),
                "description": f"Elevated heart rate detected (~{avg_bpm:.0f} BPM), resting rate above 100 BPM",
                "severity": "moderate" if avg_bpm > 130 else "mild",
            })
        elif 0 < avg_bpm < 60:
            conditions.append({
                "condition": "Bradycardia",
                "confidence": min((60 - avg_bpm) / 30, 1.0),
                "description": f"Low heart rate detected (~{avg_bpm:.0f} BPM), resting rate below 60 BPM",
                "severity": "moderate" if avg_bpm < 45 else "mild",
            })

    # Sort by confidence
    conditions.sort(key=lambda x: x["confidence"], reverse=True)
    return conditions


def compute_envelope(wav: np.ndarray, sr: int) -> np.ndarray:
    analytic = np.abs(wav)
    # Smooth with a ~50ms window
    window = max(int(sr * 0.05), 1)
    kernel = np.ones(window) / window
    return np.convolve(analytic, kernel, mode="same")


def find_heart_peaks(envelope: np.ndarray, sr: int) -> np.ndarray:
    threshold = np.mean(envelope) + 0.5 * np.std(envelope)
    min_distance = int(sr * 0.3)  # At least 300ms between beats (200 BPM max)

    peaks = []
    i = 0
    while i < len(envelope):
        if envelope[i] > threshold:
            # Find the peak within this region
            region_start = i
            while i < len(envelope) and envelope[i] > threshold * 0.7:
                i += 1
            peak_idx = region_start + np.argmax(envelope[region_start:i])
            if not peaks or (peak_idx - peaks[-1]) >= min_distance:
                peaks.append(peak_idx)
        i += 1

    return np.array(peaks)


def detect_murmur(wav: np.ndarray, envelope: np.ndarray, peaks: np.ndarray, sr: int) -> float:
    if len(peaks) < 2:
        return 0.0

    between_energy_ratios = []
    for i in range(len(peaks) - 1):
        start = peaks[i] + int(sr * 0.1)  # skip the S1/S2 peak
        end = peaks[i + 1] - int(sr * 0.1)
        if end <= start:
            continue

        peak_energy = np.mean(envelope[peaks[i]:peaks[i] + int(sr * 0.05)])
        between_energy = np.mean(envelope[start:end])

        if peak_energy > 0:
            between_energy_ratios.append(between_energy / peak_energy)

    if not between_energy_ratios:
        return 0.0

    avg_ratio = np.mean(between_energy_ratios)
    # High ratio = sustained energy between beats = murmur-like
    return float(np.clip(avg_ratio * 2, 0, 1))


def detect_arrhythmia(intervals: np.ndarray) -> float:
    if len(intervals) < 3:
        return 0.0

    mean_interval = np.mean(intervals)
    if mean_interval == 0:
        return 0.0

    cv = np.std(intervals) / mean_interval  # coefficient of variation
    # CV > 0.15 suggests irregular rhythm
    return float(np.clip((cv - 0.1) * 5, 0, 1))


def detect_extra_sounds(envelope: np.ndarray, peaks: np.ndarray, sr: int) -> float:
    if len(peaks) < 3:
        return 0.0

    extra_count = 0
    total_intervals = 0

    for i in range(len(peaks) - 1):
        start = peaks[i] + int(sr * 0.08)
        end = peaks[i + 1] - int(sr * 0.08)
        if end <= start:
            continue

        segment = envelope[start:end]
        seg_threshold = np.mean(segment) + 1.5 * np.std(segment)

        sub_peaks = []
        j = 0
        while j < len(segment):
            if segment[j] > seg_threshold:
                region_start = j
                while j < len(segment) and segment[j] > seg_threshold * 0.7:
                    j += 1
                sub_peaks.append(region_start + np.argmax(segment[region_start:j]))
            j += 1

        total_intervals += 1
        if len(sub_peaks) >= 1:
            extra_count += 1

    if total_intervals == 0:
        return 0.0

    ratio = extra_count / total_intervals
    return float(np.clip(ratio, 0, 1))
