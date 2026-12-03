"""Shared ML utilities for artifact management, metrics export, and plots."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

ML_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ML_DIR.parent
ROOT_DIR = BACKEND_DIR.parent
DATA_DIR = ROOT_DIR / "data"
ARTIFACTS_DIR = ML_DIR / "artifacts"
PLOTS_DIR = ARTIFACTS_DIR / "plots"


def ensure_artifact_dirs() -> None:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)


def save_metrics(model_name: str, metrics: dict[str, Any]) -> Path:
    """Save structured evaluation metrics to backend/ml/artifacts/<model>_metrics.json."""
    ensure_artifact_dirs()
    out_path = ARTIFACTS_DIR / f"{model_name}_metrics.json"
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    return out_path


def save_confusion_matrix_plot(
    cm: np.ndarray,
    class_names: list[str],
    title: str,
    filename: str,
    figsize: tuple[int, int] = (10, 8),
) -> Path:
    """Render and save a confusion matrix heatmap PNG."""
    ensure_artifact_dirs()
    out_path = PLOTS_DIR / filename
    fig, ax = plt.subplots(figsize=figsize)
    show_annot = len(class_names) <= 25
    sns.heatmap(
        cm,
        annot=show_annot,
        fmt="d" if show_annot else "",
        cmap="Greens",
        xticklabels=class_names,
        yticklabels=class_names,
        ax=ax,
    )
    ax.set_title(title, fontsize=13, fontweight="bold")
    ax.set_xlabel("Predicted Label")
    ax.set_ylabel("True Label")
    plt.xticks(rotation=45, ha="right", fontsize=8 if len(class_names) > 15 else 9)
    plt.yticks(rotation=0, fontsize=8 if len(class_names) > 15 else 9)
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def save_regression_plot(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    title: str,
    filename: str,
) -> Path:
    """Render and save Actual vs Predicted scatter plot for regression."""
    ensure_artifact_dirs()
    out_path = PLOTS_DIR / filename
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.scatter(y_true, y_pred, alpha=0.55, color="#15803d", edgecolors="white", linewidth=0.5)
    min_val = float(min(np.min(y_true), np.min(y_pred)))
    max_val = float(max(np.max(y_true), np.max(y_pred)))
    ax.plot([min_val, max_val], [min_val, max_val], "r--", linewidth=1.5, label="Ideal fit")
    ax.set_title(title, fontsize=13, fontweight="bold")
    ax.set_xlabel("Actual Yield")
    ax.set_ylabel("Predicted Yield")
    ax.legend()
    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path
