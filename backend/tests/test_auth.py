import os

os.environ["KISANMITRA_TESTING"] = "1"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.core.database import Base, get_db
from backend.core.limiter import limiter
from backend.main import app
from backend.models.history import PredictionHistory
from backend.models.user import User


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
        yield test_client, TestingSessionLocal

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_health_check(client):
    test_client, _ = client
    resp = test_client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["app"] == "KisanMitra"


def test_register_login_profile_and_history(client):
    test_client, SessionLocal = client

    # 1. Register user
    reg_payload = {
        "full_name": "Ramesh Kumar",
        "email": "ramesh@farm.in",
        "password": "StrongPassword123",
        "phone": "+919876543210",
        "preferred_language": "hi",
        "state": "Karnataka",
        "district": "Mandya",
    }
    reg_resp = test_client.post("/auth/register", json=reg_payload)
    assert reg_resp.status_code == 201, reg_resp.text
    reg_data = reg_resp.json()
    assert reg_data["token_type"] == "bearer"
    assert reg_data["user"]["email"] == "ramesh@farm.in"
    assert reg_data["user"]["preferred_language"] == "hi"
    token = reg_data["access_token"]

    # 2. Duplicate registration rejected
    dup_resp = test_client.post("/auth/register", json=reg_payload)
    assert dup_resp.status_code == 409

    # 3. Wrong password rejected
    bad_login = test_client.post(
        "/auth/login", json={"email": "ramesh@farm.in", "password": "wrong"}
    )
    assert bad_login.status_code == 401

    # 4. Valid login works
    login_resp = test_client.post(
        "/auth/login",
        json={"email": "ramesh@farm.in", "password": "StrongPassword123"},
    )
    assert login_resp.status_code == 200
    assert login_resp.json()["user"]["full_name"] == "Ramesh Kumar"

    # 5. Unauthorized /auth/me rejected
    assert test_client.get("/auth/me").status_code == 401
    assert (
        test_client.get("/auth/me", headers={"Authorization": "Bearer invalid.jwt"}).status_code
        == 401
    )

    # 6. Authorized /auth/me and PATCH /auth/me
    headers = {"Authorization": f"Bearer {token}"}
    me_resp = test_client.get("/auth/me", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["state"] == "Karnataka"

    patch_resp = test_client.patch(
        "/auth/me",
        headers=headers,
        json={"preferred_language": "kn", "district": "Mysuru"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["preferred_language"] == "kn"
    assert patch_resp.json()["district"] == "Mysuru"

    # 7. Prediction history query scoped to user
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == "ramesh@farm.in").first()
        db.add(
            PredictionHistory(
                user_id=user.id,
                feature_type="crop",
                input_payload={"N": 90, "P": 42, "K": 43},
                result_payload={"top_crops": [{"crop": "rice", "confidence": 0.94}]},
                confidence=0.94,
            )
        )
        db.commit()

    hist_resp = test_client.get("/auth/history?feature_type=crop", headers=headers)
    assert hist_resp.status_code == 200
    items = hist_resp.json()
    assert len(items) == 1
    assert items[0]["feature_type"] == "crop"
    assert items[0]["confidence"] == 0.94
