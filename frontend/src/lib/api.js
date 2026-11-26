// Thin fetch wrapper. The backend contract lives here so components stay dumb.

const BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${BASE}${path}`, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
  } catch (networkError) {
    throw new Error(
      "Could not reach the trainer API. Is the backend running on port 8000?"
    );
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") {
        message = body.detail;
      } else if (Array.isArray(body.detail) && body.detail[0]?.msg) {
        message = body.detail[0].msg;
      }
    } catch {
      /* non-JSON error body, keep the default message */
    }
    throw new Error(message);
  }

  return response.json();
}

export function generatePlan(profile) {
  return request("/api/v1/workout/generate", {
    method: "POST",
    body: JSON.stringify(profile),
  });
}

export function sendChatMessage({ message, userContext, history }) {
  return request("/api/v1/chat", {
    method: "POST",
    body: JSON.stringify({
      message,
      user_context: userContext || {},
      history: history || [],
    }),
  });
}

export function fetchCategories() {
  return request("/api/v1/categories");
}

export function fetchExercises(category) {
  const query = category ? `?category=${encodeURIComponent(category)}` : "";
  return request(`/api/v1/exercises${query}`);
}

export function fetchHealth() {
  return request("/health");
}
