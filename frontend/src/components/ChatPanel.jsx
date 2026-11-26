import { useEffect, useRef, useState } from "react";
import { STARTER_PROMPTS } from "../constants.js";
import { sendChatMessage } from "../lib/api.js";
import { STORAGE_KEYS, useLocalStorage } from "../lib/storage.js";

const WELCOME = {
  role: "assistant",
  content:
    "Hi! I'm your beginner gym coach. Ask me about your first session, rest times, or how to perform an exercise.",
};

export default function ChatPanel({ open, onToggle, profile }) {
  const [messages, setMessages] = useLocalStorage(STORAGE_KEYS.chat, [WELCOME]);
  const [draft, setDraft] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const scrollRef = useRef(null);

  useEffect(() => {
    if (open && scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [open, messages, loading]);

  const send = async (text) => {
    const message = text.trim();
    if (!message || loading) return;

    setDraft("");
    setError("");
    const history = messages.filter((item) => item.role).slice(-8);
    setMessages((current) => [...current, { role: "user", content: message }]);
    setLoading(true);

    try {
      const { reply } = await sendChatMessage({
        message,
        history,
        userContext: profile
          ? {
              experience_level: profile.experience_level,
              fitness_goal: profile.fitness_goal,
              days_per_week: String(profile.days_per_week),
            }
          : {},
      });
      setMessages((current) => [...current, { role: "assistant", content: reply }]);
    } catch (err) {
      setError(err.message);
      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content:
            "I couldn't reach the coaching service just now. Check that the backend is running, then ask me again.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <button type="button" className={`chat-fab ${open ? "open" : ""}`} onClick={onToggle}>
        {open ? "✕" : "Ask the coach"}
      </button>

      {open && (
        <aside className="chat-panel" aria-label="AI fitness coach">
          <header className="chat-head">
            <div>
              <strong>Beginner coach</strong>
              <p className="muted small">Educational guidance, not medical advice.</p>
            </div>
            <button
              type="button"
              className="button ghost small"
              onClick={() => {
                setMessages([WELCOME]);
                setError("");
              }}
            >
              Clear
            </button>
          </header>

          <div className="chat-log" ref={scrollRef}>
            {messages.map((message, index) => (
              <div key={`${message.role}-${index}`} className={`bubble ${message.role}`}>
                {message.content}
              </div>
            ))}
            {loading && <div className="bubble assistant muted">Thinking…</div>}
          </div>

          {messages.length <= 1 && (
            <div className="chat-starters">
              {STARTER_PROMPTS.map((prompt) => (
                <button type="button" key={prompt} className="chip" onClick={() => send(prompt)}>
                  {prompt}
                </button>
              ))}
            </div>
          )}

          {error && <p className="alert error small">{error}</p>}

          <form
            className="chat-input"
            onSubmit={(event) => {
              event.preventDefault();
              send(draft);
            }}
          >
            <input
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              placeholder="How much rest between sets?"
              maxLength={500}
              aria-label="Your question"
            />
            <button type="submit" className="button primary" disabled={loading || !draft.trim()}>
              Send
            </button>
          </form>
        </aside>
      )}
    </>
  );
}
