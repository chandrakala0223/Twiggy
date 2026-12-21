import React, { useState } from "react";
import OrderConfirmModal from "../components/OrderConfirmModal.jsx";
import { api } from "../services/api.js";

export default function CartPage({ cart, onCartChanged, onOrderPlaced, onExplore, notify }) {
  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(false);

  async function updateQty(dishId, newQty) {
    if (newQty < 1) {
      await removeItem(dishId);
      return;
    }
    try {
      const data = await api.updateCartItem(dishId, newQty);
      onCartChanged(data.cart);
    } catch (err) {
      notify(err.message || "Could not update quantity.", "error");
    }
  }

  async function removeItem(dishId) {
    try {
      const data = await api.removeCartItem(dishId);
      onCartChanged(data.cart);
      notify("Item removed from cart.", "success");
    } catch (err) {
      notify(err.message || "Could not remove item.", "error");
    }
  }

  async function clearAll() {
    try {
      const data = await api.clearCart();
      onCartChanged(data.cart);
      notify("Cart cleared.", "success");
    } catch (err) {
      notify(err.message || "Could not clear cart.", "error");
    }
  }

  async function handlePreview() {
    setLoading(true);
    try {
      const data = await api.previewOrder({});
      setPreview(data);
    } catch (err) {
      notify(err.message || "Could not preview order.", "error");
    } finally {
      setLoading(false);
    }
  }

  async function handleConfirm(token, highValueConfirmed) {
    setLoading(true);
    try {
      const data = await api.placeOrder({
        confirmation_token: token,
        is_confirmed: true,
        high_value_confirmed: highValueConfirmed,
      });
      setPreview(null);
      const updatedCart = await api.getCart();
      onCartChanged(updatedCart);
      onOrderPlaced(data.order);
      notify(`Order ${data.order.order_id} placed successfully!`, "success");
    } catch (err) {
      notify(err.message || "Order failed.", "error");
    } finally {
      setLoading(false);
    }
  }

  if (!cart || !cart.items || cart.items.length === 0) {
    return (
      <div className="card empty-state">
        <h2>Your cart is empty</h2>
        <p className="muted" style={{ margin: "8px 0 18px" }}>
          Add dishes from a restaurant menu or ask AI Genie to build a meal for you.
        </p>
        <button className="btn-primary" onClick={onExplore}>
          Browse Restaurants
        </button>
      </div>
    );
  }

  return (
    <div className="split-layout">
      <div className="card">
        <div className="card-top" style={{ marginBottom: "8px" }}>
          <div>
            <h2>Your Cart</h2>
            <p className="muted">{cart.restaurant?.name} · {cart.restaurant?.city}</p>
          </div>
          <button className="btn-danger" onClick={clearAll}>
            Clear Cart
          </button>
        </div>

        {(cart.warnings || []).length > 0 && (
          <div className="warning-banner">
            {cart.warnings.join(" ")}
          </div>
        )}

        {cart.items.map((item) => (
          <div key={item.dish_id} className="cart-row">
            <div>
              <strong>{item.name}</strong>
              <div className="muted">
                Rs {item.unit_price} each · Prep {item.prep_minutes}m · Spice {item.spice_level}/5
              </div>
              {item.warning && (
                <span className="badge badge-danger" style={{ marginTop: "4px", display: "inline-block" }}>
                  {item.warning}
                </span>
              )}
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: "14px" }}>
              <div className="qty-controls">
                <button className="qty-btn" onClick={() => updateQty(item.dish_id, item.quantity - 1)}>-</button>
                <strong style={{ minWidth: "20px", textAlign: "center" }}>{item.quantity}</strong>
                <button className="qty-btn" onClick={() => updateQty(item.dish_id, item.quantity + 1)}>+</button>
              </div>
              <strong style={{ minWidth: "68px", textAlign: "right" }}>Rs {item.line_total}</strong>
              <button className="btn-danger btn-sm" onClick={() => removeItem(item.dish_id)}>Remove</button>
            </div>
          </div>
        ))}
      </div>

      <aside className="card">
        <h3 style={{ marginBottom: "12px" }}>Order Summary</h3>
        <div className="summary-row">
          <span>Items ({cart.item_count})</span>
          <strong>Rs {cart.total_price}</strong>
        </div>
        <div className="summary-row">
          <span>Estimated Delivery</span>
          <strong>
            {cart.estimated_delivery_minutes !== null
              ? `${cart.estimated_delivery_minutes} min`
              : "Location needed"}
          </strong>
        </div>
        {cart.estimated_distance_km !== null && (
          <div className="summary-row">
            <span>Distance (est.)</span>
            <span>{cart.estimated_distance_km} km</span>
          </div>
        )}
        <div className="summary-row summary-total">
          <span>Total</span>
          <span>Rs {cart.total_price}</span>
        </div>
        <p className="muted" style={{ marginTop: "10px", marginBottom: "16px" }}>
          Delivery times are estimates based on prep time and Haversine distance.
        </p>
        <button className="btn-primary" style={{ width: "100%" }} onClick={handlePreview} disabled={loading}>
          {loading ? "Validating..." : "Preview Order"}
        </button>
      </aside>

      <OrderConfirmModal
        preview={preview}
        onConfirm={handleConfirm}
        onCancel={() => setPreview(null)}
        loading={loading}
      />
    </div>
  );
}
