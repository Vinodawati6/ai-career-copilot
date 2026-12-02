def register_and_headers(client, email: str, full_name: str = "Test Candidate", password: str = "Secret123!"):
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": full_name, "password": password},
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_root_head_routes(client):
    assert client.get("/").status_code == 200
    assert client.head("/").status_code == 200
    assert client.get("/health").status_code == 200
    assert client.head("/health").status_code == 200


def test_register_login_and_me(client):
    headers = register_and_headers(client, "alice@example.com", "Alice Tester")
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"
    assert me.json()["role"] == "user"

    login = client.post("/api/v1/auth/login", json={"email": "alice@example.com", "password": "Secret123!"})
    assert login.status_code == 200
    assert "access_token" in login.json()


def test_rbac_blocks_non_admin_user_listing(client):
    headers = register_and_headers(client, "bob@example.com", "Bob User")
    resp = client.get("/api/v1/auth/users", headers=headers)
    assert resp.status_code == 403


def test_user_data_isolation(client):
    h1 = register_and_headers(client, "user1@example.com", "User One")
    h2 = register_and_headers(client, "user2@example.com", "User Two")

    app_resp = client.post(
        "/api/v1/applications",
        json={"company_name": "SecretCo", "job_title": "ML Engineer", "status": "Applied"},
        headers=h1,
    )
    assert app_resp.status_code == 201
    app_id = app_resp.json()["id"]

    # User 2 cannot see or delete User 1's application
    list_u2 = client.get("/api/v1/applications", headers=h2)
    assert all(item["id"] != app_id for item in list_u2.json())

    del_u2 = client.delete(f"/api/v1/applications/{app_id}", headers=h2)
    assert del_u2.status_code == 404
