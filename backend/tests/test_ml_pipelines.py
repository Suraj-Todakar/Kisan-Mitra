from pathlib import Path
import json
import joblib
import numpy as np
from PIL import Image

from backend.ml.common import ARTIFACTS_DIR, PLOTS_DIR
from backend.ml.train_disease import stratified_split_no_leakage


def test_tabular_artifacts_and_metrics_exist():
    for name in ("crop", "fertilizer", "yield"):
        model_path = ARTIFACTS_DIR / f"{name}_model.joblib"
        metrics_path = ARTIFACTS_DIR / f"{name}_metrics.json"
        assert model_path.exists(), f"Missing {model_path}"
        assert metrics_path.exists(), f"Missing {metrics_path}"

        metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        assert "dataset_source" in metrics
        bundle = joblib.load(model_path)
        assert isinstance(bundle, dict)

    assert (PLOTS_DIR / "crop_confusion_matrix.png").exists()
    assert (PLOTS_DIR / "fertilizer_confusion_matrix.png").exists()
    assert (PLOTS_DIR / "yield_actual_vs_predicted.png").exists()


def test_stratified_split_no_leakage():
    paths = [Path(f"img_{c}_{i}.jpg") for c in range(3) for i in range(20)]
    labels = [f"class_{c}" for c in range(3) for _ in range(20)]
    p_tr, y_tr, p_va, y_va, p_te, y_te = stratified_split_no_leakage(paths, labels, seed=42)
    assert len(p_tr) == 42
    assert len(p_va) == 9
    assert len(p_te) == 9
    assert not (set(p_tr) & set(p_va))
    assert not (set(p_tr) & set(p_te))
    assert not (set(p_va) & set(p_te))


def test_disease_artifacts_and_gradcam_if_trained():
    keras_path = ARTIFACTS_DIR / "disease_model.keras"
    tflite_path = ARTIFACTS_DIR / "disease_model.tflite"
    classes_path = ARTIFACTS_DIR / "disease_classes.json"
    metrics_path = ARTIFACTS_DIR / "disease_metrics.json"

    assert keras_path.exists(), "disease_model.keras not found"
    assert tflite_path.exists(), "disease_model.tflite not found"
    assert classes_path.exists(), "disease_classes.json not found"
    assert metrics_path.exists(), "disease_metrics.json not found"

    import tensorflow as tf
    from backend.ml.gradcam import compute_gradcam_overlay

    classes = json.loads(classes_path.read_text(encoding="utf-8"))
    assert len(classes) == 38

    model = tf.keras.models.load_model(keras_path)
    sample_img = Image.fromarray(np.full((224, 224, 3), 120, dtype=np.uint8), mode="RGB")
    heatmap, b64_overlay = compute_gradcam_overlay(model, sample_img)
    assert heatmap.shape == (224, 224)
    assert b64_overlay.startswith("data:image/png;base64,")

    interpreter = tf.lite.Interpreter(model_path=str(tflite_path))
    interpreter.allocate_tensors()
    input_details = interpreter.get_input_details()
    output_details = interpreter.get_output_details()
    arr = np.full((1, 224, 224, 3), 120.0, dtype=np.float32)
    interpreter.set_tensor(input_details[0]["index"], arr)
    interpreter.invoke()
    out = interpreter.get_tensor(output_details[0]["index"])
    assert out.shape == (1, len(classes))
