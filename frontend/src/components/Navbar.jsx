import React, { useEffect, useRef, useState } from "react";

export default function Navbar({ page, setPage, user, cartCount, onLogout }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const dropdownRef = useRef(null);

  const navItems = [
    { id: "home", label: "Explore" },
    { id: "chat", label: "AI Genie" },
    { id: "cart", label: "Cart", badge: cartCount },
    { id: "orders", label: "Orders" },
  ];

  useEffect(() => {
    function handleOutsideClick(event) {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setMenuOpen(false);
      }
    }
    document.addEventListener("mousedown", handleOutsideClick);
    return () => document.removeEventListener("mousedown", handleOutsideClick);
  }, []);

  const initials = (user.name || "U")
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() || "")
    .join("");

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <button className="brand-btn" onClick={() => setPage("home")}>
          <span className="brand-icon">T</span>
          <span className="brand-title">Twiggy</span>
        </button>

        <nav className="nav-links" aria-label="Primary navigation">
          {navItems.map((item) => (
            <button
              key={item.id}
              className={`nav-btn ${page === item.id || (page === "menu" && item.id === "home") ? "active" : ""}`}
              onClick={() => setPage(item.id)}
            >
              <span>{item.label}</span>
              {item.badge > 0 && <span className="nav-badge">{item.badge}</span>}
            </button>
          ))}
        </nav>

        <div className="profile-menu-wrap" ref={dropdownRef}>
          <button
            className="profile-trigger"
            onClick={() => setMenuOpen((prev) => !prev)}
            aria-expanded={menuOpen}
            aria-haspopup="menu"
          >
            <span className="profile-avatar">{initials || "U"}</span>
            <span className="profile-name">{user.name}</span>
            <span className="profile-caret" aria-hidden="true">▾</span>
          </button>

          {menuOpen && (
            <div className="profile-dropdown" role="menu">
              <div className="dropdown-summary">
                <strong>{user.name}</strong>
                <span className="muted">
                  {user.city} · {user.diet.toUpperCase()}
                  {user.default_budget ? ` · ₹${Math.round(user.default_budget)}` : ""}
                </span>
              </div>
              <button
                className="dropdown-item"
                role="menuitem"
                onClick={() => {
                  setMenuOpen(false);
                  setPage("profile");
                }}
              >
                Profile Settings
              </button>
              <button
                className="dropdown-item dropdown-danger"
                role="menuitem"
                onClick={() => {
                  setMenuOpen(false);
                  onLogout();
                }}
              >
                Logout
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
