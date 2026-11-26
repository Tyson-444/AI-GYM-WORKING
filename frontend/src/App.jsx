import { useEffect, useMemo, useState } from "react";
import CategoryExplorer from "./components/CategoryExplorer.jsx";
import ChatPanel from "./components/ChatPanel.jsx";
import IntakeForm from "./components/IntakeForm.jsx";
import PlanView from "./components/PlanView.jsx";
import { fetchHealth, generatePlan } from "./lib/api.js";
import { STORAGE_KEYS, useLocalStorage } from "./lib/storage.js";

export default function App() {
  const [profile, setProfile] = useLocalStorage(STORAGE_KEYS.profile, null);
  const [plan, setPlan] = useLocalStorage(STORAGE_KEYS.plan, null);
  const [progress, setProgress] = useLocalStorage(STORAGE_KEYS.progress, {});

  const [tab, setTab] = useState(plan ? "plan" : "intake");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [chatOpen, setChatOpen] = useState(false);
  const [apiStatus, setApiStatus] = useState("checking");

  useEffect(() => {
    let cancelled = false;
    fetchHealth()
      .then((health) => !cancelled && setApiStatus(health.llm_enabled ? "live" : "fallback"))
      .catch(() => !cancelled && setApiStatus("offline"));
    return () => {
      cancelled = true;
    };
  }, []);

  const statusLabel = useMemo(() => {
    if (apiStatus === "checking") return "Connecting…";
    if (apiStatus === "live") return "AI coach online";
    if (apiStatus === "fallback") return "Curated mode (no API key)";
    return "Backend offline";
  }, [apiStatus]);

  const handleGenerate = async (formValues) => {
    setLoading(true);
    setError("");
    try {
      const generated = await generatePlan(formValues);
      setProfile(formValues);
      setPlan(generated);
      setProgress({});
      setTab("plan");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const toggleSet = (key) => {
    setProgress((current) => {
      const next = { ...current };
      if (next[key]) delete next[key];
      else next[key] = true;
      return next;
    });
  };

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="logo">🏋️</span>
          <div>
            <h1>AI Beginner Gym Trainer</h1>
            <p className="muted small">Your first step towards fitness, guided by AI.</p>
          </div>
        </div>

        <nav className="nav" aria-label="Main">
          <button
            type="button"
            className={`nav-button ${tab === "plan" ? "active" : ""}`}
            onClick={() => setTab("plan")}
            disabled={!plan}
          >
            My plan
          </button>
          <button
            type="button"
            className={`nav-button ${tab === "intake" ? "active" : ""}`}
            onClick={() => setTab("intake")}
          >
            {plan ? "New plan" : "Get started"}
          </button>
          <button
            type="button"
            className={`nav-button ${tab === "library" ? "active" : ""}`}
            onClick={() => setTab("library")}
          >
            Library
          </button>
          <span className={`status ${apiStatus}`} title="Backend and LLM status">
            {statusLabel}
          </span>
        </nav>
      </header>

      <main className="content">
        {tab === "plan" &&
          (plan ? (
            <PlanView
              plan={plan}
              progress={progress}
              onToggleSet={toggleSet}
              onResetProgress={() => setProgress({})}
              onRegenerate={() => {
                setError("");
                setTab("intake");
              }}
            />
          ) : (
            <section className="card empty">
              <h2>No plan yet</h2>
              <p className="muted">Answer six quick questions and get a full week of beginner training.</p>
              <button type="button" className="button primary" onClick={() => setTab("intake")}>
                Build my plan
              </button>
            </section>
          ))}

        {tab === "intake" && (
          <IntakeForm initialProfile={profile} loading={loading} error={error} onGenerate={handleGenerate} />
        )}

        {tab === "library" && <CategoryExplorer />}
      </main>

      <footer className="footer">
        <p className="muted small">
          Open-source demo · no account, no server-side database · plans stay in your browser · educational guidance
          only
        </p>
      </footer>

      <ChatPanel open={chatOpen} onToggle={() => setChatOpen((value) => !value)} profile={profile} />
    </div>
  );
}
