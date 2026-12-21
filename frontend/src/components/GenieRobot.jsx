import React from "react";

export default function GenieRobot({ onOrderClick }) {
  return (
    <div className="genie-widget">
      <div className="genie-bubble">
        <span>Hungry? Tell me what you’re craving!</span>
      </div>

      <div className="genie-row">
        <div className="genie-robot-wrap" aria-hidden="true">
          <svg className="genie-robot-svg" viewBox="0 0 96 96" width="76" height="76">
            <line x1="48" y1="10" x2="48" y2="20" stroke="#FFFCF8" strokeWidth="4" strokeLinecap="round" />
            <circle cx="48" cy="9" r="5" fill="#E58B76" />

            <g className="genie-wave-arm">
              <path d="M22 50 L10 34" stroke="#FFFCF8" strokeWidth="6" strokeLinecap="round" />
              <circle cx="9" cy="32" r="5" fill="#E58B76" />
            </g>
            <path d="M74 50 L84 62" stroke="#FFFCF8" strokeWidth="6" strokeLinecap="round" />
            <circle cx="85" cy="64" r="5" fill="#E58B76" />

            <rect x="24" y="20" width="48" height="34" rx="14" fill="#FFFCF8" />
            <rect x="31" y="27" width="34" height="19" rx="9" fill="#28232B" />
            <circle cx="41" cy="36" r="3.6" fill="#E58B76" />
            <circle cx="55" cy="36" r="3.6" fill="#E58B76" />
            <path d="M43 42 Q48 45 53 42" fill="none" stroke="#FFFCF8" strokeWidth="2" strokeLinecap="round" />

            <rect x="28" y="57" width="40" height="27" rx="12" fill="#FFFCF8" />
            <circle cx="48" cy="70" r="6" fill="#E58B76" opacity="0.9" />
            <circle cx="48" cy="70" r="2.6" fill="#FFFCF8" />
          </svg>
        </div>

        <button className="btn-accent" onClick={onOrderClick}>
          Order with Genie
        </button>
      </div>
    </div>
  );
}
