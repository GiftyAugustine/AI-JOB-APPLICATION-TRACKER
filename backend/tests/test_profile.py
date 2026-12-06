"""Tests for the skills profile endpoints."""
from tests.test_applications import make_user


def test_skills_start_empty(client):
    headers = make_user(client, "a@uni-passau.de")
    assert client.get("/profile/skills", headers=headers).json() == {"skills": []}


def test_put_replaces_and_dedupes(client):
    headers = make_user(client, "a@uni-passau.de")
    client.put("/profile/skills", json={"skills": ["Python", "Docker"]}, headers=headers)
    response = client.put(
        "/profile/skills", json={"skills": ["FastAPI", "fastapi", " SQL "]}, headers=headers
    )
    assert response.status_code == 200
    # Old list replaced, duplicate removed, whitespace stripped
    assert response.json() == {"skills": ["FastAPI", "SQL"]}


def test_skills_are_per_user(client):
    a = make_user(client, "a@uni-passau.de")
    b = make_user(client, "b@uni-passau.de")
    client.put("/profile/skills", json={"skills": ["Python"]}, headers=a)
    assert client.get("/profile/skills", headers=b).json() == {"skills": []}


def test_skills_require_login(client):
    assert client.get("/profile/skills").status_code == 401


def test_empty_skill_name_rejected(client):
    headers = make_user(client, "a@uni-passau.de")
    response = client.put("/profile/skills", json={"skills": ["   "]}, headers=headers)
    assert response.status_code == 422
