import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
import tensorflow as tf
from sklearn.metrics import confusion_matrix, classification_report, roc_curve, auc
from dataset import load_split
from matplotlib.patches import FancyBboxPatch
import matplotlib.patheffects as pe

# Aura Clinical / Serene Editorial palette
SURFACE = "#fbf8fd"
SURFACE_LOW = "#f5f2f7"
SURFACE_HIGH = "#e4e1e6"
PRIMARY = "#645a70"
PRIMARY_CONTAINER = "#d1c4dd"
PRIMARY_FIXED = "#ebddf7"
SECONDARY_CONTAINER = "#edd4ff"
ON_SURFACE = "#1b1b1f"
ON_SURFACE_MUTED = "#49454e"
OUTLINE_VARIANT = "#ccc4cd"
ERROR = "#ba1a1a"
SOFT_CLOUD = "#F4F1F6"

# Chart accent colors (derived from the plum/purple palette)
ACCENT_1 = "#8b6fa0"  # primary lighter
ACCENT_2 = "#b388ff"  # vivid purple
ACCENT_3 = "#d1c4dd"  # soft lavender
ACCENT_4 = "#a67db8"  # mid purple
WARN = "#c77d00"       # warm amber (replaces generic green/red)
HEALTHY_COLOR = "#7a9e7e"  # sage green (not "success green")
RISK_COLOR = "#9e5a5a"     # muted rose (not "medical red")

matplotlib.rcParams.update({
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE_LOW,
    "axes.edgecolor": OUTLINE_VARIANT + "33",  # ghost border
    "axes.labelcolor": ON_SURFACE_MUTED,
    "text.color": ON_SURFACE,
    "xtick.color": ON_SURFACE_MUTED,
    "ytick.color": ON_SURFACE_MUTED,
    "grid.color": OUTLINE_VARIANT + "33",
    "font.family": "sans-serif",
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")
PLOTS_DIR = os.path.join(OUTPUT_DIR, "plots")
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "heart_sound")


def plot_training_curves():
    df = pd.read_csv(os.path.join(OUTPUT_DIR, "training_log.csv"))

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle("Training Metrics", fontsize=22, fontweight="600",
                 fontfamily="sans-serif", color=PRIMARY, y=0.97)

    epochs = df["epoch"] + 1

    # Accuracy
    ax = axes[0, 0]
    ax.fill_between(epochs, df["accuracy"], alpha=0.08, color=ACCENT_1)
    ax.fill_between(epochs, df["val_accuracy"], alpha=0.08, color=ACCENT_2)
    ax.plot(epochs, df["accuracy"], color=ACCENT_1, linewidth=2.5, label="Train")
    ax.plot(epochs, df["val_accuracy"], color=ACCENT_2, linewidth=2.5, label="Validation")
    ax.set_title("Accuracy", fontsize=13, color=PRIMARY, pad=12)
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Accuracy")
    ax.legend(frameon=False, fontsize=10)
    ax.grid(True, alpha=0.4)
    ax.set_ylim(0.4, 1.0)

    # Loss
    ax = axes[0, 1]
    ax.fill_between(epochs, df["loss"], alpha=0.08, color=ACCENT_1)
    ax.fill_between(epochs, df["val_loss"], alpha=0.08, color=ACCENT_2)
    ax.plot(epochs, df["loss"], color=ACCENT_1, linewidth=2.5, label="Train")
    ax.plot(epochs, df["val_loss"], color=ACCENT_2, linewidth=2.5, label="Validation")
    ax.set_title("Loss", fontsize=13, color=PRIMARY, pad=12)
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Binary Cross-Entropy")
    ax.legend(frameon=False, fontsize=10)
    ax.grid(True, alpha=0.4)

    # AUC
    ax = axes[1, 0]
    ax.fill_between(epochs, df["auc"], alpha=0.08, color=ACCENT_1)
    ax.fill_between(epochs, df["val_auc"], alpha=0.08, color=ACCENT_2)
    ax.plot(epochs, df["auc"], color=ACCENT_1, linewidth=2.5, label="Train")
    ax.plot(epochs, df["val_auc"], color=ACCENT_2, linewidth=2.5, label="Validation")
    ax.set_title("AUC-ROC", fontsize=13, color=PRIMARY, pad=12)
    ax.set_xlabel("Epoch")
    ax.set_ylabel("AUC")
    ax.legend(frameon=False, fontsize=10)
    ax.grid(True, alpha=0.4)
    ax.set_ylim(0.6, 1.0)

    # Recall & Precision
    ax = axes[1, 1]
    ax.plot(epochs, df["recall"], color=HEALTHY_COLOR, linewidth=2, label="Train Recall")
    ax.plot(epochs, df["val_recall"], color=WARN, linewidth=2, label="Val Recall")
    ax.plot(epochs, df["precision"], color=HEALTHY_COLOR, linewidth=2, linestyle="--",
            label="Train Precision", alpha=0.5)
    ax.plot(epochs, df["val_precision"], color=WARN, linewidth=2, linestyle="--",
            label="Val Precision", alpha=0.5)
    ax.set_title("Recall & Precision", fontsize=13, color=PRIMARY, pad=12)
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Score")
    ax.legend(frameon=False, fontsize=9)
    ax.grid(True, alpha=0.4)
    ax.set_ylim(0.0, 1.1)

    plt.tight_layout(pad=2.0)
    path = os.path.join(PLOTS_DIR, "training_curves_aura.png")
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor=SURFACE)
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

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    fig.suptitle("Evaluation Results", fontsize=22, fontweight="600",
                 color=PRIMARY, y=1.02)

    # Confusion Matrix
    ax = axes[0]
    cm = confusion_matrix(y_true, y_pred)
    labels = ["Unhealthy", "Healthy"]
    im = ax.imshow(cm, cmap="Purples", aspect="auto", vmin=0)
    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(labels, fontsize=11)
    ax.set_yticklabels(labels, fontsize=11)
    ax.set_xlabel("Predicted", fontsize=12)
    ax.set_ylabel("Actual", fontsize=12)
    ax.set_title("Confusion Matrix", fontsize=13, color=PRIMARY, pad=12)
    for i in range(2):
        for j in range(2):
            val = cm[i, j]
            color = "white" if val > cm.max() * 0.6 else ON_SURFACE
            ax.text(j, i, str(val), ha="center", va="center",
                    fontsize=26, fontweight="600", color=color)

    # ROC Curve
    ax = axes[1]
    fpr, tpr, _ = roc_curve(y_true, y_pred_probs)
    roc_auc = auc(fpr, tpr)
    ax.fill_between(fpr, tpr, alpha=0.1, color=ACCENT_1)
    ax.plot(fpr, tpr, color=ACCENT_1, linewidth=2.5, label=f"AUC = {roc_auc:.3f}")
    ax.plot([0, 1], [0, 1], color=OUTLINE_VARIANT, linewidth=1, linestyle="--", label="Random")
    ax.set_xlabel("False Positive Rate", fontsize=12)
    ax.set_ylabel("True Positive Rate", fontsize=12)
    ax.set_title("ROC Curve", fontsize=13, color=PRIMARY, pad=12)
    ax.legend(frameon=False, fontsize=12)
    ax.grid(True, alpha=0.4)

    plt.tight_layout(pad=2.0)
    path = os.path.join(PLOTS_DIR, "evaluation_aura.png")
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor=SURFACE)
    plt.close()
    print(f"Saved: {path}")

    print("\nClassification Report:")
    print(classification_report(y_true, y_pred, target_names=labels))


def plot_label_examples():
    fig = plt.figure(figsize=(22, 9), facecolor=SURFACE)
    fig.suptitle("App Output Labels & Condition Detection",
                 fontsize=22, fontweight="600", color=PRIMARY, y=0.97)

    labels = [
        {"title": "Normal", "score": 0.95, "color": HEALTHY_COLOR, "risk": "LOW RISK",
         "conditions": []},
        {"title": "Likely Normal", "score": 0.78, "color": "#8aaa8e", "risk": "LOW RISK",
         "conditions": []},
        {"title": "Inconclusive", "score": 0.55, "color": WARN, "risk": "MEDIUM RISK",
         "conditions": [
             ("Irregular Rhythm", 0.45),
         ]},
        {"title": "Possible\nAbnormality", "score": 0.30, "color": "#c06830", "risk": "ELEVATED RISK",
         "conditions": [
             ("Heart Murmur", 0.72),
             ("Irregular Rhythm", 0.55),
         ]},
        {"title": "Abnormal", "score": 0.08, "color": RISK_COLOR, "risk": "HIGH RISK",
         "conditions": [
             ("Heart Murmur", 0.88),
             ("Irregular Rhythm", 0.96),
             ("Extra Heart Sound", 0.72),
             ("Tachycardia", 0.41),
         ]},
    ]

    for i, lbl in enumerate(labels):
        # Score circle
        ax = fig.add_axes([i * 0.195 + 0.02, 0.38, 0.175, 0.55])
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_aspect("equal")
        ax.axis("off")

        # Soft glow behind circle
        glow = plt.Circle((0.5, 0.6), 0.34, fill=True,
                          facecolor=lbl["color"], alpha=0.06)
        ax.add_patch(glow)

        circle = plt.Circle((0.5, 0.6), 0.30, fill=False,
                            edgecolor=lbl["color"], linewidth=3, alpha=0.8)
        ax.add_patch(circle)

        ax.text(0.5, 0.62, f"{lbl['score']:.0%}", ha="center", va="center",
                fontsize=32, fontweight="600", color=lbl["color"])

        ax.text(0.5, 0.20, lbl["title"], ha="center", va="center",
                fontsize=14, fontweight="600", color=ON_SURFACE)

        # Risk label as editorial chip
        ax.text(0.5, 0.07, lbl["risk"], ha="center", va="center",
                fontsize=8, color=lbl["color"], fontweight="600",
                fontfamily="sans-serif", style="normal",
                bbox=dict(boxstyle="round,pad=0.4", facecolor=lbl["color"] + "18",
                         edgecolor="none"))

        # Conditions panel
        ax2 = fig.add_axes([i * 0.195 + 0.02, 0.04, 0.175, 0.30])
        ax2.set_xlim(0, 1)
        ax2.set_ylim(0, 1)
        ax2.axis("off")

        if lbl["conditions"]:
            # Soft container background
            bg = FancyBboxPatch((0.02, 0.02), 0.96, 0.96,
                               boxstyle="round,pad=0.05",
                               facecolor=SURFACE_LOW, edgecolor=OUTLINE_VARIANT + "33",
                               linewidth=1)
            ax2.add_patch(bg)

            ax2.text(0.5, 0.90, "Detected Conditions", ha="center", va="center",
                     fontsize=7.5, color=ON_SURFACE_MUTED, fontweight="600",
                     fontfamily="sans-serif",
                     bbox=dict(boxstyle="round,pad=0.2", facecolor="none", edgecolor="none"))

            y_pos = 0.73
            for cond_name, cond_score in lbl["conditions"]:
                # Background bar
                bar_bg = FancyBboxPatch((0.08, y_pos - 0.05), 0.84, 0.10,
                                       boxstyle="round,pad=0.02",
                                       facecolor=SURFACE_HIGH, edgecolor="none")
                ax2.add_patch(bar_bg)
                # Fill bar
                bar_fill = FancyBboxPatch((0.08, y_pos - 0.05), 0.84 * cond_score, 0.10,
                                         boxstyle="round,pad=0.02",
                                         facecolor=lbl["color"], alpha=0.25, edgecolor="none")
                ax2.add_patch(bar_fill)

                ax2.text(0.12, y_pos, cond_name, ha="left", va="center",
                         fontsize=7, color=ON_SURFACE, fontweight="500")
                ax2.text(0.88, y_pos, f"{cond_score:.0%}", ha="right", va="center",
                         fontsize=7, color=lbl["color"], fontweight="600")
                y_pos -= 0.18
        else:
            ax2.text(0.5, 0.5, "No conditions\ndetected", ha="center", va="center",
                     fontsize=10, color=OUTLINE_VARIANT, style="italic")

    path = os.path.join(PLOTS_DIR, "app_labels_aura.png")
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor=SURFACE)
    plt.close()
    print(f"Saved: {path}")


def plot_spectrogram_comparison():
    from matplotlib.colors import LinearSegmentedColormap

    val_ds = load_split(DATA_DIR, "val", batch_size=1)

    healthy_spec = unhealthy_spec = None
    for spec, label in val_ds.unbatch():
        if label.numpy() == 1.0 and healthy_spec is None:
            healthy_spec = spec.numpy()[:, :, 0]
        elif label.numpy() == 0.0 and unhealthy_spec is None:
            unhealthy_spec = spec.numpy()[:, :, 0]
        if healthy_spec is not None and unhealthy_spec is not None:
            break

    # Log-scale for visibility + clip to useful range
    healthy_log = np.log1p(healthy_spec).T
    unhealthy_log = np.log1p(unhealthy_spec).T

    # Focus on lower frequencies where heart sounds live (bottom 20 bins)
    freq_cutoff = 20
    healthy_log = healthy_log[:freq_cutoff, :]
    unhealthy_log = unhealthy_log[:freq_cutoff, :]

    # Custom colormap: surface -> lavender -> deep purple
    aura_cmap = LinearSegmentedColormap.from_list("aura", [
        SURFACE_LOW, "#e8ddf5", "#d1c4dd", "#b09cc4", "#8b6fa0",
        PRIMARY, "#4a3d5c", "#2d2340",
    ])

    vmin = 0
    vmax = max(healthy_log.max(), unhealthy_log.max()) * 0.7

    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    fig.suptitle("Heart Sound Spectrograms", fontsize=22, fontweight="600",
                 color=PRIMARY, y=1.02)

    # Healthy
    ax = axes[0]
    im = ax.imshow(healthy_log, aspect="auto", origin="lower", cmap=aura_cmap,
                   vmin=vmin, vmax=vmax, interpolation="bilinear")
    ax.set_title("Healthy Heart Sound", fontsize=14, color=HEALTHY_COLOR, pad=14)
    ax.set_xlabel("Time (frames)", fontsize=11)
    ax.set_ylabel("Frequency (bins)", fontsize=11)

    # Unhealthy
    ax = axes[1]
    ax.imshow(unhealthy_log, aspect="auto", origin="lower", cmap=aura_cmap,
              vmin=vmin, vmax=vmax, interpolation="bilinear")
    ax.set_title("Unhealthy Heart Sound", fontsize=14, color=RISK_COLOR, pad=14)
    ax.set_xlabel("Time (frames)", fontsize=11)
    ax.set_ylabel("Frequency (bins)", fontsize=11)

    # Shared colorbar
    cbar = fig.colorbar(im, ax=axes, fraction=0.02, pad=0.04)
    cbar.set_label("Log intensity", fontsize=10, color=ON_SURFACE_MUTED)
    cbar.ax.tick_params(colors=ON_SURFACE_MUTED)

    plt.tight_layout(pad=2.0)
    path = os.path.join(PLOTS_DIR, "spectrogram_comparison_aura.png")
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor=SURFACE)
    plt.close()
    print(f"Saved: {path}")


if __name__ == "__main__":
    os.makedirs(PLOTS_DIR, exist_ok=True)
    plot_training_curves()
    plot_confusion_matrix_and_roc()
    plot_label_examples()
    plot_spectrogram_comparison()
    print(f"\nAll Aura Clinical plots saved to {PLOTS_DIR}/")
