"""Generate reproducible Jupyter notebooks in /notebooks for all 4 ML models."""

from __future__ import annotations

from pathlib import Path
import nbformat as nbf

ROOT_DIR = Path(__file__).resolve().parent.parent
NOTEBOOKS_DIR = ROOT_DIR / "notebooks"


def _make_nb(cells: list[tuple[str, str]]) -> nbf.NotebookNode:
    nb = nbf.v4.new_notebook()
    nb.cells = [
        nbf.v4.new_markdown_cell(src) if kind == "md" else nbf.v4.new_code_cell(src)
        for kind, src in cells
    ]
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    return nb


def build_all_notebooks() -> list[Path]:
    NOTEBOOKS_DIR.mkdir(parents=True, exist_ok=True)
    specs: dict[str, list[tuple[str, str]]] = {
        "01_crop_recommendation.ipynb": [
            (
                "md",
                "# 01 — Crop Recommendation (RandomForest vs XGBoost)\n"
                "Trains and compares RandomForest and XGBoost on `N, P, K, temperature, humidity, ph, rainfall` "
                "using 5-fold stratified CV and held-out test evaluation.",
            ),
            (
                "code",
                "import sys\nfrom pathlib import Path\n\n"
                "ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()\n"
                "sys.path.insert(0, str(ROOT))\n\n"
                "from backend.ml.train_crop import train_crop_model\n\n"
                "# Set allow_synthetic=False when Kaggle Crop_recommendation.csv is downloaded under data/crop_recommendation/\n"
                "metrics = train_crop_model(allow_synthetic=True)\n"
                "print('Dataset source:', metrics['dataset_source'])\n"
                "print('Selected model:', metrics['selected_model'])\n"
                "print('Candidate results:', metrics['candidates'])\n",
            ),
            (
                "code",
                "from IPython.display import Image, display\n"
                "display(Image(filename=metrics['plot_path']))\n",
            ),
        ],
        "02_fertilizer_suggestion.ipynb": [
            (
                "md",
                "# 02 — Fertilizer Suggestion Model\n"
                "Trains a scikit-learn preprocessing + RandomForest pipeline on soil type, crop type, "
                "and NPK/moisture/weather features.",
            ),
            (
                "code",
                "import sys\nfrom pathlib import Path\n\n"
                "ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()\n"
                "sys.path.insert(0, str(ROOT))\n\n"
                "from backend.ml.train_fertilizer import train_fertilizer_model\n\n"
                "metrics = train_fertilizer_model(allow_synthetic=True)\n"
                "print('Dataset source:', metrics['dataset_source'])\n"
                "print('Test accuracy:', metrics['test_accuracy'], 'Macro F1:', metrics['test_macro_f1'])\n",
            ),
            (
                "code",
                "from IPython.display import Image, display\n"
                "display(Image(filename=metrics['plot_path']))\n",
            ),
        ],
        "03_crop_yield_prediction.ipynb": [
            (
                "md",
                "# 03 — Crop Yield Prediction (Gradient Boosting)\n"
                "Trains `HistGradientBoostingRegressor` on State, District, Crop, Season, and Area, "
                "reporting **R²**, **MAE**, and **RMSE**.",
            ),
            (
                "code",
                "import sys\nfrom pathlib import Path\n\n"
                "ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()\n"
                "sys.path.insert(0, str(ROOT))\n\n"
                "from backend.ml.train_yield import train_yield_model\n\n"
                "metrics = train_yield_model(allow_synthetic=True)\n"
                "print('Dataset source:', metrics['dataset_source'])\n"
                "print(f\"R2={metrics['r2']:.4f}, MAE={metrics['mae']:.4f}, RMSE={metrics['rmse']:.4f}\")\n",
            ),
            (
                "code",
                "from IPython.display import Image, display\n"
                "display(Image(filename=metrics['plot_path']))\n",
            ),
        ],
        "04_plant_disease_detection.ipynb": [
            (
                "md",
                "# 04 — Plant Disease Detection (EfficientNetB0 + Grad-CAM + TFLite)\n"
                "- PlantVillage (38 classes) + optional PlantDoc field images\n"
                "- Stratified 70/15/15 split with zero leakage verification\n"
                "- Field augmentations (flip, rotation, zoom, brightness/contrast, random crop, noise)\n"
                "- Stage 1 frozen-base head training + Stage 2 top-layer fine-tuning (`1e-5`)\n"
                "- Label smoothing, class weights, EarlyStopping, ReduceLROnPlateau, ModelCheckpoint\n"
                "- Exports `.keras` and `.tflite` + confusion matrix & training curves",
            ),
            (
                "code",
                "import sys\nfrom pathlib import Path\n\n"
                "ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()\n"
                "sys.path.insert(0, str(ROOT))\n\n"
                "from backend.ml.train_disease import train_disease_model\n\n"
                "# Set stage1_epochs=10, stage2_epochs=10 and allow_synthetic=False on full PlantVillage + PlantDoc\n"
                "metrics = train_disease_model(\n"
                "    backbone='efficientnetb0',\n"
                "    stage1_epochs=2,\n"
                "    stage2_epochs=2,\n"
                "    batch_size=32,\n"
                "    allow_synthetic=True,\n"
                ")\n"
                "print('Dataset source:', metrics['dataset_source'])\n"
                "print('Test accuracy:', metrics['test_accuracy'], 'Macro F1:', metrics['macro_f1'])\n",
            ),
            (
                "code",
                "from IPython.display import Image, display\n"
                "display(Image(filename=metrics['plots']['training_curves']))\n"
                "display(Image(filename=metrics['plots']['confusion_matrix']))\n",
            ),
        ],
    }

    written: list[Path] = []
    for filename, cells in specs.items():
        path = NOTEBOOKS_DIR / filename
        nbf.write(_make_nb(cells), path)
        written.append(path)
    return written


if __name__ == "__main__":
    paths = build_all_notebooks()
    for p in paths:
        print(f"Generated {p}")
