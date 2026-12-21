import React, { useState } from "react";
import { api } from "../services/api.js";

const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];
const ALLERGEN_OPTIONS = ["peanut", "dairy", "gluten", "soy", "egg", "shellfish", "tree_nut"];

export default function ProfilePage({ user, onProfileUpdated, notify }) {
  const initialAllergens = user.allergens || [];
  const standardSelected = initialAllergens.filter((a) => ALLERGEN_OPTIONS.includes(a));
  const customSelected = initialAllergens.filter((a) => !ALLERGEN_OPTIONS.includes(a));

  const [form, setForm] = useState({
    name: user.name || "",
    city: user.city || "Bengaluru",
    delivery_address: user.delivery_address || "",
    default_budget: user.default_budget ?? "",
    lat: user.lat ?? "",
    lng: user.lng ?? "",
    diet: user.diet || "veg",
    allergens: standardSelected,
    other_allergens: customSelected.join(", "),
  });
  const [saving, setSaving] = useState(false);

  function toggleAllergen(item) {
    setForm((prev) => ({
      ...prev,
      allergens: prev.allergens.includes(item)
        ? prev.allergens.filter((a) => a !== item)
        : [...prev.allergens, item],
    }));
  }

  async function handleSave(e) {
    e.preventDefault();
    const budgetVal = form.default_budget === "" ? null : Number(form.default_budget);
    if (budgetVal !== null && (Number.isNaN(budgetVal) || budgetVal <= 0)) {
      notify("Default Budget (₹) must be a positive number.", "error");
      return;
    }
    setSaving(true);
    try {
      const payload = {
        name: form.name,
        city: form.city,
        delivery_address: form.delivery_address,
        diet: form.diet,
        allergens: form.allergens,
        other_allergens: form.other_allergens,
      };
      if (budgetVal !== null) {
        payload.default_budget = budgetVal;
      }
      if (form.lat !== "" && form.lng !== "") {
        payload.lat = Number(form.lat);
        payload.lng = Number(form.lng);
      }
      const updated = await api.updateMe(payload);
      onProfileUpdated(updated);
      const updatedAllergens = updated.allergens || [];
      setForm((prev) => ({
        ...prev,
        default_budget: updated.default_budget ?? "",
        allergens: updatedAllergens.filter((a) => ALLERGEN_OPTIONS.includes(a)),
        other_allergens: updatedAllergens.filter((a) => !ALLERGEN_OPTIONS.includes(a)).join(", "),
      }));
      notify("Profile saved!", "success");
    } catch (err) {
      notify(err.message || "Could not update profile.", "error");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="card" style={{ maxWidth: "680px", margin: "0 auto" }}>
      <h2 style={{ marginBottom: "6px" }}>Profile Settings</h2>
      <p className="muted" style={{ marginBottom: "20px" }}>
        Signed in as {user.email}. Saved diet, allergens, and default budget are enforced automatically on your cart and orders.
      </p>

      <form className="form-grid" onSubmit={handleSave}>
        <div>
          <label className="label">Full Name</label>
          <input
            className="input"
            value={form.name}
            onChange={(e) => setForm((prev) => ({ ...prev, name: e.target.value }))}
          />
        </div>

        <div className="form-row-2">
          <div>
            <label className="label">City</label>
            <select
              className="select"
              value={form.city}
              onChange={(e) => setForm((prev) => ({ ...prev, city: e.target.value, lat: "", lng: "" }))}
            >
              {CITIES.map((city) => (
                <option key={city} value={city}>{city}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">Dietary Preference</label>
            <select
              className="select"
              value={form.diet}
              onChange={(e) => setForm((prev) => ({ ...prev, diet: e.target.value }))}
            >
              <option value="veg">Vegetarian</option>
              <option value="jain">Jain</option>
              <option value="egg">Eggetarian</option>
              <option value="nonveg">Non-Vegetarian</option>
            </select>
          </div>
        </div>

        <div className="form-row-2">
          <div>
            <label className="label">Default Budget (₹)</label>
            <input
              className="input"
              type="number"
              min="1"
              step="1"
              value={form.default_budget}
              onChange={(e) => setForm((prev) => ({ ...prev, default_budget: e.target.value }))}
              placeholder="e.g. 500"
            />
          </div>
          <div>
            <label className="label">Delivery Address</label>
            <input
              className="input"
              value={form.delivery_address}
              onChange={(e) => setForm((prev) => ({ ...prev, delivery_address: e.target.value }))}
            />
          </div>
        </div>

        <div className="form-row-2">
          <div>
            <label className="label">Latitude (optional)</label>
            <input
              className="input"
              type="number"
              step="any"
              value={form.lat}
              onChange={(e) => setForm((prev) => ({ ...prev, lat: e.target.value }))}
            />
          </div>
          <div>
            <label className="label">Longitude (optional)</label>
            <input
              className="input"
              type="number"
              step="any"
              value={form.lng}
              onChange={(e) => setForm((prev) => ({ ...prev, lng: e.target.value }))}
            />
          </div>
        </div>

        <div>
          <label className="label">Allergens</label>
          <div className="allergen-grid">
            {ALLERGEN_OPTIONS.map((item) => (
              <button
                type="button"
                key={item}
                className={`allergen-chip ${form.allergens.includes(item) ? "selected" : ""}`}
                onClick={() => toggleAllergen(item)}
              >
                {item.replace("_", " ")}
              </button>
            ))}
          </div>
        </div>

        <div>
          <label className="label">Other allergies</label>
          <input
            className="input"
            value={form.other_allergens}
            onChange={(e) => setForm((prev) => ({ ...prev, other_allergens: e.target.value }))}
            placeholder="e.g. sesame, mustard, mushroom (comma separated)"
          />
        </div>

        <button className="btn-primary" type="submit" disabled={saving}>
          {saving ? "Saving..." : "Save Preferences"}
        </button>
      </form>
    </div>
  );
}
