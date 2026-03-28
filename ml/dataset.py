import os
import tensorflow as tf
from preprocess import preprocess


def build_dataset(data_dir: str, label: float) -> tf.data.Dataset:
    files = tf.data.Dataset.list_files(os.path.join(data_dir, "*.wav"))
    labels = tf.data.Dataset.from_tensor_slices(
        tf.fill([len(list(files))], label)
    )
    files = tf.data.Dataset.list_files(os.path.join(data_dir, "*.wav"))
    return tf.data.Dataset.zip((files, labels))


def load_split(base_dir: str, split: str = "train", batch_size: int = 16):
    split_dir = os.path.join(base_dir, split)
    healthy = build_dataset(os.path.join(split_dir, "healthy"), label=1.0)
    unhealthy = build_dataset(os.path.join(split_dir, "unhealthy"), label=0.0)

    dataset = healthy.concatenate(unhealthy)
    dataset = dataset.map(preprocess, num_parallel_calls=tf.data.AUTOTUNE)
    dataset = dataset.cache()
    dataset = dataset.shuffle(buffer_size=3000)
    dataset = dataset.batch(batch_size)
    dataset = dataset.prefetch(tf.data.AUTOTUNE)
    return dataset


def compute_class_weights(base_dir: str, split: str = "train") -> dict:
    split_dir = os.path.join(base_dir, split)
    n_healthy = len(os.listdir(os.path.join(split_dir, "healthy")))
    n_unhealthy = len(os.listdir(os.path.join(split_dir, "unhealthy")))
    total = n_healthy + n_unhealthy
    return {
        1: total / (2 * n_healthy),     # healthy
        0: total / (2 * n_unhealthy),   # unhealthy (upweighted)
    }
