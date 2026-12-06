"""
Tests for register, login and /auth/me.

Each test uses the `client` fixture from conftest.py (fresh empty database).
Small helper functions keep the tests short and readable.
"""
EMAIL = "test.user@uni-passau.de"
PASSWORD = "correct-horse-123"


def register(client, email=EMAIL, password=PASSWORD):
    # json=... sends a JSON body, like the React front-end will
    return client.post("/auth/register", json={"email": email, "password": password})


def login(client, email=EMAIL, password=PASSWORD):
    # data=... sends FORM fields, which is what OAuth2PasswordRequestForm expects
    return client.post("/auth/login", data={"username": email, "password": password})


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


# ---------- register ----------

def test_register_creates_user(client):
    response = register(client)
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == EMAIL
    assert "id" in body
    # The most important check: no password data ever leaves the API
    assert "password" not in body
    assert "hashed_password" not in body


def test_register_duplicate_email_returns_409(client):
    register(client)
    response = register(client)
    assert response.status_code == 409


def test_register_email_is_case_insensitive(client):
    register(client)
    response = register(client, email=EMAIL.upper())
    assert response.status_code == 409


def test_register_rejects_short_password(client):
    response = register(client, password="short")
    # 422 = "Unprocessable Content": Pydantic validation failed
    assert response.status_code == 422


def test_register_rejects_invalid_email(client):
    response = register(client, email="not-an-email")
    assert response.status_code == 422


# ---------- login ----------

def test_login_returns_token(client):
    register(client)
    response = login(client)
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"].count(".") == 2  # a JWT has 3 parts: x.y.z


def test_login_wrong_password_returns_401(client):
    register(client)
    response = login(client, password="wrong-password")
    assert response.status_code == 401


def test_login_unknown_email_gives_same_error_as_wrong_password(client):
    register(client)
    wrong_password = login(client, password="wrong-password")
    unknown_email = login(client, email="nobody@uni-passau.de")
    assert unknown_email.status_code == 401
    # Identical message: an attacker can't tell which emails exist
    assert unknown_email.json() == wrong_password.json()


# ---------- /auth/me (protected endpoint) ----------

def test_me_with_valid_token(client):
    register(client)
    token = login(client).json()["access_token"]
    response = client.get("/auth/me", headers=auth_header(token))
    assert response.status_code == 200
    assert response.json()["email"] == EMAIL


def test_me_without_token_returns_401(client):
    response = client.get("/auth/me")
    assert response.status_code == 401


def test_me_with_tampered_token_returns_401(client):
    register(client)
    token = login(client).json()["access_token"]
    # Change the first character of the signature (3rd part) to break it
    header, payload, signature = token.split(".")
    new_first = "A" if signature[0] != "A" else "B"
    tampered = f"{header}.{payload}.{new_first}{signature[1:]}"
    response = client.get("/auth/me", headers=auth_header(tampered))
    assert response.status_code == 401
