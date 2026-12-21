import React, { useEffect, useState } from "react";
import Navbar from "./components/Navbar.jsx";
import AuthPage from "./pages/AuthPage.jsx";
import CartPage from "./pages/CartPage.jsx";
import GenieChatPage from "./pages/GenieChatPage.jsx";
import HomePage from "./pages/HomePage.jsx";
import LandingPage from "./pages/LandingPage.jsx";
import MenuPage from "./pages/MenuPage.jsx";
import OrdersPage from "./pages/OrdersPage.jsx";
import ProfilePage from "./pages/ProfilePage.jsx";
import { api, getToken, setToken } from "./services/api.js";

export default function App() {
  const [user, setUser] = useState(null);
  const [authView, setAuthView] = useState("landing");
  const [booting, setBooting] = useState(true);
  const [page, setPage] = useState("home");
  const [selectedRestaurantId, setSelectedRestaurantId] = useState("");
  const [cart, setCart] = useState({ items: [], item_count: 0, total_price: 0 });
  const [toast, setToast] = useState(null);

  function notify(message, type = "success") {
    setToast({ message, type });
    setTimeout(() => {
      setToast((prev) => (prev && prev.message === message ? null : prev));
    }, 3500);
  }

  async function refreshCart() {
    try {
      const data = await api.getCart();
      setCart(data);
    } catch {
      setCart({ items: [], item_count: 0, total_price: 0 });
    }
  }

  useEffect(() => {
    const token = getToken();
    if (!token) {
      setBooting(false);
      return;
    }
    api
      .getMe()
      .then((profile) => {
        setUser(profile);
        return refreshCart();
      })
      .catch(() => {
        setToken("");
        setUser(null);
      })
      .finally(() => setBooting(false));
  }, []);

  function handleAuthSuccess(loggedInUser) {
    setUser(loggedInUser);
    setPage("home");
    refreshCart();
    notify(`Welcome, ${loggedInUser.name}!`, "success");
  }

  function handleLogout() {
    setToken("");
    setUser(null);
    setAuthView("landing");
    setCart({ items: [], item_count: 0, total_price: 0 });
    setPage("home");
  }

  if (booting) {
    return (
      <div className="auth-wrapper">
        <div className="muted">Loading Twiggy...</div>
      </div>
    );
  }

  if (!user) {
    if (authView === "landing") {
      return (
        <LandingPage
          onGetStarted={() => setAuthView("register")}
          onSignIn={() => setAuthView("login")}
        />
      );
    }
    return (
      <AuthPage
        initialMode={authView === "register" ? "register" : "login"}
        onAuthSuccess={handleAuthSuccess}
        onBackToLanding={() => setAuthView("landing")}
      />
    );
  }

  return (
    <div className="app-shell">
      <Navbar
        page={page}
        setPage={setPage}
        user={user}
        cartCount={cart.item_count || 0}
        onLogout={handleLogout}
      />

      <main className="main-container">
        {page === "home" && (
          <HomePage
            user={user}
            onOpenMenu={(restId) => {
              setSelectedRestaurantId(restId);
              setPage("menu");
            }}
            onOpenChat={() => setPage("chat")}
          />
        )}
        {page === "menu" && (
          <MenuPage
            restaurantId={selectedRestaurantId}
            onBack={() => setPage("home")}
            onCartChanged={setCart}
            notify={notify}
          />
        )}
        {page === "chat" && (
          <GenieChatPage
            user={user}
            onCartChanged={setCart}
            onOrderPlaced={() => setPage("orders")}
            notify={notify}
          />
        )}
        {page === "cart" && (
          <CartPage
            cart={cart}
            onCartChanged={setCart}
            onOrderPlaced={() => setPage("orders")}
            onExplore={() => setPage("home")}
            notify={notify}
          />
        )}
        {page === "orders" && <OrdersPage notify={notify} />}
        {page === "profile" && (
          <ProfilePage user={user} onProfileUpdated={setUser} notify={notify} />
        )}
      </main>

      {toast && <div className={`toast ${toast.type}`}>{toast.message}</div>}
    </div>
  );
}
