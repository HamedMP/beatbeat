import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
import tensorflow as tf
from sklearn.metrics import confusion_matrix, classification_report, roc_curve, auc
from dataset import load_split
from preprocess import SPEC_HEIGHT, SPEC_WIDTH

matplotlib.rcParams.update({
    "figure.facecolor": "#0f0f0f",
    "axes.facecolor": "#1a1a2e",
    "axes.edgecolor": "#333355",
    "axes.labelcolor": "#ffffff",
    "text.color": "#ffffff",
    "xtick.color": "#aaaacc",
    "ytick.color": "#aaaacc",
    "grid.color": "#333355",
    "font.family": "sans-serif",
    "font.size": 12,
})

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")
PLOTS_DIR = os.path.join(OUTPUT_DIR, "plots")
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "heart_sound")

PINK = "#ff2d75"
CYAN = "#00e5ff"
GREEN = "#00e676"
AMBER = "#ffab00"
PURPLE = "#b388ff"


def plot_training_curves():
    df = pd.read_csv(os.path.join(OUTPUT_DIR, "training_log.csv"))

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle("BeatBeat - Training Metrics", fontsize=18, fontweight="bold", y=0.98)

    # Accuracy
    ax = axes[0, 0]
    ax.plot(df["epoch"] + 1, df["accuracy"], color=CYAN, linewidth=2, label="Train")
    ax.plot(df["epoch"] + 1, df["val_accuracy"], color=PINK, linewidth=2, label="Validation")
    ax.set_title("Accuracy")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Accuracy")
    ax.legend()
    ax.grid(True, alpha=0.3)
    ax.set_ylim(0.4, 1.0)

    # Loss
    ax = axes[0, 1]
    ax.plot(df["epoch"] + 1, df["loss"], color=CYAN, linewidth=2, label="Train")
    ax.plot(df["epoch"] + 1, df["val_loss"], color=PINK, linewidth=2, label="Validation")
    ax.set_title("Loss")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Binary Cross-Entropy")
    ax.legend()
    ax.grid(True, alpha=0.3)

    # AUC
    ax = axes[1, 0]
    ax.plot(df["epoch"] + 1, df["auc"], color=CYAN, linewidth=2, label="Train")
    ax.plot(df["epoch"] + 1, df["val_auc"], color=PINK, linewidth=2, label="Validation")
    ax.set_title("AUC-ROC")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("AUC")
    ax.legend()
    ax.grid(True, alpha=0.3)
    ax.set_ylim(0.6, 1.0)

    # Recall & Precision
    ax = axes[1, 1]
    ax.plot(df["epoch"] + 1, df["recall"], color=GREEN, linewidth=2, label="Train Recall")
    ax.plot(df["epoch"] + 1, df["val_recall"], color=AMBER, linewidth=2, label="Val Recall")
    ax.plot(df["epoch"] + 1, df["precision"], color=GREEN, linewidth=2, linestyle="--", label="Train Precision", alpha=0.6)
    ax.plot(df["epoch"] + 1, df["val_precision"], color=AMBER, linewidth=2, linestyle="--", label="Val Precision", alpha=0.6)
    ax.set_title("Recall & Precision")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Score")
    ax.legend(fontsize=9)
    ax.grid(True, alpha=0.3)
    ax.set_ylim(0.0, 1.1)

    plt.tight_layout()
    path = os.path.join(PLOTS_DIR, "training_curves.png")
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close()
    print(f"Saved: {path}")


def plot_confusion_matrix_and_roc():
    model = tf.keras.models.load_model(os.path.join(OUTPUT_DIR, "best_model.keras"))
    val_ds = load_split(DATA_DIR, "val", batch_size=16)

    y_true, y_pred_probs = [], []
    for X_batch, y_batch in val_ds:
        preds = model.predict(X_batch, verbose=0)
        y_true.extend(y_batch.numpy())
        y_pred_probs.extend(preds.flatten())

    y_true = np.array(y_true)
    y_pred_probs = np.array(y_pred_probs)
    y_pred = (y_pred_probs > 0.5).astype(int)

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle("BeatBeat - Evaluation Results", fontsize=18, fontweight="bold", y=1.02)

    # Confusion Matrix
    ax = axes[0]
    cm = confusion_matrix(y_true, y_pred)
    labels = ["Unhealthy", "Healthy"]
    im = ax.imshow(cm, cmap="magma", aspect="auto")
    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(labels)
    ax.set_yticklabels(labels)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.set_title("Confusion Matrix")
    for i in range(2):
        for j in range(2):
            color = "black" if cm[i, j] > cm.max() / 2 else "white"
            ax.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=24, fontweight="bold", color=color)

    # ROC Curve
    ax = axes[1]
    fpr, tpr, _ = roc_curve(y_true, y_pred_probs)
    roc_auc = auc(fpr, tpr)
    ax.plot(fpr, tpr, color=CYAN, linewidth=2.5, label=f"AUC = {roc_auc:.3f}")
    ax.plot([0, 1], [0, 1], color="#555577", linewidth=1, linestyle="--", label="Random")
    ax.fill_between(fpr, tpr, alpha=0.15, color=CYAN)
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title("ROC Curve")
    ax.legend(fontsize=13)
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    path = os.path.join(PLOTS_DIR, "evaluation.png")
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close()
    print(f"Saved: {path}")

    print("\nClassification Report:")
    print(classification_report(y_true, y_pred, target_names=labels))


def plot_label_examples():
    fig = plt.figure(figsize=(22, 8))
    fig.suptitle("BeatBeat - App Output Labels & Condition Detection", fontsize=20, fontweight="bold", y=0.98)

    labels = [
        {"title": "Normal", "score": 0.95, "color": GREEN, "risk": "Low Risk",
         "conditions": []},
        {"title": "Likely Normal", "score": 0.78, "color": "#66bb6a", "risk": "Low Risk",
         "conditions": []},
        {"title": "Inconclusive", "score": 0.55, "color": AMBER, "risk": "Medium Risk",
         "conditions": [
             ("Irregular Rhythm", 0.45),
         ]},
        {"title": "Possible\nAbnormality", "score": 0.30, "color": "#ff6d00", "risk": "Elevated Risk",
         "conditions": [
             ("Heart Murmur", 0.72),
             ("Irregular Rhythm", 0.55),
         ]},
        {"title": "Abnormal", "score": 0.08, "color": PINK, "risk": "High Risk",
         "conditions": [
             ("Heart Murmur", 0.88),
             ("Irregular Rhythm", 0.96),
             ("Extra Heart Sound", 0.72),
             ("Tachycardia", 0.41),
         ]},
    ]

    for i, lbl in enumerate(labels):
        ax = fig.add_axes([i * 0.195 + 0.02, 0.35, 0.175, 0.58])
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_aspect("equal")
        ax.axis("off")

        circle = plt.Circle((0.5, 0.6), 0.3, fill=False, edgecolor=lbl["color"], linewidth=4)
        ax.add_patch(circle)

        ax.text(0.5, 0.6, f"{lbl['score']:.0%}", ha="center", va="center",
                fontsize=30, fontweight="bold", color=lbl["color"])

        ax.text(0.5, 0.20, lbl["title"], ha="center", va="center",
                fontsize=14, fontweight="bold", color="white")

        ax.text(0.5, 0.07, lbl["risk"], ha="center", va="center",
                fontsize=11, color=lbl["color"], style="italic")

        # Conditions panel below
        ax2 = fig.add_axes([i * 0.195 + 0.02, 0.03, 0.175, 0.28])
        ax2.set_xlim(0, 1)
        ax2.set_ylim(0, 1)
        ax2.axis("off")

        if lbl["conditions"]:
            ax2.add_patch(plt.Rectangle((0.02, 0.02), 0.96, 0.96,
                          fill=True, facecolor="#1a1a2e", edgecolor=lbl["color"],
                          linewidth=1.5, alpha=0.8, linestyle="--"))
            ax2.text(0.5, 0.88, "Detected:", ha="center", va="center",
                     fontsize=8, color="#888888", style="italic")

            y_pos = 0.72
            for cond_name, cond_score in lbl["conditions"]:
                # Condition bar
                bar_width = cond_score * 0.7
                ax2.add_patch(plt.Rectangle((0.12, y_pos - 0.04), bar_width, 0.08,
                              fill=True, facecolor=lbl["color"], alpha=0.4))
                ax2.add_patch(plt.Rectangle((0.12, y_pos - 0.04), 0.7, 0.08,
                              fill=False, edgecolor="#444466", linewidth=0.5))
                ax2.text(0.08, y_pos, f"{cond_score:.0%}", ha="right", va="center",
                         fontsize=7, color=lbl["color"], fontweight="bold")
                ax2.text(0.85, y_pos, cond_name, ha="left", va="center",
                         fontsize=6.5, color="#cccccc")
                y_pos -= 0.18
        else:
            ax2.text(0.5, 0.5, "No conditions\ndetected", ha="center", va="center",
                     fontsize=9, color="#555555", style="italic")

    plt.subplots_adjust(wspace=0.05)
    path = os.path.join(PLOTS_DIR, "app_labels.png")
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close()
    print(f"Saved: {path}")


def plot_spectrogram_comparison():
    val_ds = load_split(DATA_DIR, "val", batch_size=1)

    healthy_spec = unhealthy_spec = None
    for spec, label in val_ds.unbatch():
        if label.numpy() == 1.0 and healthy_spec is None:
            healthy_spec = spec.numpy()[:, :, 0]
        elif label.numpy() == 0.0 and unhealthy_spec is None:
            unhealthy_spec = spec.numpy()[:, :, 0]
        if healthy_spec is not None and unhealthy_spec is not None:
            break

    fig, axes = plt.subplots(1, 2, figsize=(14, 4))
    fig.suptitle("BeatBeat - Heart Sound Spectrograms", fontsize=18, fontweight="bold", y=1.02)

    ax = axes[0]
    ax.imshow(healthy_spec.T, aspect="auto", origin="lower", cmap="inferno")
    ax.set_title("Healthy Heart Sound", color=GREEN)
    ax.set_xlabel("Time Frame")
    ax.set_ylabel("Frequency Bin")

    ax = axes[1]
    ax.imshow(unhealthy_spec.T, aspect="auto", origin="lower", cmap="inferno")
    ax.set_title("Unhealthy Heart Sound", color=PINK)
    ax.set_xlabel("Time Frame")
    ax.set_ylabel("Frequency Bin")

    plt.tight_layout()
    path = os.path.join(PLOTS_DIR, "spectrogram_comparison.png")
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close()
    print(f"Saved: {path}")


if __name__ == "__main__":
    os.makedirs(PLOTS_DIR, exist_ok=True)
    plot_training_curves()
    plot_confusion_matrix_and_roc()
    plot_label_examples()
    plot_spectrogram_comparison()
    print(f"\nAll plots saved to {PLOTS_DIR}/")
