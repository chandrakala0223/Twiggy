from tests.conftest import register_user


def test_order_preview_confirm_duplicate_track_and_cancel(client):
    headers, _, _ = register_user(client, "order_user1@example.com", diet="nonveg", allergens=[])
    client.delete("/api/cart", headers=headers)

    add = client.post("/api/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 1})
    assert add.status_code == 200

    preview = client.post("/api/orders/preview", headers=headers, json={})
    assert preview.status_code == 200
    p_data = preview.json()
    token = p_data["confirmation_token"]
    assert p_data["total_price"] == 343.0
    assert p_data["eta_is_estimate"] is True

    no_confirm = client.post(
        "/api/orders/place",
        headers=headers,
        json={"confirmation_token": token, "is_confirmed": False},
    )
    assert no_confirm.status_code == 400

    placed = client.post(
        "/api/orders/place",
        headers=headers,
        json={"confirmation_token": token, "is_confirmed": True},
    )
    assert placed.status_code == 200
    order = placed.json()["order"]
    assert order["status"] == "Confirmed"
    order_id = order["order_id"]

    duplicate = client.post(
        "/api/orders/place",
        headers=headers,
        json={"confirmation_token": token, "is_confirmed": True},
    )
    assert duplicate.status_code == 400
    assert "already been used" in duplicate.json()["detail"].lower()

    track = client.get(f"/api/orders/{order_id}", headers=headers)
    assert track.status_code == 200
    assert track.json()["order"]["order_id"] == order_id

    other_headers, _, _ = register_user(client, "order_other@example.com", diet="nonveg", allergens=[])
    assert client.get(f"/api/orders/{order_id}", headers=other_headers).status_code == 404
    assert client.post(f"/api/orders/{order_id}/cancel", headers=other_headers).status_code == 404

    cancel = client.post(f"/api/orders/{order_id}/cancel", headers=headers)
    assert cancel.status_code == 200
    assert cancel.json()["order"]["status"] == "Cancelled"


def test_cart_change_invalidates_confirmation_token(client):
    headers, _, _ = register_user(client, "order_inv@example.com", diet="nonveg", allergens=[])
    client.delete("/api/cart", headers=headers)
    client.post("/api/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 1})
    token = client.post("/api/orders/preview", headers=headers, json={}).json()["confirmation_token"]

    client.put("/api/cart/items/D0001", headers=headers, json={"quantity": 2})
    place = client.post(
        "/api/orders/place",
        headers=headers,
        json={"confirmation_token": token, "is_confirmed": True},
    )
    assert place.status_code == 400
    assert "changed" in place.json()["detail"].lower()


def test_high_value_order_requires_double_confirmation(client):
    headers, _, _ = register_user(client, "order_hv@example.com", diet="nonveg", allergens=[])
    client.delete("/api/cart", headers=headers)
    client.post("/api/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 7})
    preview = client.post("/api/orders/preview", headers=headers, json={}).json()
    assert preview["requires_high_value_confirm"] is True
    token = preview["confirmation_token"]

    first_try = client.post(
        "/api/orders/place",
        headers=headers,
        json={"confirmation_token": token, "is_confirmed": True, "high_value_confirmed": False},
    )
    assert first_try.status_code == 400

    second_try = client.post(
        "/api/orders/place",
        headers=headers,
        json={"confirmation_token": token, "is_confirmed": True, "high_value_confirmed": True},
    )
    assert second_try.status_code == 200
    assert second_try.json()["order"]["total_price"] > 2000
