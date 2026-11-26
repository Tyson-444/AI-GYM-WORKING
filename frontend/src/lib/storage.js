import { useCallback, useEffect, useState } from "react";

/**
 * Client-side persistence (PRD ADR-001). Every plan and checkbox lives in the
 * user's own browser; the backend never stores a profile.
 */
export function useLocalStorage(key, initialValue) {
  const [value, setValue] = useState(() => {
    try {
      const raw = window.localStorage.getItem(key);
      return raw === null ? initialValue : JSON.parse(raw);
    } catch {
      return initialValue;
    }
  });

  useEffect(() => {
    try {
      window.localStorage.setItem(key, JSON.stringify(value));
    } catch {
      /* private mode / quota: keep working in memory */
    }
  }, [key, value]);

  const reset = useCallback(() => setValue(initialValue), [initialValue]);

  return [value, setValue, reset];
}

export const STORAGE_KEYS = {
  profile: "aigt.profile.v1",
  plan: "aigt.plan.v1",
  progress: "aigt.progress.v1",
  chat: "aigt.chat.v1",
};

export function setKey(day, exerciseIndex, setIndex) {
  return `${day}:${exerciseIndex}:${setIndex}`;
}

export function dayStats(day, progress) {
  if (!day || !day.exercises) return { total: 0, done: 0, percent: 0 };
  const total = day.exercises.reduce((sum, exercise) => sum + (exercise.sets || 0), 0);
  const done = day.exercises.reduce((sum, exercise, exerciseIndex) => {
    let count = 0;
    for (let index = 0; index < (exercise.sets || 0); index += 1) {
      if (progress[setKey(day.day, exerciseIndex, index)]) count += 1;
    }
    return sum + count;
  }, 0);
  return { total, done, percent: total === 0 ? 0 : Math.round((done / total) * 100) };
}
