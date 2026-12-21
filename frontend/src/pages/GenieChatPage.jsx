import React, { useEffect, useRef, useState } from "react";
import OrderConfirmModal from "../components/OrderConfirmModal.jsx";
import { api } from "../services/api.js";
import { FALLBACK_FOOD_IMAGE, getDishImage } from "../services/foodImages.js";

const SUGGESTED_PROMPTS = [
  "Order something spicy under 300, delivered within 30 minutes, no peanuts. I am vegetarian.",
  "Find me a light Jain lunch.",
  "Show top-rated open restaurants in my city.",
  "View my cart and preview the order.",
];

export default function GenieChatPage({ user, onCartChanged, onOrderPlaced, notify }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [constraints, setConstraints] = useState({});
  const [activePreview, setActivePreview] = useState(null);
  const [confirming, setConfirming] = useState(false);

  const [voiceActive, setVoiceActive] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [isTranscribing, setIsTranscribing] = useState(false);
  const [isMuted, setIsMuted] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [voiceError, setVoiceError] = useState("");

  const endRef = useRef(null);
  const recorderRef = useRef(null);
  const streamRef = useRef(null);
  const chunksRef = useRef([]);

  useEffect(() => {
    api
      .getChatHistory()
      .then((data) => setMessages(data.messages || []))
      .catch(() => {});
    return () => {
      stopMediaStream();
      if (window.speechSynthesis) {
        window.speechSynthesis.cancel();
      }
    };
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  function stopMediaStream() {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
  }

  function speakText(text) {
    if (isMuted || !window.speechSynthesis || !text) return;
    window.speechSynthesis.cancel();
    const cleaned = text.replace(/[*_`#]+/g, "").replace(/\s+/g, " ").trim();
    const utterance = new SpeechSynthesisUtterance(cleaned);
    utterance.lang = "en-IN";
    utterance.rate = 1;
    window.speechSynthesis.speak(utterance);
  }

  async function sendMessage(text, fromVoice = false) {
    const trimmed = (text || "").trim();
    if (!trimmed || loading) return;
    setInput("");
    setMessages((prev) => [
      ...prev,
      { id: `u-${Date.now()}`, role: "user", content: trimmed, metadata: { from_voice: fromVoice } },
    ]);
    setLoading(true);
    try {
      const data = await api.sendChat(trimmed);
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: "assistant",
          content: data.reply,
          metadata: {
            tool_calls: data.tool_calls || [],
            recommendations: data.recommendations || [],
            preview: data.preview || null,
            order: data.order || null,
          },
        },
      ]);
      if (fromVoice || voiceActive) {
        speakText(data.reply);
      }
      if (data.constraints) setConstraints(data.constraints);
      if (data.cart) onCartChanged(data.cart);
      if (data.preview) {
        setActivePreview(data.preview);
      }
      if (data.order) {
        onOrderPlaced(data.order);
        notify(`Order ${data.order.order_id} placed!`, "success");
      }
    } catch (err) {
      notify(err.message || "AI Genie request failed.", "error");
    } finally {
      setLoading(false);
    }
  }

  async function startRecording() {
    setVoiceError("");
    setTranscript("");
    setVoiceActive(true);
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || typeof MediaRecorder === "undefined") {
      setVoiceError("Voice recording is not supported in this browser. Please use text chat.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      chunksRef.current = [];
      const recorder = new MediaRecorder(stream);
      recorderRef.current = recorder;

      recorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0) {
          chunksRef.current.push(event.data);
        }
      };

      recorder.onstop = async () => {
        stopMediaStream();
        setIsRecording(false);
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType || "audio/webm" });
        if (blob.size === 0) {
          setVoiceError("No audio captured. Please try speaking again.");
          return;
        }
        setIsTranscribing(true);
        try {
          const data = await api.transcribeAudio(blob, "order.webm");
          const heardText = (data.transcript || "").trim();
          setTranscript(heardText);
          if (heardText) {
            await sendMessage(heardText, true);
          }
        } catch (err) {
          setVoiceError(err.message || "Could not process voice. Text chat is still available.");
        } finally {
          setIsTranscribing(false);
        }
      };

      recorder.start();
      setIsRecording(true);
    } catch {
      stopMediaStream();
      setIsRecording(false);
      setVoiceError("Microphone permission denied or unavailable. Text chat continues to work normally.");
    }
  }

  function stopRecording() {
    if (recorderRef.current && recorderRef.current.state !== "inactive") {
      recorderRef.current.stop();
    } else {
      stopMediaStream();
      setIsRecording(false);
    }
  }

  function toggleMute() {
    const nextMuted = !isMuted;
    setIsMuted(nextMuted);
    if (nextMuted && window.speechSynthesis) {
      window.speechSynthesis.cancel();
    }
  }

  async function handleAddDish(dishId, dishName) {
    try {
      const data = await api.addToCart(dishId, 1);
      onCartChanged(data.cart);
      notify(`Added ${dishName} to cart`, "success");
    } catch (err) {
      notify(err.message || "Could not add dish.", "error");
    }
  }

  async function handleConfirmOrder(token, highValueConfirmed) {
    setConfirming(true);
    try {
      const data = await api.placeOrder({
        confirmation_token: token,
        is_confirmed: true,
        high_value_confirmed: highValueConfirmed,
      });
      setActivePreview(null);
      onOrderPlaced(data.order);
      notify(`Order ${data.order.order_id} confirmed!`, "success");
      const cart = await api.getCart();
      onCartChanged(cart);
    } catch (err) {
      notify(err.message || "Order confirmation failed.", "error");
    } finally {
      setConfirming(false);
    }
  }

  async function handleClear() {
    try {
      await api.clearChatHistory();
      setMessages([]);
      setConstraints({});
      setTranscript("");
      setVoiceError("");
      if (window.speechSynthesis) window.speechSynthesis.cancel();
      notify("Conversation cleared.", "success");
    } catch (err) {
      notify(err.message || "Could not clear conversation.", "error");
    }
  }

  return (
    <div className="chat-layout">
      <div className="card chat-panel">
        <div className="chat-header">
          <div>
            <h2>Twiggy</h2>
            <p className="muted">Text & voice ordering with automatic dietary and budget checks</p>
          </div>
          <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
            <button
              type="button"
              className={`btn-sm ${isMuted ? "btn-secondary" : "btn-soft"}`}
              onClick={toggleMute}
              title={isMuted ? "Unmute voice replies" : "Mute voice replies"}
            >
              {isMuted ? "Unmute" : "Sound On"}
            </button>
            <button className="btn-secondary btn-sm" onClick={handleClear}>
              Clear Chat
            </button>
          </div>
        </div>

        {(isRecording || isTranscribing || transcript || voiceError) && (
          <div className="voice-strip">
            {isRecording && (
              <div className="voice-status recording">
                <span className="rec-dot" />
                Recording... click Stop when you finish speaking.
              </div>
            )}
            {isTranscribing && (
              <div className="voice-status">Transcribing your voice securely on the server...</div>
            )}
            {transcript && !isRecording && (
              <div className="voice-transcript">
                <strong>Heard:</strong> “{transcript}”
              </div>
            )}
            {voiceError && <div className="error-box" style={{ padding: "8px 12px" }}>{voiceError}</div>}
          </div>
        )}

        <div className="chat-messages">
          {messages.length === 0 && (
            <div className="empty-state">
              <h3>Hi {user.name}, what are you craving today?</h3>
              <p className="muted" style={{ marginTop: "6px" }}>
                Type below or tap the microphone to order by voice. All safety rules apply to both.
              </p>
            </div>
          )}

          {messages.map((msg) => {
            const meta = msg.metadata || {};
            return (
              <div
                key={msg.id}
                style={{
                  display: "flex",
                  flexDirection: "column",
                  alignItems: msg.role === "user" ? "flex-end" : "flex-start",
                }}
              >
                <div className={`bubble ${msg.role}`}>
                  {meta.from_voice && <span className="voice-tag">Voice</span>}
                  {msg.content}
                </div>

                {msg.role === "assistant" && (meta.tool_calls || []).length > 0 && (
                  <div className="badge-row" style={{ marginTop: "6px" }}>
                    {meta.tool_calls.map((tc, idx) => (
                      <span key={idx} className={`badge ${tc.result_ok ? "badge-ok" : "badge-danger"}`}>
                        tool: {tc.tool}
                      </span>
                    ))}
                  </div>
                )}

                {msg.role === "assistant" && (meta.recommendations || []).length > 0 && (
                  <div className="rec-grid" style={{ width: "100%", maxWidth: "680px" }}>
                    {meta.recommendations.slice(0, 4).map((dish) => (
                      <div key={dish.id} className="rec-card">
                        <img
                          src={getDishImage(dish.name)}
                          alt={dish.name}
                          className="rec-thumb"
                          loading="lazy"
                          onError={(e) => {
                            e.currentTarget.onerror = null;
                            e.currentTarget.src = FALLBACK_FOOD_IMAGE;
                          }}
                        />
                        <strong style={{ fontSize: "13px" }}>{dish.name}</strong>
                        <span className="muted">
                          ₹{dish.price} · Spice {dish.spice_level}/5
                          {dish.estimated_delivery_minutes !== null ? ` · ~${dish.estimated_delivery_minutes}m` : ""}
                        </span>
                        <button
                          className="btn-primary btn-sm"
                          onClick={() => handleAddDish(dish.id, dish.name)}
                        >
                          Add {dish.id}
                        </button>
                      </div>
                    ))}
                  </div>
                )}

                {msg.role === "assistant" && meta.preview && (
                  <button
                    className="btn-secondary btn-sm"
                    style={{ marginTop: "8px" }}
                    onClick={() => setActivePreview(meta.preview)}
                  >
                    Open Order Confirmation Summary
                  </button>
                )}
              </div>
            );
          })}

          {loading && <div className="bubble assistant">Checking safe options for you...</div>}
          <div ref={endRef} />
        </div>

        <form
          className="chat-input-bar"
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage(input, false);
          }}
        >
          <button
            type="button"
            className={`mic-btn ${isRecording ? "recording" : ""}`}
            onClick={isRecording ? stopRecording : startRecording}
            disabled={loading || isTranscribing}
            aria-label={isRecording ? "Stop voice recording" : "Start voice recording"}
            title={isRecording ? "Stop recording" : "Speak your order"}
          >
            {isRecording ? (
              <svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true">
                <rect x="6" y="6" width="12" height="12" rx="2" />
              </svg>
            ) : (
              <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <rect x="9" y="2" width="6" height="11" rx="3" />
                <path d="M5 10a7 7 0 0 0 14 0" />
                <line x1="12" y1="17" x2="12" y2="21" />
                <line x1="8" y1="21" x2="16" y2="21" />
              </svg>
            )}
          </button>

          <input
            className="input"
            placeholder="Type or click the mic to order..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={loading || isRecording}
          />
          <button className="btn-primary" type="submit" disabled={loading || isRecording || !input.trim()}>
            Send
          </button>
        </form>
      </div>

      <aside style={{ display: "grid", gap: "16px" }}>
        <div className="card">
          <h3>Active Constraints</h3>
          <div className="badge-row" style={{ marginTop: "10px" }}>
            <span className="badge badge-ok">Diet: {(constraints.diet || user.diet).toUpperCase()}</span>
            <span className="badge">City: {constraints.city || user.city}</span>
            {(constraints.max_budget || user.default_budget) && (
              <span className="badge">Max ₹{Math.round(constraints.max_budget || user.default_budget)}</span>
            )}
            {constraints.max_delivery_minutes && <span className="badge">Max {constraints.max_delivery_minutes}m</span>}
            {constraints.min_spice && <span className="badge">Spice ≥ {constraints.min_spice}</span>}
            {(constraints.allergens || user.allergens || []).map((a) => (
              <span key={a} className="badge badge-danger">No {a}</span>
            ))}
          </div>
        </div>

        <div className="card">
          <h3 style={{ marginBottom: "10px" }}>Try These</h3>
          <div style={{ display: "grid", gap: "8px" }}>
            {SUGGESTED_PROMPTS.map((prompt) => (
              <button
                key={prompt}
                className="prompt-chip"
                onClick={() => sendMessage(prompt, false)}
                disabled={loading}
              >
                {prompt}
              </button>
            ))}
          </div>
        </div>
      </aside>

      <OrderConfirmModal
        preview={activePreview}
        onConfirm={handleConfirmOrder}
        onCancel={() => setActivePreview(null)}
        loading={confirming}
      />
    </div>
  );
}
