import React, { useEffect, useState } from "react";
import { api } from "../services/api.js";

export default function OrdersPage({ notify }) {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);

  async function loadOrders() {
    setLoading(true);
    try {
      const data = await api.listOrders();
      setOrders(data.orders || []);
    } catch (err) {
      notify(err.message || "Could not load orders.", "error");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadOrders();
  }, []);

  async function handleCancel(orderId) {
    try {
      await api.cancelOrder(orderId);
      notify(`Order ${orderId} cancelled.`, "success");
      loadOrders();
    } catch (err) {
      notify(err.message || "Could not cancel order.", "error");
    }
  }

  async function handleAdvance(orderId) {
    try {
      const data = await api.advanceOrder(orderId);
      notify(data.message || "Order updated.", "success");
      loadOrders();
    } catch (err) {
      notify(err.message || "Could not update order.", "error");
    }
  }

  if (loading) {
    return <div className="empty-state">Loading your orders...</div>;
  }

  if (orders.length === 0) {
    return (
      <div className="card empty-state">
        <h2>No orders yet</h2>
        <p className="muted" style={{ marginTop: "6px" }}>Place your first order to track it here.</p>
      </div>
    );
  }

  return (
    <div style={{ display: "grid", gap: "18px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h2>Order Tracking & History</h2>
        <button className="btn-secondary btn-sm" onClick={loadOrders}>Refresh</button>
      </div>

      {orders.map((order) => (
        <div key={order.order_id} className="card">
          <div className="card-top">
            <div>
              <h3>{order.restaurant_name}</h3>
              <p className="muted">Order ID: {order.order_id} · {order.delivery_address}</p>
            </div>
            <div style={{ textAlign: "right" }}>
              <strong style={{ fontSize: "18px", color: "var(--primary-dark)" }}>Rs {order.total_price}</strong>
              <div className="muted">Est. {order.delivery_eta_minutes} min</div>
            </div>
          </div>

          <div className="timeline">
            {(order.timeline || []).map((step) => (
              <div
                key={step.step}
                className={`timeline-step ${step.current ? "current" : step.completed ? "completed" : ""}`}
              >
                {step.step}
              </div>
            ))}
          </div>

          <div style={{ borderTop: "1px solid var(--border)", paddingTop: "10px", display: "grid", gap: "4px" }}>
            {order.items.map((item) => (
              <div key={item.dish_id} className="summary-row" style={{ padding: "2px 0" }}>
                <span>{item.quantity} x {item.dish_name}</span>
                <span>Rs {item.line_total}</span>
              </div>
            ))}
          </div>

          <div style={{ display: "flex", gap: "10px", justifyContent: "flex-end", marginTop: "14px", flexWrap: "wrap" }}>
            {order.status !== "Delivered" && order.status !== "Cancelled" && (
              <button className="btn-secondary btn-sm" onClick={() => handleAdvance(order.order_id)}>
                Simulate Next Status
              </button>
            )}
            {order.can_cancel && (
              <button className="btn-danger btn-sm" onClick={() => handleCancel(order.order_id)}>
                Cancel Order
              </button>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
