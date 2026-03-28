import os
import tensorflow as tf

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")


def export_tflite(model_path: str | None = None):
    if model_path is None:
        model_path = os.path.join(OUTPUT_DIR, "best_model.keras")

    print(f"Loading model from {model_path}")
    model = tf.keras.models.load_model(model_path)

    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]
    tflite_model = converter.convert()

    out_path = os.path.join(OUTPUT_DIR, "heartbeat_model.tflite")
    with open(out_path, "wb") as f:
        f.write(tflite_model)

    size_kb = os.path.getsize(out_path) / 1024
    print(f"TFLite model saved to {out_path} ({size_kb:.1f} KB)")


def export_saved_model(model_path: str | None = None):
    if model_path is None:
        model_path = os.path.join(OUTPUT_DIR, "best_model.keras")

    model = tf.keras.models.load_model(model_path)
    saved_model_dir = os.path.join(OUTPUT_DIR, "saved_model")
    model.export(saved_model_dir)
    print(f"SavedModel exported to {saved_model_dir}")


def export_tfjs(model_path: str | None = None):
    try:
        import tensorflowjs as tfjs
    except ImportError:
        print("Install tensorflowjs first: uv add tensorflowjs")
        return

    if model_path is None:
        model_path = os.path.join(OUTPUT_DIR, "best_model.keras")

    model = tf.keras.models.load_model(model_path)
    tfjs_dir = os.path.join(OUTPUT_DIR, "tfjs_model")
    tfjs.converters.save_keras_model(model, tfjs_dir)
    print(f"TF.js model exported to {tfjs_dir}")


if __name__ == "__main__":
    export_tflite()
    export_saved_model()
