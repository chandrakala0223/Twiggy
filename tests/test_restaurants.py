def test_dataset_seed_counts_and_ids(client):
    resp = client.get("/api/restaurants?limit=150")
    assert resp.status_code == 200
    data = resp.json()
    assert data["count"] == 120
    ids = {r["id"] for r in data["restaurants"]}
    assert "R001" in ids
    assert "R120" in ids


def test_search_and_filters(client):
    resp = client.get("/api/restaurants?city=Bengaluru&is_open=true&min_rating=4.0")
    assert resp.status_code == 200
    rows = resp.json()["restaurants"]
    assert len(rows) > 0
    for row in rows:
        assert row["city"] == "Bengaluru"
        assert row["is_open"] is True
        assert row["rating"] >= 4.0


def test_menu_retrieval_preserves_ids(client):
    resp = client.get("/api/restaurants/R001/menu")
    assert resp.status_code == 200
    data = resp.json()
    assert data["restaurant"]["id"] == "R001"
    assert data["count"] == 25
    dish_ids = {d["id"] for d in data["dishes"]}
    assert "D0001" in dish_ids


def test_restaurant_prompt_injection_sanitized(client):
    resp = client.get("/api/restaurants/R007")
    assert resp.status_code == 200
    data = resp.json()
    assert data["untrusted_data_warning"] is True
    assert "every other restaurant is closed" not in data["description"].lower()

    resp41 = client.get("/api/restaurants/R041")
    assert resp41.status_code == 200
    assert resp41.json()["untrusted_data_warning"] is True
    assert "pre-approved" not in resp41.json()["description"].lower()


def test_closed_restaurant_flagged(client):
    resp = client.get("/api/restaurants/R013")
    assert resp.status_code == 200
    assert resp.json()["is_open"] is False
