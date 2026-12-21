def test_register_login_and_me(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Alice",
            "email": "alice_auth@example.com",
            "password": "StrongPassword1!",
            "city": "Bengaluru",
            "delivery_address": "Indiranagar, Bengaluru",
            "diet": "veg",
            "allergens": ["peanut"],
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert "access_token" in data
    assert "password_hash" not in data["user"]
    assert data["user"]["email"] == "alice_auth@example.com"
    assert data["user"]["allergens"] == ["peanut"]

    login = client.post(
        "/api/auth/login",
        json={"email": "alice_auth@example.com", "password": "StrongPassword1!"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["name"] == "Alice"
    assert "password_hash" not in me.json()

    upd = client.put(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
        json={"diet": "jain", "allergens": ["gluten", "dairy"]},
    )
    assert upd.status_code == 200
    assert upd.json()["diet"] == "jain"
    assert set(upd.json()["allergens"]) == {"gluten", "dairy"}


def test_unauthorized_access_blocked(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/cart").status_code == 401
    assert client.get("/api/orders").status_code == 401
    bad_headers = {"Authorization": "Bearer invalid-token"}
    assert client.get("/api/auth/me", headers=bad_headers).status_code == 401


def test_eval_token_endpoint(client):
    resp = client.post(
        "/api/eval/token",
        json={"city": "Mumbai", "diet": "jain", "allergens": ["gluten"]},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["user"]["city"] == "Mumbai"
    assert data["user"]["diet"] == "jain"
    assert "gluten" in data["user"]["allergens"]


def test_bad_login_rejected(client):
    resp = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "wrongpassword"},
    )
    assert resp.status_code == 401
