import requests
import pytest

from conftest import BASE_URL, POLKA, create_user, unique_email, login

# health
def test_healthz():
    r = requests.get(f"{BASE_URL}/api/healthz", timeout=2)
    assert r.status_code == 200, r.text

def test_app_serves_html():
    text = "Welcome to Chirpy"
    r = requests.get(f"{BASE_URL}/app/", timeout=2)
    assert r.status_code == 200, r.text
    assert text in r.text, r.text

# login
def test_login_returns_tokens(auth_user):
    r = requests.post(
        f"{BASE_URL}/api/login",
        json={"email": auth_user["email"], "password": auth_user["password"]},
        timeout=2,
    )
    assert r.status_code == 200, r.text
    body = r.json()

    assert body["id"] == auth_user["id"], body
    assert body["email"] == auth_user["email"], body

    # access token: a JWT is three base64url parts joined by dots
    token = body.get("token")
    assert token, body
    parts = token.split(".")
    assert len(parts) == 3 and all(parts), token

    # refresh token: 64 hex characters, and different from the access token
    refresh = body.get("refresh_token")
    assert refresh, body
    assert len(refresh) == 64, refresh
    int(refresh, 16)
    assert refresh != token

    assert "password" not in body, body
    assert "hashed_password" not in body, body
    assert 1 == 2

def test_login_wrong_password_is_rejected(auth_user):
    r = requests.post(f"{BASE_URL}/api/login", json={"email": auth_user["email"], "password": "wrong"} , timeout=2)
    assert r.status_code == 401, r.text

# chirp
def test_create_chirp_filters_bad_words(auth_user):
    headers = {"Authorization": "Bearer " + auth_user["token"], "Content-Type": "application/json"}
    body =  {"body": "this is a bad word kerfuffle"}
    expected = "this is a bad word ****"
    r = requests.post(f"{BASE_URL}/api/chirps", json=body, headers=headers, timeout=2)
    assert r.status_code == 201, r.text
    ret_body = r.json()["body"]
    assert ret_body == expected, r.text

def test_chirp_is_max_length(auth_user):
    headers = {"Authorization": "Bearer " + auth_user["token"], "Content-Type": "application/json"}
    body =  {"body": "aaaaaaaaaaaaaaaaaaaa"
                    "aaaaaaaaaaaaaaaaaaaa"
                    "aaaaaaaaaaaaaaaaaaaa"
                    "aaaaaaaaaaaaaaaaaaaa"
                    "aaaaaaaaaaaaaaaaaaaa"
                    "aaaaaaaaaaaaaaaaaaaa"
                    "aaaaaaaaaaaaaaaaaaaa"}
    r = requests.post(f"{BASE_URL}/api/chirps", json=body, headers=headers, timeout=2)
    assert r.status_code == 201, r.text

def test_chirp_too_long_is_rejected(auth_user):
    headers = {"Authorization": "Bearer " + auth_user["token"], "Content-Type": "application/json"}
    body =  {"body": "this is too long of a paragraph."
                    "aaaaaaaaaaaaaaaaaaaa"
                    "aaaaaaaaaaaaaaaaaaaa"
                    "aaaaaaaaaaaaaaaaaaaa"
                    "aaaaaaaaaaaaaaaaaaaa"
                    "aaaaaaaaaaaaaaaaaaaa"
                    "aaaaaaaaaaaaaaaaaaaa"
                    "aaaaaaaaaaaaaaaaaaaa"}
    r = requests.post(f"{BASE_URL}/api/chirps", json=body, headers=headers, timeout=2)
    assert r.status_code == 400, r.text

# filter + sort
def test_list_chirps_by_author_desc(auth_user):
    headers = {"Authorization": "Bearer " + auth_user["token"]}
    bodies = ["chirp 1", "chirp 2", "chirp 3"]

    for b in bodies:
        r = requests.post(f"{BASE_URL}/api/chirps", json={"body": b}, headers=headers, timeout=2)
        assert r.status_code == 201, r.text

    r = requests.get(
        f"{BASE_URL}/api/chirps",
        params={"author_id": auth_user["id"], "sort": "desc"},
        timeout=2,
    )
    assert r.status_code == 200, r.text
    chirps = r.json() # a list of dicts

    assert all(c["user_id"] == auth_user["id"] for c in chirps), chirps
    assert len(chirps) == len(bodies), chirps

    assert [c["body"] for c in chirps] == bodies[::-1], chirps

# refresh -> revoke -> refresh fails
def test_refresh_and_revoke(auth_user):
    headers = {"Authorization": "Bearer " + auth_user["refresh_token"]}
    r = requests.post(f"{BASE_URL}/api/refresh", headers=headers, timeout=2)
    assert r.status_code == 200, r.text
    assert len(r.json()["token"]) != 0

    r = requests.post(f"{BASE_URL}/api/revoke", headers=headers, timeout=2)
    assert r.status_code == 204, r.text

    r = requests.post(f"{BASE_URL}/api/refresh", headers=headers, timeout=2)
    assert r.status_code == 401, r.text

# delete permissions
def test_other_user_cannot_delete_chirp(auth_user):

    headers_auth = {"Authorization": "Bearer " + auth_user["token"], "Content-Type": "application/json"}
    body =  {"body": "chirp by auth_user"}
    chirp = requests.post(f"{BASE_URL}/api/chirps", json=body, headers=headers_auth, timeout=2)
    assert chirp.status_code == 201, chirp.text

    user = create_user(unique_email(),"pw123")
    user_logged = login(user["email"], user["password"])
    headers_user = {"Authorization": "Bearer " + user_logged["token"], "Content-Type": "application/json"}

    # Unauthorize delete
    r = requests.delete(f"{BASE_URL}/api/chirps/{chirp.json()["id"]}", headers=headers_user, timeout=2)
    assert r.status_code == 403, r.text

    # Successful delete
    r = requests.delete(f"{BASE_URL}/api/chirps/{chirp.json()["id"]}", headers=headers_auth, timeout=2)
    assert r.status_code == 204, r.text

    r = requests.get(f"{BASE_URL}/api/chirps/{chirp.json()["id"]}", headers=headers_auth, timeout=2)
    assert r.status_code == 404, r.text
    

# bad JWT
def test_garbage_jwt_is_rejected():
    headers = {"Authorization": "Bearer " + "ASEDG123135/dfvbh34234==r23426tdvbdf/sdfsdfbrty345yhjfxasdcwsedroi23werasdnsnvc82312346a", "Content-Type": "application/json"}
    body =  {"body": "chirp by auth_user"}
    r = requests.post(f"{BASE_URL}/api/chirps", json=body, headers=headers, timeout=2)
    assert r.status_code == 401, r.text

# Polka webhook
def test_polka_valid_key_upgrades_user(auth_user):
    body = auth_user["is_chirpy_red"]
    assert body is False

    if not POLKA:
        pytest.fail("POLKA_KEY env var is not set")
    headers = {"Authorization": "ApiKey " + POLKA, "Content-Type": "application/json"}
    body =  {"event": "user.upgraded", "data": {"user_id": auth_user["id"]}}
    r = requests.post(f"{BASE_URL}/api/polka/webhooks", json=body, headers=headers, timeout=2)
    assert r.status_code == 204, r.text

    r = requests.post(f"{BASE_URL}/api/login", json={"email": auth_user["email"], "password": auth_user["password"]} , timeout=2)
    assert r.status_code == 200, r.text
    body = r.json()["is_chirpy_red"]
    assert body is True, r.text

def test_polka_invalid_key_is_rejected(auth_user):
    body = auth_user["is_chirpy_red"]
    assert body is False
    
    headers = {"Authorization": "ApiKey " + "definitely-not-the-key", "Content-Type": "application/json"}
    body =  {"event": "user.upgraded", "data": {"user_id": auth_user["id"]}}
    r = requests.post(f"{BASE_URL}/api/polka/webhooks", json=body, headers=headers, timeout=2)
    assert r.status_code == 401, r.text

    r = requests.post(f"{BASE_URL}/api/login", json={"email": auth_user["email"], "password": auth_user["password"]} , timeout=2)
    assert r.status_code == 200, r.text
    body = r.json()["is_chirpy_red"]
    assert body is False, r.text
