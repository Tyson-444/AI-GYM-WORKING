import { useEffect, useState } from "react";

function RestTimer({ seconds }) {
  const [remaining, setRemaining] = useState(seconds);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    setRemaining(seconds);
    setRunning(false);
  }, [seconds]);

  useEffect(() => {
    if (!running) return undefined;
    if (remaining <= 0) {
      setRunning(false);
      return undefined;
    }
    const id = setTimeout(() => setRemaining((value) => value - 1), 1000);
    return () => clearTimeout(id);
  }, [running, remaining]);

  if (!seconds) return null;

  return (
    <div className="timer">
      <span className="timer-value">{String(Math.max(remaining, 0)).padStart(2, "0")}s</span>
      <button type="button" className="button small" onClick={() => setRunning((value) => !value)}>
        {running ? "Pause" : remaining === 0 ? "Restart" : "Start rest"}
      </button>
      <button
        type="button"
        className="button ghost small"
        onClick={() => {
          setRunning(false);
          setRemaining(seconds);
        }}
      >
        Reset
      </button>
    </div>
  );
}

export default function ExerciseModal({ exercise, onClose }) {
  useEffect(() => {
    const onKey = (event) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="overlay" role="dialog" aria-modal="true" aria-label={exercise.name} onClick={onClose}>
      <div className="modal" onClick={(event) => event.stopPropagation()}>
        <header className="modal-head">
          <div>
            <p className="eyebrow">{exercise.category}</p>
            <h3>{exercise.name}</h3>
            <p className="muted small">
              {exercise.sets} sets × {exercise.reps}
              {exercise.rest_seconds ? ` · ${exercise.rest_seconds}s rest` : ""}
            </p>
          </div>
          <button type="button" className="button ghost small" onClick={onClose} aria-label="Close">
            ✕
          </button>
        </header>

        <h4 className="block-title">How to do it</h4>
        <ol className="list numbered">
          {exercise.instructions.map((step) => (
            <li key={step}>{step}</li>
          ))}
        </ol>

        <h4 className="block-title">Common mistakes</h4>
        <ul className="list mistakes">
          {exercise.common_mistakes.map((mistake) => (
            <li key={mistake}>{mistake}</li>
          ))}
        </ul>

        {exercise.beginner_alternative && (
          <p className="alert notice">
            <strong>Too hard right now?</strong> Try: {exercise.beginner_alternative}
          </p>
        )}

        <RestTimer seconds={exercise.rest_seconds} />
      </div>
    </div>
  );
}
