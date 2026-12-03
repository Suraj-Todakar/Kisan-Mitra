import io
import os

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
from backend.services.chat_service import _build_gemini_payload, _extract_gemini_text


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


def test_multilingual_chat_and_history_persistence(client):
    reg = client.post(
        "/auth/register",
        json={
            "full_name": "Kiran Patel",
            "email": "kiran@farm.in",
            "password": "Password123!",
            "preferred_language": "hi",
            "state": "Karnataka",
            "district": "Mandya",
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Text chat in Hindi
    chat_resp = client.post(
        "/chat",
        headers=headers,
        data={"message": "बारिश में छिड़काव कब करें?", "language": "hi", "session_id": "s1"},
    )
    assert chat_resp.status_code == 200, chat_resp.text
    body = chat_resp.json()
    assert body["language"] == "hi"
    assert body["has_image"] is False
    assert "बारिश" in body["reply"] or "छिड़काव" in body["reply"]

    # Image upload chat in Kannada
    img = Image.fromarray(np.full((128, 128, 3), 100, dtype=np.uint8), mode="RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")

    img_chat = client.post(
        "/chat",
        headers=headers,
        data={"message": "What is wrong with this leaf?", "language": "kn", "session_id": "s1"},
        files={"file": ("leaf.png", buf.getvalue(), "image/png")},
    )
    assert img_chat.status_code == 200, img_chat.text
    assert img_chat.json()["has_image"] is True
    assert img_chat.json()["language"] == "kn"

    # History endpoint returns all 4 turns (2 user + 2 assistant)
    hist = client.get("/chat/history", headers=headers, params={"session_id": "s1"})
    assert hist.status_code == 200
    assert len(hist.json()) == 4


def test_gemini_payload_builder_and_extractor():
    payload = _build_gemini_payload(
        message="Check leaf",
        language="ta",
        farmer_location="Thanjavur, Tamil Nadu",
        image_bytes=b"abc",
        image_mime="image/png",
    )
    sys_text = payload["system_instruction"]["parts"][0]["text"]
    assert "Tamil" in sys_text
    assert "Thanjavur" in sys_text
    assert len(payload["contents"][0]["parts"]) == 2

    extracted = _extract_gemini_text(
        {"candidates": [{"content": {"parts": [{"text": "Apply Neem oil."}]}}]}
    )
    assert extracted == "Apply Neem oil."
