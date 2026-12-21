import React, { useState } from "react";
import { api, setToken } from "../services/api.js";

const CITIES = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];
const ALLERGEN_OPTIONS = ["peanut", "dairy", "gluten", "soy", "egg", "shellfish", "tree_nut"];

export default function AuthPage({ initialMode = "login", onAuthSuccess, onBackToLanding }) {
  const [mode, setMode] = useState(initialMode);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    city: "Bengaluru",
    delivery_address: "",
    default_budget: "",
    diet: "veg",
    allergens: [],
    other_allergens: "",
  });

  function updateField(field, value) {
    setForm((prev) => ({ ...prev, [field]: value }));
  }

  function toggleAllergen(item) {
    setForm((prev) => {
      const exists = prev.allergens.includes(item);
      return {
        ...prev,
        allergens: exists ? prev.allergens.filter((a) => a !== item) : [...prev.allergens, item],
      };
    });
  }

  function fillDemo(email, password) {
    setMode("login");
    setError("");
    setForm((prev) => ({ ...prev, email, password }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    if (!form.email.trim() || !form.password.trim()) {
      setError("Email and password are required.");
      return;
    }
    if (mode === "register") {
      if (!form.name.trim()) {
        setError("Name is required to create an account.");
        return;
      }
      if (form.password.length < 6) {
        setError("Password must be at least 6 characters.");
        return;
      }
      const budgetNum = Number(form.default_budget);
      if (!form.default_budget || Number.isNaN(budgetNum) || budgetNum <= 0) {
        setError("Please enter a valid Default Budget (₹) greater than 0.");
        return;
      }
    }
    setLoading(true);
    try {
      const payload =
        mode === "login"
          ? { email: form.email, password: form.password }
          : {
              name: form.name,
              email: form.email,
              password: form.password,
              city: form.city,
              delivery_address: form.delivery_address,
              default_budget: Number(form.default_budget),
              diet: form.diet,
              allergens: form.allergens,
              other_allergens: form.other_allergens,
            };
      const data = mode === "login" ? await api.login(payload) : await api.register(payload);
      setToken(data.access_token);
      onAuthSuccess(data.user);
    } catch (err) {
      setError(err.message || "Authentication failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-wrapper">
      <div className="auth-grid">
        <div className="auth-hero">
          <div>
            {onBackToLanding && (
              <button type="button" className="auth-back-link" onClick={onBackToLanding}>
                ← Back to home
              </button>
            )}
            <div className="brand-icon auth-brand-icon">T</div>
            <h1>Order food in plain English with Twiggy</h1>
            <p className="auth-hero-copy">
              Dietary safety, custom allergen checks, saved default budget, live ETA estimates, and explicit order confirmation on every meal.
            </p>
          </div>
          <div className="auth-hero-points">
            <div>120 restaurants · 3,000 dishes across 6 Indian cities</div>
            <div>Strict vegetarian, Jain & allergen safety checks</div>
            <div>Text & voice ordering built for everyday meals</div>
          </div>
        </div>

        <div className="auth-form-panel">
          <div className="tab-switch">
            <button
              type="button"
              className={`tab-btn ${mode === "login" ? "active" : ""}`}
              onClick={() => {
                setMode("login");
                setError("");
              }}
            >
              Sign In
            </button>
            <button
              type="button"
              className={`tab-btn ${mode === "register" ? "active" : ""}`}
              onClick={() => {
                setMode("register");
                setError("");
              }}
            >
              Create Account
            </button>
          </div>

          {error && <div className="error-box">{error}</div>}

          <form className="form-grid" onSubmit={handleSubmit}>
            {mode === "register" && (
              <div>
                <label className="label">Full Name</label>
                <input
                  className="input"
                  value={form.name}
                  onChange={(e) => updateField("name", e.target.value)}
                  placeholder="Priya Sharma"
                  required
                />
              </div>
            )}

            <div>
              <label className="label">Email</label>
              <input
                className="input"
                type="email"
                value={form.email}
                onChange={(e) => updateField("email", e.target.value)}
                placeholder="you@example.com"
                required
              />
            </div>

            <div>
              <label className="label">Password</label>
              <input
                className="input"
                type="password"
                value={form.password}
                onChange={(e) => updateField("password", e.target.value)}
                placeholder="Minimum 6 characters"
                required
              />
            </div>

            {mode === "register" && (
              <>
                <div className="form-row-2">
                  <div>
                    <label className="label">City</label>
                    <select
                      className="select"
                      value={form.city}
                      onChange={(e) => updateField("city", e.target.value)}
                    >
                      {CITIES.map((city) => (
                        <option key={city} value={city}>
                          {city}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="label">Diet</label>
                    <select
                      className="select"
                      value={form.diet}
                      onChange={(e) => updateField("diet", e.target.value)}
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
                    <label className="label">Default Budget (₹) *</label>
                    <input
                      className="input"
                      type="number"
                      min="1"
                      step="1"
                      value={form.default_budget}
                      onChange={(e) => updateField("default_budget", e.target.value)}
                      placeholder="e.g. 400"
                      required
                    />
                  </div>
                  <div>
                    <label className="label">Delivery Address</label>
                    <input
                      className="input"
                      value={form.delivery_address}
                      onChange={(e) => updateField("delivery_address", e.target.value)}
                      placeholder="Street, Area"
                    />
                  </div>
                </div>

                <div>
                  <label className="label">Allergens to Exclude</label>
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
                    onChange={(e) => updateField("other_allergens", e.target.value)}
                    placeholder="e.g. sesame, mustard, mushroom (comma separated)"
                  />
                </div>
              </>
            )}

            <button className="btn-primary" type="submit" disabled={loading}>
              {loading ? "Please wait..." : mode === "login" ? "Sign In" : "Create Account"}
            </button>
          </form>

          <div className="demo-box">
            <span className="label" style={{ marginBottom: 0 }}>Demo Accounts</span>
            <div className="demo-chips">
              <button
                type="button"
                className="btn-secondary btn-sm"
                onClick={() => fillDemo("demo@twiggy.ai", "DemoUser123!")}
              >
                Veg + Peanut Allergy
              </button>
              <button
                type="button"
                className="btn-secondary btn-sm"
                onClick={() => fillDemo("jain@twiggy.ai", "JainUser123!")}
              >
                Jain + Gluten Free
              </button>
              <button
                type="button"
                className="btn-secondary btn-sm"
                onClick={() => fillDemo("allergy@twiggy.ai", "SafeUser123!")}
              >
                Non-Veg + Shellfish
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
