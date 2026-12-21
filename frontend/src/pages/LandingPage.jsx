import React from "react";

const FEATURES = [
  {
    number: "01",
    title: "Conversational Ordering",
    text: "Type or speak naturally—mention spice level, budget, or delivery time and Genie handles the rest.",
  },
  {
    number: "02",
    title: "Dietary & Allergy Checks",
    text: "Strict backend rules enforce vegetarian, Jain, custom allergens, and your saved budget on every cart item.",
  },
  {
    number: "03",
    title: "Live Order Tracking",
    text: "Preview every meal with estimated delivery times, confirm explicitly, and follow your order step by step.",
  },
];

export default function LandingPage({ onGetStarted, onSignIn }) {
  return (
    <div className="landing-shell">
      <header className="landing-nav">
        <div className="landing-nav-inner">
          <div className="brand-btn" style={{ cursor: "default" }}>
            <span className="brand-icon">T</span>
            <span className="brand-title">Twiggy</span>
          </div>
          <div className="landing-nav-actions">
            <button className="btn-ghost" onClick={onSignIn}>
              Sign In
            </button>
            <button className="btn-primary" onClick={onGetStarted}>
              Get Started
            </button>
          </div>
        </div>
      </header>

      <main className="landing-main">
        <section className="landing-hero">
          <div className="landing-hero-copy">
            <h1>Your next meal, just a conversation away.</h1>
            <p className="landing-subtitle">
              Discover safe, delicious dishes across 120 restaurants using text or voice.
              Twiggy remembers your diet, allergies, and budget so every order feels effortless.
            </p>
            <div className="landing-cta-row">
              <button className="btn-primary btn-lg" onClick={onGetStarted}>
                Get Started
              </button>
              <button className="btn-secondary btn-lg" onClick={onSignIn}>
                Sign In
              </button>
            </div>
            <div className="landing-meta">
              <span>120 Restaurants</span>
              <span>3,000 Dishes</span>
              <span>6 Indian Cities</span>
            </div>
          </div>

          <div className="landing-visual-card">
            <img
              src="/images/hero_dining.jpg"
              alt="Fresh Indian biryani, crispy dosa, and chutneys on a warm table"
              className="landing-hero-image"
            />
            <div className="landing-float-pill">
              <span className="float-dot" />
              “Spicy veg under ₹300, no peanuts”
            </div>
          </div>
        </section>

        <section className="landing-features">
          {FEATURES.map((item) => (
            <article key={item.number} className="card landing-feature-card">
              <span className="feature-num">{item.number}</span>
              <h3>{item.title}</h3>
              <p className="muted">{item.text}</p>
            </article>
          ))}
        </section>
      </main>
    </div>
  );
}
