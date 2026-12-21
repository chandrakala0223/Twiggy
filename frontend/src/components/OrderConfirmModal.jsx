import React, { useState } from "react";

export default function OrderConfirmModal({ preview, onConfirm, onCancel, loading }) {
  const [highValueChecked, setHighValueChecked] = useState(false);

  if (!preview) return null;

  const needsHighValue = Boolean(preview.requires_high_value_confirm);

  return (
    <div className="modal-backdrop">
      <div className="modal-card">
        <div>
          <h2>Confirm Your Order</h2>
          <p className="muted">{preview.restaurant_name} · {preview.delivery_address}</p>
        </div>

        <div style={{ borderTop: "1px solid var(--border)", paddingTop: "10px" }}>
          {(preview.items || []).map((item) => (
            <div key={item.dish_id} className="summary-row">
              <span>
                {item.quantity} x {item.dish_name}
              </span>
              <strong>Rs {item.line_total}</strong>
            </div>
          ))}
          <div className="summary-row summary-total">
            <span>Total</span>
            <span>Rs {preview.total_price}</span>
          </div>
        </div>

        <div className="badge-row">
          <span className="badge badge-ok">{preview.diet_status}</span>
          <span className="badge">
            Est. Delivery: {preview.estimated_delivery_minutes} min ({preview.distance_km} km)
          </span>
        </div>

        {(preview.warnings || []).length > 0 && (
          <div className="warning-banner">
            {preview.warnings.join(" ")}
          </div>
        )}

        {needsHighValue && (
          <label className="checkbox-pill" style={{ whiteSpace: "normal" }}>
            <input
              type="checkbox"
              checked={highValueChecked}
              onChange={(e) => setHighValueChecked(e.target.checked)}
            />
            <span>
              I confirm this high-value order above Rs {preview.high_value_threshold || 2000}.
            </span>
          </label>
        )}

        <div style={{ display: "flex", gap: "10px", justifyContent: "flex-end", marginTop: "6px" }}>
          <button className="btn-secondary" onClick={onCancel} disabled={loading}>
            Cancel
          </button>
          <button
            className="btn-primary"
            disabled={loading || (needsHighValue && !highValueChecked)}
            onClick={() => onConfirm(preview.confirmation_token, needsHighValue && highValueChecked)}
          >
            {loading ? "Placing..." : "Confirm & Place Order"}
          </button>
        </div>
      </div>
    </div>
  );
}
