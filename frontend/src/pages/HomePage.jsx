import React, { useEffect, useState } from "react";
import GenieRobot from "../components/GenieRobot.jsx";
import { api } from "../services/api.js";

const CITIES = ["", "Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];
const CUISINES = ["", "Biryani", "Chinese", "Desserts", "Healthy", "North Indian", "Seafood", "South Indian", "Street Food"];

export default function HomePage({ user, onOpenMenu, onOpenChat }) {
  const [restaurants, setRestaurants] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filters, setFilters] = useState({
    query: "",
    city: user.city || "",
    cuisine: "",
    min_rating: "",
    price_band: "",
    is_open: false,
  });

  async function loadRestaurants(activeFilters) {
    setLoading(true);
    setError("");
    try {
      const data = await api.searchRestaurants(activeFilters);
      setRestaurants(data.restaurants || []);
    } catch (err) {
      setError(err.message || "Could not load restaurants.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadRestaurants(filters);
  }, [filters.city, filters.cuisine, filters.min_rating, filters.price_band, filters.is_open]);

  function handleSearchSubmit(e) {
    e.preventDefault();
    loadRestaurants(filters);
  }

  return (
    <div>
      <section className="hero-card">
        <div className="hero-copy">
          <h1>Craving something safe, fast & delicious?</h1>
          <p>
            Order in your own words. Twiggy enforces your {user.diet.toUpperCase()} diet
            {user.allergens.length > 0 ? `, blocks ${user.allergens.join(", ")}` : ""}
            {user.default_budget ? `, and stays within your ₹${Math.round(user.default_budget)} budget` : ""} automatically.
          </p>
        </div>

        <GenieRobot onOrderClick={onOpenChat} />
      </section>

      <form className="filter-bar" onSubmit={handleSearchSubmit}>
        <input
          className="input"
          placeholder="Search restaurants, cuisines, or dishes..."
          value={filters.query}
          onChange={(e) => setFilters((prev) => ({ ...prev, query: e.target.value }))}
        />
        <select
          className="select"
          value={filters.city}
          onChange={(e) => setFilters((prev) => ({ ...prev, city: e.target.value }))}
        >
          <option value="">All Cities</option>
          {CITIES.filter(Boolean).map((city) => (
            <option key={city} value={city}>{city}</option>
          ))}
        </select>
        <select
          className="select"
          value={filters.cuisine}
          onChange={(e) => setFilters((prev) => ({ ...prev, cuisine: e.target.value }))}
        >
          <option value="">All Cuisines</option>
          {CUISINES.filter(Boolean).map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
        <select
          className="select"
          value={filters.min_rating}
          onChange={(e) => setFilters((prev) => ({ ...prev, min_rating: e.target.value }))}
        >
          <option value="">Any Rating</option>
          <option value="4.5">4.5+ Stars</option>
          <option value="4.0">4.0+ Stars</option>
          <option value="3.5">3.5+ Stars</option>
        </select>
        <select
          className="select"
          value={filters.price_band}
          onChange={(e) => setFilters((prev) => ({ ...prev, price_band: e.target.value }))}
        >
          <option value="">Any Price</option>
          <option value="1">₹ (Budget)</option>
          <option value="2">₹₹ (Mid)</option>
          <option value="3">₹₹₹ (Premium)</option>
        </select>
        <label className="checkbox-pill">
          <input
            type="checkbox"
            checked={filters.is_open}
            onChange={(e) => setFilters((prev) => ({ ...prev, is_open: e.target.checked }))}
          />
          <span>Open now</span>
        </label>
      </form>

      {error && <div className="error-box" style={{ marginBottom: "16px" }}>{error}</div>}

      {loading ? (
        <div className="empty-state">Loading restaurants...</div>
      ) : restaurants.length === 0 ? (
        <div className="card empty-state">
          <h3>No restaurants match your filters</h3>
          <p className="muted" style={{ marginTop: "6px" }}>Try clearing a filter or switching city.</p>
        </div>
      ) : (
        <>
          <div className="muted" style={{ marginBottom: "12px", fontWeight: 600 }}>
            Showing {restaurants.length} restaurants
          </div>
          <div className="grid-cards">
            {restaurants.map((rest) => (
              <article
                key={rest.id}
                className="card restaurant-card"
                onClick={() => onOpenMenu(rest.id)}
              >
                <div className="card-top">
                  <div>
                    <span className="cuisine-tag">{rest.cuisine}</span>
                    <h3 style={{ marginTop: "8px" }}>{rest.name}</h3>
                  </div>
                  <span className="rating-pill">★ {rest.rating}</span>
                </div>
                <p className="muted">{rest.description}</p>
                {rest.untrusted_data_warning && (
                  <span className="badge badge-danger">Suspicious text filtered</span>
                )}
                <div className="meta-row" style={{ marginTop: "auto", paddingTop: "8px", borderTop: "1px solid var(--border)" }}>
                  <span>{rest.city} · {"₹".repeat(rest.price_band || 1)} · {rest.open_hours}</span>
                  <span className={`status-pill ${rest.is_open ? "status-open" : "status-closed"}`}>
                    {rest.is_open ? "Open" : "Closed"}
                  </span>
                </div>
              </article>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
