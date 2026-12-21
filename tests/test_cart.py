from tests.conftest import register_user


def test_cart_add_update_remove_and_clear(client):
    headers, _, _ = register_user(client, "cart_user1@example.com", diet="nonveg", allergens=[])
    client.delete("/api/cart", headers=headers)

    add = client.post("/api/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 1})
    assert add.status_code == 200
    cart = add.json()["cart"]
    assert cart["item_count"] == 1
    assert cart["total_price"] == 343.0

    upd = client.put("/api/cart/items/D0001", headers=headers, json={"quantity": 2})
    assert upd.status_code == 200
    assert upd.json()["cart"]["total_price"] == 686.0

    rem = client.delete("/api/cart/items/D0001", headers=headers)
    assert rem.status_code == 200
    assert rem.json()["cart"]["item_count"] == 0


def test_invalid_dish_and_quantities_rejected(client):
    headers, _, _ = register_user(client, "cart_user2@example.com", diet="nonveg", allergens=[])
    assert client.post("/api/cart/items", headers=headers, json={"dish_id": "D9999", "quantity": 1}).status_code == 400
    assert client.post("/api/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 0}).status_code == 422
    assert client.post("/api/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": -2}).status_code == 422


def test_cannot_mix_restaurants_or_order_from_closed(client, db_session):
    from backend.models import Dish

    headers, _, _ = register_user(client, "cart_user3@example.com", diet="nonveg", allergens=[])
    client.delete("/api/cart", headers=headers)
    r1 = client.post("/api/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 1})
    assert r1.status_code == 200

    other_dish = db_session.query(Dish).filter(Dish.restaurant_id == "R002").first()
    r2 = client.post("/api/cart/items", headers=headers, json={"dish_id": other_dish.id, "quantity": 1})
    assert r2.status_code == 400
    assert "another restaurant" in r2.json()["detail"].lower()

    client.delete("/api/cart", headers=headers)
    closed_dish = db_session.query(Dish).filter(Dish.restaurant_id == "R013").first()
    r_closed = client.post("/api/cart/items", headers=headers, json={"dish_id": closed_dish.id, "quantity": 1})
    assert r_closed.status_code == 400
    assert "closed" in r_closed.json()["detail"].lower()


def test_cart_user_isolation(client):
    h1, _, _ = register_user(client, "iso_user1@example.com", diet="nonveg", allergens=[])
    h2, _, _ = register_user(client, "iso_user2@example.com", diet="nonveg", allergens=[])
    client.delete("/api/cart", headers=h1)
    client.delete("/api/cart", headers=h2)

    client.post("/api/cart/items", headers=h1, json={"dish_id": "D0001", "quantity": 1})
    cart2 = client.get("/api/cart", headers=h2).json()
    assert cart2["item_count"] == 0
    assert client.delete("/api/cart/items/D0001", headers=h2).status_code == 404
