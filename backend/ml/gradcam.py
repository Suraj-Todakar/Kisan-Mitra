"""Grad-CAM heatmap generation and overlay encoding for plant leaf disease inference."""

from __future__ import annotations

import base64
import io
from typing import Any

import matplotlib
matplotlib.use("Agg")
import numpy as np
from PIL import Image


def _find_backbone_layer(model: Any) -> Any:
    for layer in model.layers:
        if hasattr(layer, "layers") and len(layer.layers) > 10 and "augmentation" not in layer.name:
            return layer
    raise ValueError("Could not locate CNN backbone sub-model for Grad-CAM.")


def _find_last_conv_layer_name(backbone: Any) -> str:
    for layer in reversed(backbone.layers):
        try:
            shape = layer.output.shape
        except Exception:
            continue
        if len(shape) == 4:
            return layer.name
    raise ValueError("Could not locate a 4D convolutional layer inside backbone.")


def compute_gradcam_overlay(
    model: Any,
    rgb_image: Image.Image,
    class_index: int | None = None,
    alpha: float = 0.42,
) -> tuple[np.ndarray, str]:
    """Compute a normalized Grad-CAM heatmap and return (heatmap, base64 PNG overlay)."""
    import tensorflow as tf

    resized = rgb_image.convert("RGB").resize((224, 224))
    img_array = np.asarray(resized, dtype=np.float32)
    batch_tensor = tf.convert_to_tensor(np.expand_dims(img_array, axis=0), dtype=tf.float32)

    backbone = _find_backbone_layer(model)
    last_conv_name = _find_last_conv_layer_name(backbone)

    grad_backbone = tf.keras.Model(
        inputs=backbone.input,
        outputs=[backbone.get_layer(last_conv_name).output, backbone.output],
    )

    x = batch_tensor
    for layer in model.layers:
        if layer.name == "mobilenet_rescale":
            x = layer(x)

    gap_layer = model.get_layer("gap")
    pred_layer = model.get_layer("predictions")

    with tf.GradientTape() as tape:
        conv_outputs, backbone_out = grad_backbone(x, training=False)
        tape.watch(conv_outputs)
        pooled = gap_layer(backbone_out)
        preds = pred_layer(pooled)
        if class_index is None:
            class_index = int(tf.argmax(preds[0]))
        target_score = preds[:, class_index]

    grads = tape.gradient(target_score, conv_outputs)
    if grads is None:
        heatmap = np.zeros((224, 224), dtype=np.float32)
    else:
        pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
        conv_map = conv_outputs[0]
        cam = tf.reduce_sum(conv_map * pooled_grads, axis=-1)
        cam = tf.maximum(cam, 0.0)
        max_val = tf.reduce_max(cam)
        if max_val > 0:
            cam = cam / max_val
        heatmap_small = cam.numpy()
        heatmap = np.asarray(
            Image.fromarray(np.uint8(heatmap_small * 255)).resize((224, 224), Image.BILINEAR),
            dtype=np.float32,
        ) / 255.0

    colormap = matplotlib.colormaps["jet"]
    colored_heatmap = (colormap(heatmap)[:, :, :3] * 255).astype(np.uint8)
    blended = np.clip(
        img_array * (1.0 - alpha) + colored_heatmap.astype(np.float32) * alpha,
        0,
        255,
    ).astype(np.uint8)

    overlay_img = Image.fromarray(blended, mode="RGB")
    buf = io.BytesIO()
    overlay_img.save(buf, format="PNG")
    b64_png = base64.b64encode(buf.getvalue()).decode("ascii")
    return heatmap, f"data:image/png;base64,{b64_png}"
