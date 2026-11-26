import { useState } from "react";
import { EQUIPMENT, EXPERIENCE_LEVELS, GOALS } from "../constants.js";

const DEFAULTS = {
  age: 24,
  fitness_goal: "General Fitness",
  experience_level: "Beginner",
  days_per_week: 3,
  available_equipment: ["Machines", "Dumbbells"],
  limitations: "",
};

export default function IntakeForm({ initialProfile, loading, error, onGenerate }) {
  const [form, setForm] = useState({ ...DEFAULTS, ...(initialProfile || {}) });
  const [localError, setLocalError] = useState("");

  const update = (patch) => setForm((current) => ({ ...current, ...patch }));

  const toggleEquipment = (item) => {
    setForm((current) => {
      const has = current.available_equipment.includes(item);
      return {
        ...current,
        available_equipment: has
          ? current.available_equipment.filter((value) => value !== item)
          : [...current.available_equipment, item],
      };
    });
  };

  const submit = (event) => {
    event.preventDefault();
    const age = Number(form.age);
    if (!Number.isFinite(age) || age < 13 || age > 100) {
      setLocalError("Enter an age between 13 and 100 — the trainer is built for teens and adults.");
      return;
    }
    setLocalError("");
    onGenerate({ ...form, age });
  };

  const message = localError || error;

  return (
    <form className="card intake" onSubmit={submit}>
      <div className="intake-head">
        <h2>Tell us where you're starting</h2>
        <p className="muted">
          No account, no email, nothing saved on a server. Six answers and you have a week of training.
        </p>
      </div>

      <div className="grid two">
        <label className="field">
          <span>Age</span>
          <input
            type="number"
            min={13}
            max={100}
            value={form.age}
            onChange={(event) => update({ age: event.target.value })}
            required
          />
        </label>

        <label className="field">
          <span>Days per week</span>
          <div className="slider-row">
            <input
              type="range"
              min={2}
              max={6}
              step={1}
              value={form.days_per_week}
              onChange={(event) => update({ days_per_week: Number(event.target.value) })}
            />
            <strong>{form.days_per_week} days</strong>
          </div>
        </label>
      </div>

      <fieldset className="field">
        <legend>Goal</legend>
        <div className="chips">
          {GOALS.map((goal) => (
            <button
              type="button"
              key={goal}
              className={`chip ${form.fitness_goal === goal ? "active" : ""}`}
              onClick={() => update({ fitness_goal: goal })}
            >
              {goal}
            </button>
          ))}
        </div>
      </fieldset>

      <fieldset className="field">
        <legend>Experience level</legend>
        <div className="chips">
          {EXPERIENCE_LEVELS.map((level) => (
            <button
              type="button"
              key={level}
              className={`chip ${form.experience_level === level ? "active" : ""}`}
              onClick={() => update({ experience_level: level })}
            >
              {level}
            </button>
          ))}
        </div>
      </fieldset>

      <fieldset className="field">
        <legend>Available equipment</legend>
        <p className="hint">Bodyweight is always included. Pick everything you can actually use.</p>
        <div className="chips">
          {EQUIPMENT.map((item) => (
            <button
              type="button"
              key={item}
              className={`chip ${form.available_equipment.includes(item) ? "active" : ""}`}
              onClick={() => toggleEquipment(item)}
            >
              {item}
            </button>
          ))}
        </div>
      </fieldset>

      <label className="field">
        <span>Limitations or injuries (optional)</span>
        <textarea
          rows={3}
          maxLength={500}
          placeholder="e.g. mild lower back stiffness, knee pain on stairs"
          value={form.limitations}
          onChange={(event) => update({ limitations: event.target.value })}
        />
        <span className="hint">{form.limitations.length}/500 characters</span>
      </label>

      {message && <p className="alert error">{message}</p>}

      <button className="button primary large" type="submit" disabled={loading}>
        {loading ? "Building your plan…" : "Generate my 7-day plan"}
      </button>
      <p className="hint center">
        Educational guidance only — not medical advice. Stop any movement that causes pain.
      </p>
    </form>
  );
}
