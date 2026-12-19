import os
import uuid
import pytest
import requests

BASE_URL = os.getenv("BASE_URL", "http://localhost:8080")
POLKA = os.getenv("POLKA_KEY")
ML_URL = os.getenv("ML_URL", "http://localhost:8000")

def unique_email() -> str:
    return f"user-{uuid.uuid4().hex[:8]}@example.com"

def create_user(email: str, password: str) -> dict:
    r = requests.post(f"{BASE_URL}/api/users", json={"email": email, "password": password}, timeout=2)
    assert r.status_code == 201, r.text
    body = r.json()
    return {"email": email, "password": password, "id": body["id"]}

def login(email: str, password: str) -> dict:
    r = requests.post(f"{BASE_URL}/api/login", json={"email": email, "password": password}, timeout=2)
    assert r.status_code == 200, r.text
    body = r.json()
    return {"id": body["id"], "email": body["email"], "token": body["token"], "refresh_token": body["refresh_token"], "is_chirpy_red": body["is_chirpy_red"]}

@pytest.fixture(scope="session", autouse=True)
def reset_db():
    r = requests.post(f"{BASE_URL}/admin/reset", timeout=2)
    assert r.status_code == 200, r.text

@pytest.fixture
def auth_user() -> dict:
    user = create_user(unique_email(), "pw123")
    return login(user["email"], user["password"])|user
