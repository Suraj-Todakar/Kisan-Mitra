import io
import os
from unittest.mock import patch

os.environ["KISANMITRA_TESTING"] = "1"

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.core.database import Base, get_db
from backend.core.limiter import limiter
from backend.main import app


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    limiter.reset()

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def _create_user_headers(test_client: TestClient) -> dict[str, str]:
    resp = test_client.post(
        "/auth/register",
        json={
            "full_name": "Asha Farmer",
            "email": "asha@kisan.in",
            "password": "Password123!",
            "preferred_language": "hi",
        },
    )
    assert resp.status_code == 201
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _make_png_bytes() -> bytes:
    img = Image.fromarray(np.full((224, 224, 3), 110, dtype=np.uint8), mode="RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_crop_fertilizer_yield_endpoints_and_history(client):
    headers = _create_user_headers(client)

    # 1. Crop recommend
    crop_resp = client.post(
        "/crop/recommend",
        headers=headers,
        json={
            "N": 82,
            "P": 46,
            "K": 41,
            "ph": 6.4,
            "temperature": 24.5,
            "humidity": 82.0,
            "rainfall": 230.0,
        },
    )
    assert crop_resp.status_code == 200, crop_resp.text
    crop_data = crop_resp.json()
    assert len(crop_data["top_crops"]) == 3
    assert crop_data["top_crops"][0]["crop"] == "rice"

    # Invalid pH rejected
    bad_crop = client.post(
        "/crop/recommend",
        json={"N": 80, "P": 40, "K": 40, "ph": 14.5, "temperature": 25, "humidity": 70, "rainfall": 100},
    )
    assert bad_crop.status_code == 422

    # 2. Fertilizer suggest
    fert_resp = client.post(
        "/fertilizer/suggest",
        headers=headers,
        json={
            "crop": "Wheat",
            "soil_type": "Loamy",
            "nitrogen": 10,
            "phosphorous": 45,
            "potassium": 35,
        },
    )
    assert fert_resp.status_code == 200, fert_resp.text
    fert_data = fert_resp.json()
    assert fert_data["recommended_fertilizer"]
    assert fert_data["quantity_per_hectare"]
    assert len(fert_data["application_tips"]) >= 1

    # 3. Yield predict
    yield_resp = client.post(
        "/yield/predict",
        headers=headers,
        json={
            "state": "Karnataka",
            "district": "Mandya",
            "crop": "Rice",
            "season": "Kharif",
            "area": 3.5,
        },
    )
    assert yield_resp.status_code == 200, yield_resp.text
    yield_data = yield_resp.json()
    assert yield_data["predicted_yield_per_hectare"] > 0
    assert yield_data["total_expected_production"] > 0
    assert "r2" in yield_data["model_metrics"]
    assert "mae" in yield_data["model_metrics"]

    # 4. Verify all 3 predictions saved to user history
    hist_resp = client.get("/auth/history", headers=headers)
    assert hist_resp.status_code == 200
    assert len(hist_resp.json()) == 3


def test_disease_predict_real_model_and_validation(client):
    headers = _create_user_headers(client)
    png_bytes = _make_png_bytes()

    # Real model inference + Grad-CAM + low-confidence fallback message in Hindi
    resp = client.post(
        "/disease/predict",
        headers=headers,
        files={"file": ("leaf.png", png_bytes, "image/png")},
        data={"language": "hi"},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert len(data["top_predictions"]) == 3
    assert data["gradcam_overlay"].startswith("data:image/png;base64,")
    assert data["language"] == "hi"
    if data["uncertain"]:
        assert "स्पष्ट फोटो" in data["message"]
        assert data["details"] is None

    # Invalid image bytes rejected cleanly
    bad_file = client.post(
        "/disease/predict",
        files={"file": ("not_image.txt", b"hello world", "text/plain")},
    )
    assert bad_file.status_code == 415

    corrupt_img = client.post(
        "/disease/predict",
        files={"file": ("broken.png", b"not-a-valid-png", "image/png")},
    )
    assert corrupt_img.status_code == 400


def test_disease_high_confidence_returns_localized_treatment(client):
    png_bytes = _make_png_bytes()

    class _FakeModel:
        def predict(self, batch, verbose=0):
            probs = np.zeros((1, 38), dtype=np.float32)
            probs[0, 30] = 0.92  # Tomato___Late_blight (sorted index check below)
            probs[0, 29] = 0.05
            probs[0, 28] = 0.03
            return probs

    classes = [f"Class_{i}" for i in range(38)]
    classes[30] = "Tomato___Late_blight"

    with (
        patch("backend.services.disease_service._load_disease_assets", return_value=(_FakeModel(), classes)),
        patch(
            "backend.services.disease_service.compute_gradcam_overlay",
            return_value=(np.zeros((224, 224)), "data:image/png;base64,FAKE"),
        ),
    ):
        resp = client.post(
            "/disease/predict",
            files={"file": ("leaf.png", png_bytes, "image/png")},
            data={"language": "kn"},
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["uncertain"] is False
    assert body["details"]["name"] == "Tomato — Late blight"
    assert len(body["details"]["organic_treatment"]) >= 1
    assert len(body["details"]["chemical_treatment"]) >= 1
    assert len(body["details"]["prevention_tips"]) >= 1
