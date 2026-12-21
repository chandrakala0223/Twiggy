import os
import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

TEST_DB_PATH = Path(__file__).resolve().parent / "test_twiggy.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["JWT_SECRET"] = "test-jwt-secret-key-for-pytest-only"
os.environ["GROQ_API_KEY"] = ""

from backend.database import Base, get_db
import backend.database as db_module
import backend.main as main_module
from backend.seed import seed_database


test_engine = create_engine(
    f"sqlite:///{TEST_DB_PATH.as_posix()}",
    connect_args={"check_same_thread": False},
)
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

db_module.engine = test_engine
db_module.SessionLocal = TestSessionLocal
main_module.engine = test_engine
main_module.SessionLocal = TestSessionLocal


def override_get_db():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


main_module.app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    Base.metadata.create_all(bind=test_engine)
    db = TestSessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield
    test_engine.dispose()
    try:
        if TEST_DB_PATH.exists():
            TEST_DB_PATH.unlink()
    except PermissionError:
        pass


@pytest.fixture
def db_session():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="session")
def client():
    with TestClient(main_module.app) as test_client:
        yield test_client


def register_user(client, email, password="Password123!", diet="veg", allergens=None, city="Bengaluru", lat=12.9716, lng=77.5946, address="MG Road, Bengaluru"):
    payload = {
        "name": email.split("@")[0],
        "email": email,
        "password": password,
        "city": city,
        "delivery_address": address,
        "lat": lat,
        "lng": lng,
        "diet": diet,
        "allergens": allergens or [],
    }
    resp = client.post("/api/auth/register", json=payload)
    if resp.status_code == 400 and "already exists" in resp.text:
        resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code in (200, 201), resp.text
    data = resp.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data["user"], data["access_token"]
