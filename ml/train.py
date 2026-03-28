import os
import tensorflow as tf
from dataset import load_split, compute_class_weights
from models.cnn import build_cnn

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "heart_sound")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")
EPOCHS = 30
BATCH_SIZE = 16
LEARNING_RATE = 1e-3


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("Loading datasets...")
    train_ds = load_split(DATA_DIR, "train", batch_size=BATCH_SIZE)
    val_ds = load_split(DATA_DIR, "val", batch_size=BATCH_SIZE)

    class_weights = compute_class_weights(DATA_DIR, "train")
    print(f"Class weights: {class_weights}")

    model = build_cnn()
    model.summary()

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=LEARNING_RATE),
        loss="binary_crossentropy",
        metrics=[
            "accuracy",
            tf.keras.metrics.Recall(name="recall"),
            tf.keras.metrics.Precision(name="precision"),
            tf.keras.metrics.AUC(name="auc"),
        ],
    )

    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_auc",
            patience=8,
            restore_best_weights=True,
            mode="max",
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=4,
            min_lr=1e-6,
        ),
        tf.keras.callbacks.ModelCheckpoint(
            os.path.join(OUTPUT_DIR, "best_model.keras"),
            monitor="val_auc",
            save_best_only=True,
            mode="max",
        ),
        tf.keras.callbacks.CSVLogger(
            os.path.join(OUTPUT_DIR, "training_log.csv")
        ),
    ]

    history = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=EPOCHS,
        class_weight=class_weights,
        callbacks=callbacks,
    )

    print("\nEvaluating on validation set...")
    results = model.evaluate(val_ds)
    metrics = dict(zip(model.metrics_names, results))
    for name, value in metrics.items():
        print(f"  {name}: {value:.4f}")

    model.save(os.path.join(OUTPUT_DIR, "final_model.keras"))
    print(f"\nModel saved to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
