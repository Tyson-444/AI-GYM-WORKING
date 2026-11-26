import { useEffect, useState } from "react";
import { fetchCategories, fetchExercises } from "../lib/api.js";

export default function CategoryExplorer() {
  const [categories, setCategories] = useState([]);
  const [selected, setSelected] = useState(null);
  const [exercises, setExercises] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    fetchCategories()
      .then((data) => {
        if (cancelled) return;
        setCategories(data);
        setSelected(data[0]?.name ?? null);
      })
      .catch((err) => !cancelled && setError(err.message))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!selected) return undefined;
    let cancelled = false;
    setLoading(true);
    fetchExercises(selected)
      .then((data) => !cancelled && setExercises(data))
      .catch((err) => !cancelled && setError(err.message))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [selected]);

  if (error) {
    return (
      <section className="card">
        <p className="alert error">{error}</p>
      </section>
    );
  }

  return (
    <section className="explorer">
      <header className="section-head">
        <h2>Exercise library</h2>
        <p className="muted">
          Thirteen categories, all beginner-safe, all with step-by-step form cues. No AI call needed — this is offline
          reference material.
        </p>
      </header>

      <div className="explorer-grid">
        <nav className="category-list" aria-label="Workout categories">
          {categories.map((category) => (
            <button
              type="button"
              key={category.name}
              className={`category-button ${selected === category.name ? "active" : ""}`}
              onClick={() => setSelected(category.name)}
            >
              <span>{category.name}</span>
              <small>{category.exercise_count}</small>
            </button>
          ))}
        </nav>

        <div className="category-detail">
          {loading && <p className="muted">Loading…</p>}
          {!loading &&
            exercises.map((exercise) => (
              <article className="card soft exercise-doc" key={`${exercise.category}-${exercise.name}`}>
                <div className="exercise-head">
                  <h4>{exercise.name}</h4>
                  <span className="badge">{exercise.equipment}</span>
                </div>
                <p className="muted small">
                  {exercise.sets} sets × {exercise.reps}
                  {exercise.rest_seconds ? ` · ${exercise.rest_seconds}s rest` : ""}
                </p>
                <ol className="list numbered">
                  {exercise.instructions.map((step) => (
                    <li key={step}>{step}</li>
                  ))}
                </ol>
                <details>
                  <summary>Common mistakes</summary>
                  <ul className="list mistakes">
                    {exercise.common_mistakes.map((mistake) => (
                      <li key={mistake}>{mistake}</li>
                    ))}
                  </ul>
                </details>
                <p className="hint">Easier swap: {exercise.beginner_alternative}</p>
              </article>
            ))}
        </div>
      </div>
    </section>
  );
}
