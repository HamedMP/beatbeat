import tensorflow as tf


SAMPLE_RATE = 2000
TARGET_SAMPLES = 40000  # 20 seconds at 2kHz
STFT_FRAME_LENGTH = 80
STFT_FRAME_STEP = 40
SPEC_HEIGHT = 999  # (TARGET_SAMPLES - FRAME_LENGTH) / FRAME_STEP + 1
SPEC_WIDTH = 65    # TF pads FFT to next power of 2 (128), so 128 // 2 + 1


def load_wav(file_path: str) -> tf.Tensor:
    file_contents = tf.io.read_file(file_path)
    wav, _ = tf.audio.decode_wav(file_contents, desired_channels=1)
    return tf.squeeze(wav, axis=-1)


def pad_or_truncate(wav: tf.Tensor, target_length: int = TARGET_SAMPLES) -> tf.Tensor:
    wav = wav[:target_length]
    padding = tf.zeros([target_length] - tf.shape(wav), dtype=tf.float32)
    return tf.concat([wav, padding], 0)


def compute_spectrogram(wav: tf.Tensor) -> tf.Tensor:
    spectrogram = tf.signal.stft(
        wav,
        frame_length=STFT_FRAME_LENGTH,
        frame_step=STFT_FRAME_STEP,
    )
    spectrogram = tf.abs(spectrogram)
    return tf.expand_dims(spectrogram, axis=-1)


def preprocess(file_path: tf.Tensor, label: tf.Tensor):
    wav = load_wav(file_path)
    wav = pad_or_truncate(wav)
    spectrogram = compute_spectrogram(wav)
    return spectrogram, label
