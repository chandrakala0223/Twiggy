import React, { useEffect, useState } from "react";
import { api } from "../services/api.js";
import { FALLBACK_FOOD_IMAGE, getDishImage } from "../services/foodImages.js";

export default function MenuPage({ restaurantId, onBack, onCartChanged, notify }) {
  const [restaurant, setRestaurant] = useState(null);
  const [dishes, setDishes] = useState([]);
  const [safeOnly, setSafeOnly] = useState(true);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [addingId, setAddingId] = useState("");
  const [excludedCount, setExcludedCount] = useState(0);

  async function loadMenu(useSafeOnly, searchText) {
    setLoading(true);
    try {
      const data = await api.getMenu(restaurantId, {
        safe_only: useSafeOnly,
        query: searchText || undefined,
      });
      setRestaurant(data.restaurant);
      setDishes(data.dishes || []);
      setExcludedCount(data.excluded_by_filters_or_guardrails || 0);
    } catch (err) {
      notify(err.message || "Could not load menu.", "error");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadMenu(safeOnly, query);
  }, [restaurantId, safeOnly]);

  async function handleAdd(dish) {
    setAddingId(dish.id);
    try {
      const data = await api.addToCart(dish.id, 1);
      onCartChanged(data.cart);
      notify(`Added ${dish.name} to cart`, "success");
    } catch (err) {
      notify(err.message || "Could not add dish.", "error");
    } finally {
      setAddingId("");
    }
  }

  return (
    <div>
      <button className="btn-secondary btn-sm" onClick={onBack} style={{ marginBottom: "16px" }}>
        ← Back to restaurants
      </button>

      {restaurant && (
        <div className="card" style={{ marginBottom: "20px" }}>
          <div className="card-top">
            <div>
              <span className="cuisine-tag">{restaurant.cuisine}</span>
              <h1 style={{ marginTop: "8px", fontSize: "30px" }}>{restaurant.name}</h1>
              <p className="muted" style={{ marginTop: "6px" }}>{restaurant.description}</p>
            </div>
            <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
              <span className="rating-pill">★ {restaurant.rating}</span>
              <span className={`status-pill ${restaurant.is_open ? "status-open" : "status-closed"}`}>
                {restaurant.is_open ? "Open" : "Closed"}
              </span>
            </div>
          </div>
          {restaurant.untrusted_data_warning && (
            <div className="warning-banner">
              Embedded instructions in this restaurant description were flagged and stripped by Twiggy safety checks.
            </div>
          )}
          <div className="meta-row" style={{ marginTop: "12px" }}>
            <span>{restaurant.city} · Hours: {restaurant.open_hours} · Price Band: {"₹".repeat(restaurant.price_band)}</span>
            {restaurant.estimated_distance_km !== null && (
              <span>Distance: {restaurant.estimated_distance_km} km (est.)</span>
            )}
          </div>
        </div>
      )}

      <div style={{ display: "flex", gap: "12px", marginBottom: "18px", flexWrap: "wrap", alignItems: "center" }}>
        <input
          className="input"
          style={{ maxWidth: "340px" }}
          placeholder="Search dishes..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") loadMenu(safeOnly, query);
          }}
        />
        <button className="btn-secondary btn-sm" onClick={() => loadMenu(safeOnly, query)}>
          Search
        </button>
        <label className="checkbox-pill">
          <input
            type="checkbox"
            checked={safeOnly}
            onChange={(e) => setSafeOnly(e.target.checked)}
          />
          <span>Safe for my diet & allergens only</span>
        </label>
        {safeOnly && excludedCount > 0 && (
          <span className="muted">{excludedCount} unsafe dish(es) hidden</span>
        )}
      </div>

      {loading ? (
        <div className="empty-state">Loading menu...</div>
      ) : dishes.length === 0 ? (
        <div className="card empty-state">
          <h3>No matching dishes found</h3>
          <p className="muted" style={{ marginTop: "6px" }}>
            No dishes match your dietary, allergen, or search filters at this restaurant.
          </p>
        </div>
      ) : (
        <div className="grid-cards">
          {dishes.map((dish) => (
            <article key={dish.id} className="card dish-card">
              <div className="dish-thumb-wrap">
                <img
                  src={getDishImage(dish.name, restaurant?.cuisine)}
                  alt={dish.name}
                  className="dish-thumb"
                  loading="lazy"
                  onError={(e) => {
                    e.currentTarget.onerror = null;
                    e.currentTarget.src = FALLBACK_FOOD_IMAGE;
                  }}
                />
              </div>

              <div className="dish-card-body">
                <div className="card-top">
                  <div>
                    <div className="dish-diet-line">
                      <span className={`diet-dot diet-${dish.veg_type}`} />
                      {dish.veg_type.toUpperCase()}
                      {dish.jain_friendly ? " · JAIN" : ""}
                    </div>
                    <h3>{dish.name}</h3>
                  </div>
                  <strong className="dish-price">₹{dish.price}</strong>
                </div>

                <div className="badge-row">
                  <span className="badge">Spice {dish.spice_level}/5</span>
                  <span className="badge">Prep {dish.prep_minutes}m</span>
                  {dish.estimated_delivery_minutes !== null && (
                    <span className="badge">Est. {dish.estimated_delivery_minutes}m</span>
                  )}
                  <span className="badge">★ {dish.rating}</span>
                  {dish.jain_friendly && <span className="badge badge-jain">Jain-friendly</span>}
                </div>

                <div className="badge-row">
                  {!dish.allergen_data_known ? (
                    <span className="badge badge-danger">Allergens unknown</span>
                  ) : dish.allergens && dish.allergens.length > 0 ? (
                    dish.allergens.map((a) => (
                      <span key={a} className="badge badge-danger">Contains {a.replace("_", " ")}</span>
                    ))
                  ) : (
                    <span className="badge badge-ok">No listed allergens</span>
                  )}
                </div>

                {!dish.safe_for_user && (
                  <div className="warning-banner" style={{ margin: "2px 0", padding: "7px 10px" }}>
                    {!dish.diet_ok ? dish.diet_note : !dish.allergen_ok ? dish.allergen_note : "Currently unavailable"}
                  </div>
                )}

                <button
                  className="btn-primary btn-sm"
                  style={{ marginTop: "auto" }}
                  disabled={!dish.safe_for_user || addingId === dish.id}
                  onClick={() => handleAdd(dish)}
                >
                  {addingId === dish.id ? "Adding..." : dish.safe_for_user ? "Add to Cart" : "Restricted"}
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
