"""Train and evaluate the Plant Disease Detection CNN (EfficientNetB0 / MobileNetV2).

Pipeline features:
- PlantVillage (38 classes) + optional PlantDoc field images
- Stratified 70/15/15 train/val/test split with explicit zero-leakage assertions
- Field-robust augmentations (flip, rotation, zoom, random crop, brightness/contrast, Gaussian noise)
- Two-stage transfer learning: Stage 1 frozen base (1e-3), Stage 2 top-layer fine-tuning (1e-5)
- Label smoothing, balanced class weights, EarlyStopping, ReduceLROnPlateau, ModelCheckpoint
- Held-out test evaluation (accuracy, per-class precision/recall/F1, confusion matrix)
- Exports both .keras and .tflite models + class index + training/confusion plots + metrics JSON
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.utils.class_weight import compute_class_weight

from backend.ml.common import (
    ARTIFACTS_DIR,
    DATA_DIR,
    PLOTS_DIR,
    ensure_artifact_dirs,
    save_confusion_matrix_plot,
    save_metrics,
)
from backend.ml.disease_labels import PLANTDOC_TO_PLANTVILLAGE, PLANTVILLAGE_CLASSES

IMAGE_SIZE = (224, 224)
CROP_PRE_SIZE = (256, 256)
ALLOWED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def _file_md5(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def collect_real_dataset(
    plantvillage_dir: Path,
    plantdoc_dir: Path | None = None,
) -> tuple[list[Path], list[str]]:
    """Collect image paths and harmonized class labels from PlantVillage + optional PlantDoc."""
    paths: list[Path] = []
    labels: list[str] = []

    pv_root = plantvillage_dir
    if (plantvillage_dir / "color").exists():
        pv_root = plantvillage_dir / "color"

    for class_dir in sorted(pv_root.iterdir()):
        if not class_dir.is_dir():
            continue
        cls_name = class_dir.name
        for img_path in class_dir.rglob("*"):
            if img_path.suffix.lower() in ALLOWED_EXTS:
                paths.append(img_path)
                labels.append(cls_name)

    if plantdoc_dir and plantdoc_dir.exists():
        for class_dir in sorted(plantdoc_dir.rglob("*")):
            if not class_dir.is_dir():
                continue
            mapped = PLANTDOC_TO_PLANTVILLAGE.get(class_dir.name.lower().strip())
            if not mapped:
                continue
            for img_path in class_dir.iterdir():
                if img_path.suffix.lower() in ALLOWED_EXTS:
                    paths.append(img_path)
                    labels.append(mapped)

    return paths, labels


def generate_synthetic_leaf_dataset(
    out_dir: Path,
    classes: list[str] | None = None,
    images_per_class: int = 12,
    seed: int = 42,
) -> tuple[list[Path], list[str]]:
    """Generate distinct synthetic leaf pattern images ONLY for pipeline smoke testing."""
    rng = np.random.default_rng(seed)
    target_classes = classes or PLANTVILLAGE_CLASSES
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    labels: list[str] = []

    for cls_idx, cls_name in enumerate(target_classes):
        cls_dir = out_dir / cls_name
        cls_dir.mkdir(parents=True, exist_ok=True)
        is_healthy = "healthy" in cls_name.lower()
        spot_color = (
            (34, 150, 58)
            if is_healthy
            else (
                int(90 + (cls_idx * 37) % 155),
                int(45 + (cls_idx * 23) % 120),
                int(25 + (cls_idx * 19) % 100),
            )
        )
        bg_base = (45 + (cls_idx * 5) % 40, 110 + (cls_idx * 7) % 60, 45)

        for i in range(images_per_class):
            img_path = cls_dir / f"sample_{i:03d}.png"
            if not img_path.exists():
                arr = np.zeros((224, 224, 3), dtype=np.uint8)
                arr[:, :] = bg_base
                noise = rng.integers(-12, 13, size=(224, 224, 3), dtype=np.int16)
                arr = np.clip(arr.astype(np.int16) + noise, 0, 255).astype(np.uint8)
                img = Image.fromarray(arr, mode="RGB")
                draw = ImageDraw.Draw(img)
                # Draw leaf silhouette + class-specific lesion pattern
                draw.ellipse((28, 22, 196, 202), fill=(42, 138, 52), outline=(25, 95, 32), width=3)
                draw.line((112, 26, 112, 198), fill=(72, 168, 78), width=3)
                if not is_healthy:
                    num_spots = 5 + (cls_idx % 7)
                    for _ in range(num_spots):
                        cx = int(rng.integers(55, 170))
                        cy = int(rng.integers(50, 175))
                        r = int(6 + (cls_idx % 5) * 2)
                        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=spot_color)
                img.save(img_path)
            paths.append(img_path)
            labels.append(cls_name)

    return paths, labels


def stratified_split_no_leakage(
    paths: list[Path],
    labels: list[str],
    seed: int = 42,
) -> tuple[list[Path], list[str], list[Path], list[str], list[Path], list[str]]:
    """Split paths 70/15/15 stratified by label and assert zero file overlap."""
    idx = np.arange(len(paths))
    idx_train, idx_temp, y_train, y_temp = train_test_split(
        idx, labels, test_size=0.30, random_state=seed, stratify=labels
    )
    idx_val, idx_test, y_val, y_test = train_test_split(
        idx_temp, y_temp, test_size=0.50, random_state=seed, stratify=y_temp
    )

    p_train = [paths[i] for i in idx_train]
    p_val = [paths[i] for i in idx_val]
    p_test = [paths[i] for i in idx_test]

    s_train = {str(p.resolve()) for p in p_train}
    s_val = {str(p.resolve()) for p in p_val}
    s_test = {str(p.resolve()) for p in p_test}
    assert not (s_train & s_val), "Data leakage detected between train and val splits!"
    assert not (s_train & s_test), "Data leakage detected between train and test splits!"
    assert not (s_val & s_test), "Data leakage detected between val and test splits!"

    return p_train, y_train, p_val, y_val, p_test, y_test


def _build_tf_dataset(
    paths: list[Path],
    label_indices: list[int],
    num_classes: int,
    batch_size: int,
    training: bool,
):
    import tensorflow as tf

    str_paths = [str(p) for p in paths]
    ds = tf.data.Dataset.from_tensor_slices((str_paths, label_indices))

    def _load(path, lbl):
        raw = tf.io.read_file(path)
        img = tf.io.decode_image(raw, channels=3, expand_animations=False)
        img = tf.cast(img, tf.float32)
        target_hw = CROP_PRE_SIZE if training else IMAGE_SIZE
        img = tf.image.resize(img, target_hw)
        if training:
            img = tf.image.random_crop(img, size=[IMAGE_SIZE[0], IMAGE_SIZE[1], 3])
            img = tf.clip_by_value(
                img + tf.random.normal(tf.shape(img), mean=0.0, stddev=6.0),
                0.0,
                255.0,
            )
        one_hot = tf.one_hot(lbl, depth=num_classes)
        return img, one_hot

    if training:
        ds = ds.shuffle(buffer_size=min(len(paths), 2048), reshuffle_each_iteration=True)
    ds = ds.map(_load, num_parallel_calls=tf.data.AUTOTUNE)
    ds = ds.batch(batch_size).prefetch(tf.data.AUTOTUNE)
    return ds


def build_disease_model(num_classes: int, backbone: str = "efficientnetb0"):
    import tensorflow as tf
    from tensorflow.keras import layers

    inputs = tf.keras.Input(shape=(224, 224, 3), name="leaf_image")
    aug = tf.keras.Sequential(
        [
            layers.RandomFlip("horizontal_and_vertical"),
            layers.RandomRotation(0.15),
            layers.RandomZoom(0.15),
            layers.RandomBrightness(0.15, value_range=(0, 255)),
            layers.RandomContrast(0.15),
        ],
        name="field_augmentation",
    )(inputs)

    if backbone == "mobilenetv2":
        x = layers.Rescaling(1.0 / 127.5, offset=-1.0, name="mobilenet_rescale")(aug)
        try:
            base = tf.keras.applications.MobileNetV2(
                include_top=False, weights="imagenet", input_shape=(224, 224, 3)
            )
            weights_used = "imagenet"
        except Exception:
            base = tf.keras.applications.MobileNetV2(
                include_top=False, weights=None, input_shape=(224, 224, 3)
            )
            weights_used = "random_init_offline"
    else:
        # EfficientNetB0 has internal rescaling expecting [0, 255]
        x = aug
        try:
            base = tf.keras.applications.EfficientNetB0(
                include_top=False, weights="imagenet", input_shape=(224, 224, 3)
            )
            weights_used = "imagenet"
        except Exception:
            base = tf.keras.applications.EfficientNetB0(
                include_top=False, weights=None, input_shape=(224, 224, 3)
            )
            weights_used = "random_init_offline"

    base.trainable = False
    features = base(x, training=False)
    pooled = layers.GlobalAveragePooling2D(name="gap")(features)
    dropped = layers.Dropout(0.35, name="head_dropout")(pooled)
    outputs = layers.Dense(num_classes, activation="softmax", name="predictions")(dropped)

    model = tf.keras.Model(inputs=inputs, outputs=outputs, name=f"kisanmitra_{backbone}")
    return model, base, weights_used


def _save_training_curves(h1: dict[str, list[float]], h2: dict[str, list[float]]) -> Path:
    ensure_artifact_dirs()
    out_path = PLOTS_DIR / "disease_training_curves.png"
    acc = h1.get("accuracy", []) + h2.get("accuracy", [])
    val_acc = h1.get("val_accuracy", []) + h2.get("val_accuracy", [])
    loss = h1.get("loss", []) + h2.get("loss", [])
    val_loss = h1.get("val_loss", []) + h2.get("val_loss", [])

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    axes[0].plot(acc, label="Train Acc")
    axes[0].plot(val_acc, label="Val Acc")
    if h1.get("accuracy"):
        axes[0].axvline(len(h1["accuracy"]) - 1, color="gray", linestyle="--", label="Fine-tune start")
    axes[0].set_title("Disease Model Accuracy")
    axes[0].set_xlabel("Epoch")
    axes[0].legend()

    axes[1].plot(loss, label="Train Loss")
    axes[1].plot(val_loss, label="Val Loss")
    if h1.get("loss"):
        axes[1].axvline(len(h1["loss"]) - 1, color="gray", linestyle="--", label="Fine-tune start")
    axes[1].set_title("Disease Model Loss")
    axes[1].set_xlabel("Epoch")
    axes[1].legend()

    plt.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def train_disease_model(
    plantvillage_dir: Path | None = None,
    plantdoc_dir: Path | None = None,
    backbone: str = "efficientnetb0",
    stage1_epochs: int = 8,
    stage2_epochs: int = 8,
    batch_size: int = 32,
    allow_synthetic: bool = False,
    seed: int = 42,
) -> dict[str, Any]:
    import tensorflow as tf

    tf.keras.utils.set_random_seed(seed)
    ensure_artifact_dirs()

    pv_dir = plantvillage_dir or (DATA_DIR / "plantvillage")
    pd_dir = plantdoc_dir or (DATA_DIR / "plantdoc")

    if pv_dir.exists() and any(pv_dir.iterdir()):
        paths, labels = collect_real_dataset(pv_dir, pd_dir if pd_dir.exists() else None)
        dataset_source = "plantvillage+plantdoc" if pd_dir.exists() else "plantvillage"
    elif allow_synthetic:
        synth_dir = DATA_DIR / "synthetic_plantvillage"
        paths, labels = generate_synthetic_leaf_dataset(
            synth_dir, classes=PLANTVILLAGE_CLASSES, images_per_class=14, seed=seed
        )
        dataset_source = "synthetic_smoke_test"
    else:
        raise FileNotFoundError(
            "PlantVillage dataset not found under data/plantvillage/. "
            "Run `python scripts/download_datasets.py --disease` or pass --allow-synthetic."
        )

    class_names = sorted(set(labels))
    class_to_idx = {name: i for i, name in enumerate(class_names)}

    p_train, y_train_str, p_val, y_val_str, p_test, y_test_str = stratified_split_no_leakage(
        paths, labels, seed=seed
    )
    y_train_idx = [class_to_idx[s] for s in y_train_str]
    y_val_idx = [class_to_idx[s] for s in y_val_str]
    y_test_idx = [class_to_idx[s] for s in y_test_str]

    weights_arr = compute_class_weight(
        class_weight="balanced",
        classes=np.arange(len(class_names)),
        y=np.array(y_train_idx),
    )
    class_weights = {int(i): float(w) for i, w in enumerate(weights_arr)}

    train_ds = _build_tf_dataset(p_train, y_train_idx, len(class_names), batch_size, training=True)
    val_ds = _build_tf_dataset(p_val, y_val_idx, len(class_names), batch_size, training=False)
    test_ds = _build_tf_dataset(p_test, y_test_idx, len(class_names), batch_size, training=False)

    model, base_model, weights_used = build_disease_model(len(class_names), backbone=backbone)
    loss_fn = tf.keras.losses.CategoricalCrossentropy(label_smoothing=0.1)

    ckpt_path = ARTIFACTS_DIR / "disease_model.keras"
    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_accuracy", patience=4, restore_best_weights=True
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.3, patience=2, min_lr=1e-7
        ),
        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(ckpt_path), monitor="val_accuracy", save_best_only=True
        ),
    ]

    # Stage 1: train classification head
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss=loss_fn,
        metrics=["accuracy"],
    )
    hist1 = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=stage1_epochs,
        class_weight=class_weights,
        callbacks=callbacks,
        verbose=1,
    )

    # Stage 2: unfreeze top layers and fine-tune at 1e-5
    base_model.trainable = True
    for layer in base_model.layers[:-30]:
        layer.trainable = False
    for layer in base_model.layers[-30:]:
        if isinstance(layer, tf.keras.layers.BatchNormalization):
            layer.trainable = False

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-5),
        loss=loss_fn,
        metrics=["accuracy"],
    )
    hist2 = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=stage2_epochs,
        class_weight=class_weights,
        callbacks=callbacks,
        verbose=1,
    )

    if ckpt_path.exists():
        model = tf.keras.models.load_model(ckpt_path)
    else:
        model.save(ckpt_path)

    # Export TFLite
    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]
    tflite_bytes = converter.convert()
    tflite_path = ARTIFACTS_DIR / "disease_model.tflite"
    tflite_path.write_bytes(tflite_bytes)

    classes_path = ARTIFACTS_DIR / "disease_classes.json"
    classes_path.write_text(json.dumps(class_names, indent=2), encoding="utf-8")

    # Held-out test evaluation
    probs = model.predict(test_ds, verbose=0)
    y_pred_idx = np.argmax(probs, axis=1)
    y_true_arr = np.array(y_test_idx)

    test_acc = float(accuracy_score(y_true_arr, y_pred_idx))
    report = classification_report(
        y_true_arr,
        y_pred_idx,
        labels=list(range(len(class_names))),
        target_names=class_names,
        output_dict=True,
        zero_division=0,
    )
    cm = confusion_matrix(y_true_arr, y_pred_idx, labels=list(range(len(class_names))))
    cm_plot = save_confusion_matrix_plot(
        cm,
        class_names,
        f"Plant Disease Confusion Matrix ({backbone})",
        "disease_confusion_matrix.png",
        figsize=(16, 14),
    )
    curves_plot = _save_training_curves(hist1.history, hist2.history)

    metrics = {
        "model": "plant_disease_detection",
        "backbone": backbone,
        "weights": weights_used,
        "dataset_source": dataset_source,
        "num_classes": len(class_names),
        "splits": {"train": len(p_train), "val": len(p_val), "test": len(p_test)},
        "leakage_verified": True,
        "test_accuracy": round(test_acc, 4),
        "macro_f1": round(float(report["macro avg"]["f1-score"]), 4),
        "weighted_f1": round(float(report["weighted avg"]["f1-score"]), 4),
        "classification_report": report,
        "keras_path": str(ckpt_path),
        "tflite_path": str(tflite_path),
        "classes_path": str(classes_path),
        "plots": {"confusion_matrix": str(cm_plot), "training_curves": str(curves_plot)},
    }
    save_metrics("disease", metrics)
    return metrics


def main() -> int:
    parser = argparse.ArgumentParser(description="Train Plant Disease Detection CNN")
    parser.add_argument("--plantvillage-dir", type=Path, default=None)
    parser.add_argument("--plantdoc-dir", type=Path, default=None)
    parser.add_argument("--backbone", choices=["efficientnetb0", "mobilenetv2"], default="efficientnetb0")
    parser.add_argument("--stage1-epochs", type=int, default=8)
    parser.add_argument("--stage2-epochs", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--allow-synthetic", action="store_true")
    args = parser.parse_args()

    metrics = train_disease_model(
        plantvillage_dir=args.plantvillage_dir,
        plantdoc_dir=args.plantdoc_dir,
        backbone=args.backbone,
        stage1_epochs=args.stage1_epochs,
        stage2_epochs=args.stage2_epochs,
        batch_size=args.batch_size,
        allow_synthetic=args.allow_synthetic,
    )
    print(
        f"[OK] Plant Disease ({metrics['dataset_source']}, {metrics['backbone']}): "
        f"test_acc={metrics['test_accuracy']:.4f}, macro_f1={metrics['macro_f1']:.4f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
