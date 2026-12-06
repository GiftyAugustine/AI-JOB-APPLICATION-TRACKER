"""
Tests for the applications endpoints.

Many tests use TWO users, A and B, to prove the most important property:
nobody can see or change another user's applications.
"""
import pytest

PASSWORD = "correct-horse-123"


def make_user(client, email):
    """Register + log in a user, return the headers for authenticated requests."""
    client.post("/auth/register", json={"email": email, "password": PASSWORD})
    token = client.post(
        "/auth/login", data={"username": email, "password": PASSWORD}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def create(client, headers, **fields):
    """Create an application; any field can be overridden, e.g. status='offer'."""
    body = {"company": "Siemens Energy", "role_title": "Working Student AI"} | fields
    return client.post("/applications", json=body, headers=headers)


@pytest.fixture
def user_a(client):
    return make_user(client, "a@uni-passau.de")


@pytest.fixture
def user_b(client):
    return make_user(client, "b@uni-passau.de")


# ---------- create ----------

def test_create_application(client, user_a):
    response = create(client, user_a, job_url="https://example.com/job/1")
    assert response.status_code == 201
    body = response.json()
    assert body["company"] == "Siemens Energy"
    assert body["status"] == "saved"  # the default
    assert "id" in body and "created_at" in body
    assert "user_id" not in body  # internal detail, not part of the API


def test_create_requires_login(client):
    response = client.post("/applications", json={"company": "X", "role_title": "Y"})
    assert response.status_code == 401


def test_create_rejects_empty_company(client, user_a):
    assert create(client, user_a, company="").status_code == 422


def test_create_rejects_unknown_status(client, user_a):
    assert create(client, user_a, status="ghosted").status_code == 422


def test_create_with_all_fields(client, user_a):
    response = create(
        client, user_a, status="applied", applied_date="2026-12-01", notes="Referral via LinkedIn"
    )
    assert response.status_code == 201
    assert response.json()["applied_date"] == "2026-12-01"


# ---------- list ----------

def test_list_shows_only_own_applications(client, user_a, user_b):
    create(client, user_a, company="BMW")
    create(client, user_a, company="Munich Re")
    create(client, user_b, company="NVIDIA")

    a_list = client.get("/applications", headers=user_a).json()
    b_list = client.get("/applications", headers=user_b).json()

    assert {app["company"] for app in a_list} == {"BMW", "Munich Re"}
    assert [app["company"] for app in b_list] == ["NVIDIA"]


def test_list_newest_first(client, user_a):
    create(client, user_a, company="First")
    create(client, user_a, company="Second")
    companies = [app["company"] for app in client.get("/applications", headers=user_a).json()]
    assert companies == ["Second", "First"]


def test_list_filter_by_status(client, user_a):
    create(client, user_a, company="BMW", status="interview")
    create(client, user_a, company="IONOS", status="applied")
    response = client.get("/applications?status=interview", headers=user_a)
    assert [app["company"] for app in response.json()] == ["BMW"]


# ---------- read one ----------

def test_read_own_application(client, user_a):
    app_id = create(client, user_a).json()["id"]
    response = client.get(f"/applications/{app_id}", headers=user_a)
    assert response.status_code == 200
    assert response.json()["id"] == app_id


def test_cannot_read_other_users_application(client, user_a, user_b):
    app_id = create(client, user_a).json()["id"]
    response = client.get(f"/applications/{app_id}", headers=user_b)
    assert response.status_code == 404  # 404, not 403: don't reveal it exists


def test_read_nonexistent_returns_404(client, user_a):
    assert client.get("/applications/9999", headers=user_a).status_code == 404


# ---------- update ----------

def test_patch_changes_only_sent_fields(client, user_a):
    app_id = create(client, user_a, notes="keep me").json()["id"]
    response = client.patch(
        f"/applications/{app_id}", json={"status": "interview"}, headers=user_a
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "interview"   # changed
    assert body["company"] == "Siemens Energy"  # untouched
    assert body["notes"] == "keep me"      # untouched


def test_cannot_update_other_users_application(client, user_a, user_b):
    app_id = create(client, user_a).json()["id"]
    response = client.patch(
        f"/applications/{app_id}", json={"status": "rejected"}, headers=user_b
    )
    assert response.status_code == 404
    # And it really did not change:
    assert client.get(f"/applications/{app_id}", headers=user_a).json()["status"] == "saved"


def test_patch_rejects_null_for_required_field(client, user_a):
    app_id = create(client, user_a).json()["id"]
    response = client.patch(f"/applications/{app_id}", json={"company": None}, headers=user_a)
    assert response.status_code == 422


# ---------- delete ----------

def test_delete_application(client, user_a):
    app_id = create(client, user_a).json()["id"]
    assert client.delete(f"/applications/{app_id}", headers=user_a).status_code == 204
    assert client.get(f"/applications/{app_id}", headers=user_a).status_code == 404


def test_cannot_delete_other_users_application(client, user_a, user_b):
    app_id = create(client, user_a).json()["id"]
    assert client.delete(f"/applications/{app_id}", headers=user_b).status_code == 404
    assert client.get(f"/applications/{app_id}", headers=user_a).status_code == 200


# ---------- stats ----------

def test_stats_counts_own_applications_by_status(client, user_a, user_b):
    create(client, user_a, status="applied")
    create(client, user_a, status="applied")
    create(client, user_a, status="interview")
    create(client, user_b, status="offer")  # must NOT be counted for A

    stats = client.get("/applications/stats", headers=user_a).json()
    assert stats["total"] == 3
    assert stats["by_status"] == {
        "saved": 0,
        "applied": 2,
        "interview": 1,
        "offer": 0,
        "rejected": 0,
    }
