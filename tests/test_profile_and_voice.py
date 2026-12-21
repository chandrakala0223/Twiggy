def test_signup_default_budget_and_other_allergens_enforced(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Maya Budget",
            "email": "maya_budget@example.com",
            "password": "SafePassword1!",
            "city": "Bengaluru",
            "delivery_address": "Indiranagar, Bengaluru",
            "diet": "veg",
            "allergens": ["peanut"],
            "other_allergens": "sesame, mustard; mushroom",
            "default_budget": 300,
        },
    )
    assert reg.status_code == 201, reg.text
    data = reg.json()
    user = data["user"]
    headers = {"Authorization": f"Bearer {data['access_token']}"}
    assert user["default_budget"] == 300
    assert set(["peanut", "sesame", "mustard", "mushroom"]).issubset(set(user["allergens"]))

    me = client.get("/api/auth/me", headers=headers).json()
    assert me["default_budget"] == 300
    assert "sesame" in me["allergens"]
    assert "mustard" in me["allergens"]

    over_budget = client.post("/api/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 1})
    assert over_budget.status_code == 400
    assert "budget" in over_budget.json()["detail"].lower()

    upd = client.put(
        "/api/auth/me",
        headers=headers,
        json={"default_budget": 500, "other_allergens": "celery, sesame"},
    )
    assert upd.status_code == 200
    assert upd.json()["default_budget"] == 500
    assert "celery" in upd.json()["allergens"]

    ok_add = client.post("/api/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 1})
    assert ok_add.status_code == 200

    over_qty = client.put("/api/cart/items/D0001", headers=headers, json={"quantity": 2})
    assert over_qty.status_code == 400
    assert "budget" in over_qty.json()["detail"].lower()


def test_voice_transcribe_requires_auth_and_rejects_empty(client):
    unauth = client.post("/api/voice/transcribe", files={"audio": ("a.webm", b"abc", "audio/webm")})
    assert unauth.status_code == 401

    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Voice User",
            "email": "voice_user@example.com",
            "password": "SafePassword1!",
            "city": "Bengaluru",
            "diet": "veg",
            "default_budget": 400,
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    empty = client.post(
        "/api/voice/transcribe",
        headers=headers,
        files={"audio": ("empty.webm", b"", "audio/webm")},
    )
    assert empty.status_code in (400, 503)
