import { useEffect, useState } from "react";
import ExerciseModal from "./ExerciseModal.jsx";
import { dayStats, setKey } from "../lib/storage.js";

function ProgressBar({ percent }) {
  return (
    <div className="progress" role="progressbar" aria-valuenow={percent} aria-valuemin={0} aria-valuemax={100}>
      <div className="progress-fill" style={{ width: `${percent}%` }} />
    </div>
  );
}

function ExerciseCard({ exercise, day, index, progress, onToggleSet, onOpen }) {
  const completed = Array.from({ length: exercise.sets }, (_, setIndex) =>
    Boolean(progress[setKey(day, index, setIndex)])
  ).length;

  return (
    <article className="exercise">
      <div className="exercise-head">
        <div>
          <h4>{exercise.name}</h4>
          <p className="muted small">{exercise.category}</p>
        </div>
        <span className="badge">{completed}/{exercise.sets} sets</span>
      </div>

      <dl className="exercise-meta">
        <div>
          <dt>Sets</dt>
          <dd>{exercise.sets}</dd>
        </div>
        <div>
          <dt>Reps</dt>
          <dd>{exercise.reps}</dd>
        </div>
        <div>
          <dt>Rest</dt>
          <dd>{exercise.rest_seconds ? `${exercise.rest_seconds}s` : "—"}</dd>
        </div>
      </dl>

      <div className="set-row">
        {Array.from({ length: exercise.sets }, (_, setIndex) => {
          const key = setKey(day, index, setIndex);
          const checked = Boolean(progress[key]);
          return (
            <button
              type="button"
              key={key}
              className={`set-toggle ${checked ? "checked" : ""}`}
              aria-pressed={checked}
              onClick={() => onToggleSet(key)}
              title={`Mark set ${setIndex + 1} complete`}
            >
              {checked ? "✓" : setIndex + 1}
            </button>
          );
        })}
        <button type="button" className="button ghost small" onClick={() => onOpen(exercise)}>
          How to do it
        </button>
      </div>
    </article>
  );
}

export default function PlanView({ plan, progress, onToggleSet, onResetProgress, onRegenerate }) {
  const firstTraining = plan.schedule.find((day) => !day.is_recovery);
  const [activeDay, setActiveDay] = useState(firstTraining?.day ?? 1);
  const [openExercise, setOpenExercise] = useState(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    const training = plan.schedule.find((day) => !day.is_recovery);
    setActiveDay(training?.day ?? plan.schedule[0]?.day ?? 1);
  }, [plan]);

  if (plan.medical_clearance_required) {
    return (
      <section className="card">
        <h2 className="danger">Get a doctor's sign-off first</h2>
        <p>{plan.safety_notice}</p>
        <ul className="list">
          {plan.beginner_first_day_tips.map((tip) => (
            <li key={tip}>{tip}</li>
          ))}
        </ul>
        <button type="button" className="button primary" onClick={onRegenerate}>
          Update my details
        </button>
      </section>
    );
  }

  if (!plan.schedule.length) {
    return (
      <section className="card empty">
        <h2>This saved plan is empty</h2>
        <p className="muted">Generate a fresh plan to get your week back.</p>
        <button type="button" className="button primary" onClick={onRegenerate}>
          Build my plan
        </button>
      </section>
    );
  }

  const day = plan.schedule.find((item) => item.day === activeDay) ?? plan.schedule[0];
  const stats = dayStats(day, progress);
  const weekTotal = plan.schedule.reduce((sum, item) => sum + dayStats(item, progress).total, 0);
  const weekDone = plan.schedule.reduce((sum, item) => sum + dayStats(item, progress).done, 0);

  const copyPlan = async () => {
    const lines = [plan.plan_title, ""];
    plan.schedule.forEach((item) => {
      lines.push(`Day ${item.day} — ${item.focus}${item.is_recovery ? " (recovery)" : ""}`);
      item.exercises.forEach((exercise) => {
        lines.push(`  • ${exercise.name}: ${exercise.sets} x ${exercise.reps}`);
      });
      lines.push("");
    });
    try {
      await navigator.clipboard.writeText(lines.join("\n"));
      setCopied(true);
      setTimeout(() => setCopied(false), 2500);
    } catch {
      setCopied(false);
    }
  };

  return (
    <section className="plan">
      <header className="plan-head">
        <div>
          <p className="eyebrow">{plan.source === "fallback" ? "Curated plan" : "AI-generated plan"}</p>
          <h2>{plan.plan_title}</h2>
          <p className="muted">
            Week progress: {weekDone}/{weekTotal} sets checked
          </p>
        </div>
        <div className="plan-actions">
          <button type="button" className="button ghost" onClick={copyPlan}>
            {copied ? "Copied ✓" : "Copy plan"}
          </button>
          <button type="button" className="button ghost" onClick={onRegenerate}>
            Change details
          </button>
        </div>
      </header>

      {plan.safety_notice && <p className="alert notice">{plan.safety_notice}</p>}

      <div className="tips card soft">
        <h3>Before your first session</h3>
        <ul className="list">
          {plan.beginner_first_day_tips.map((tip) => (
            <li key={tip}>{tip}</li>
          ))}
        </ul>
      </div>

      <nav className="day-tabs" aria-label="Workout days">
        {plan.schedule.map((item) => {
          const itemStats = dayStats(item, progress);
          return (
            <button
              type="button"
              key={item.day}
              className={`day-tab ${item.day === day.day ? "active" : ""} ${
                item.is_recovery ? "recovery" : ""
              }`}
              onClick={() => setActiveDay(item.day)}
            >
              <span>Day {item.day}</span>
              <small>{item.is_recovery ? "Recovery" : `${itemStats.percent}%`}</small>
            </button>
          );
        })}
      </nav>

      <article className="card day-panel">
        <div className="day-head">
          <div>
            <h3>
              Day {day.day}: {day.focus}
              {day.is_recovery && <span className="badge soft">Recovery day</span>}
            </h3>
            <p className="muted small">
              {stats.total > 0 ? `${stats.done} of ${stats.total} sets done` : "Rest, walk and stretch today"}
            </p>
          </div>
          {stats.total > 0 && <ProgressBar percent={stats.percent} />}
        </div>

        <div className="block">
          <h4 className="block-title">Warm-up</h4>
          <ul className="list inline">
            {day.warmup.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>

        <div className="block">
          <h4 className="block-title">{day.is_recovery ? "Mobility" : "Workout"}</h4>
          {day.exercises.length === 0 ? (
            <p className="muted">Nothing scheduled — enjoy the rest.</p>
          ) : (
            <div className="exercise-list">
              {day.exercises.map((exercise, index) => (
                <ExerciseCard
                  key={`${exercise.name}-${index}`}
                  exercise={exercise}
                  day={day.day}
                  index={index}
                  progress={progress}
                  onToggleSet={onToggleSet}
                  onOpen={setOpenExercise}
                />
              ))}
            </div>
          )}
        </div>

        <div className="block">
          <h4 className="block-title">Cool-down</h4>
          <ul className="list inline">
            {day.cooldown.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      </article>

      <div className="plan-footer">
        <button type="button" className="button ghost small" onClick={onResetProgress}>
          Reset checked sets
        </button>
        <span className="hint">Your plan and checkmarks live only in this browser.</span>
      </div>

      {openExercise && <ExerciseModal exercise={openExercise} onClose={() => setOpenExercise(null)} />}
    </section>
  );
}
