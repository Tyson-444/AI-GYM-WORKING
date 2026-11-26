# AI Beginner Gym Trainer

**Your first step towards fitness, guided by AI.**

A zero-friction web app that turns six answers about your age, goal, equipment and
limitations into a complete, safe, 7-day beginner workout plan — with step-by-step
form cues and an AI coach you can ask questions. No account. No login. No database.

> Built from [`product_requirements_design_doc_ai_beginner_gym_trainer.md`](./product_requirements_design_doc_ai_beginner_gym_trainer.md) (PRD v1.0).

---

## What it does

| Capability | Where |
| --- | --- |
| Intake form (age, goal, experience, days/week, equipment, limitations) | `frontend/src/components/IntakeForm.jsx` |
| 7-day plan: training days **and** recovery days, warm-up + cool-down every day | `POST /api/v1/workout/generate` |
| Per-exercise instructions, common mistakes, beginner alternative | `ExerciseModal` + API contract |
| Interactive checklist with rest timer, persisted in `localStorage` | `PlanView`, `ExerciseModal` |
| Category explorer across all 13 categories (free, no LLM cost) | `GET /api/v1/categories`, `GET /api/v1/exercises` |
| AI fitness chatbot with starter prompts | `POST /api/v1/chat` |
| Safety guardrails: injury-aware filtering, medical hard-stop | `backend/app/safety.py` |
| Rollback switch to curated plans | `USE_FALLBACK_PLANS=true` |

The 13 categories: Chest, Back, Shoulders, Biceps, Triceps, Legs, Core, Abs, Cardio,
Full Body, Warm-up, Cool-down, Stretching.

## Architecture

```text
React (Vite)                              FastAPI                     LLM provider
┌────────────────────┐   JSON/HTTPS   ┌────────────────────┐      ┌──────────────────┐
│ state + localStor. │ ─────────────► │ Pydantic contract  │ ───► │ Gemini / OpenAI  │
│ no accounts        │ ◄───────────── │ safety + fallback  │ ◄─── │ / Ollama / vLLM  │
└────────────────────┘                └────────────────────┘      └──────────────────┘
```

* **Stateless server.** Nothing about the user is stored or logged as PII.
* **Fail-safe by design.** No API key, a timeout, or invalid JSON all fall back to a
  curated plan from `backend/app/exercise_library.py` — the app never shows an error page.
* **Swap the model with one env var.** `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_MODEL`.
  Point `LLM_BASE_URL` at Ollama or vLLM to run fully self-hosted.

## Quick start

```bash
git clone https://github.com/Tyson-444/AI-GYM-WORKING.git
cd AI-GYM-WORKING
```

### Backend (Python 3.10+)

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows;  source .venv/bin/activate  on macOS/Linux
pip install -r requirements.txt
copy .env.example .env          # cp on macOS/Linux
# optional: add LLM_API_KEY to .env (everything works without it)
uvicorn app.main:app --reload --port 8000
```

API docs: <http://127.0.0.1:8000/docs>

### Frontend (Node 18+)

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. Vite proxies `/api` to port 8000, so no CORS setup is
needed in development.

### Run the tests

```bash
cd backend
pytest            # 18 offline tests: contract, safety, fallback, rate limiting
```

## Configuration

All variables are optional — the app runs in curated mode with none of them set.

| Variable | Default | Purpose |
| --- | --- | --- |
| `LLM_PROVIDER` | `gemini` | `gemini`, `openai`, `openai-compatible`, `ollama`, `vllm`, `none` |
| `LLM_MODEL` | `gemini-2.0-flash` / `gpt-4o-mini` | Model slug |
| `LLM_API_KEY` | – | Server-side only, never exposed to the browser |
| `LLM_BASE_URL` | provider default | e.g. `http://localhost:11434/v1` for Ollama |
| `LLM_TIMEOUT_SECONDS` | `25` | Request timeout before falling back |
| `LLM_GENERATION_RETRIES` | `1` | Schema-invalid retries before falling back |
| `USE_FALLBACK_PLANS` | `false` | `true` = never call the LLM (PRD rollback switch) |
| `RATE_LIMIT_REQUESTS` / `RATE_LIMIT_WINDOW_SECONDS` | `10` / `60` | Per-IP abuse protection |
| `ALLOWED_ORIGINS` | localhost:5173 | CORS allow-list |
| `VITE_API_BASE_URL` | – | Frontend build-time API origin (empty = same origin) |

## API

```http
POST /api/v1/workout/generate
{
  "age": 24, "fitness_goal": "General Fitness", "experience_level": "Beginner",
  "days_per_week": 5, "available_equipment": ["Treadmill", "Machines", "Dumbbells"],
  "limitations": "Mild lower back stiffness"
}
→ { "plan_title": "...", "schedule": [ …7 days… ], "safety_notice": "...", "source": "llm" }

POST /api/v1/chat
{ "message": "How much rest between sets?", "user_context": { "experience_level": "Beginner" } }
→ { "reply": "...", "source": "fallback" }

GET /api/v1/categories        GET /api/v1/exercises?category=Legs%20Workout
GET /api/v1/options           GET /health
```

Responses always include `source` (`llm` or `fallback`) so the UI can be honest about
what actually generated the plan.

## Safety model

1. **Hard stop.** Limitations mentioning cardiac conditions, a herniated disc, recent
   surgery, pregnancy, fracture and similar return `medical_clearance_required: true`
   with an empty schedule and advice to see a clinician.
2. **Pattern bans.** Minor limitations (lower back, knee, shoulder, wrist, hip, ankle,
   neck, asthma…) ban matching movement keywords before any plan is returned — including
   plans authored by the LLM (`filter_exercises` in `safety.py`).
3. **Prompt hygiene.** Limitations are sanitised against prompt-injection phrases.
4. **No clinical claims.** The chatbot refuses diagnosis, supplements and prescriptions,
   and redirects pain/injury questions to a professional.

## Deployment

**Single container (serves API + built frontend):**

```bash
docker build -t ai-gym-trainer .
docker run -p 8000:8000 -e LLM_API_KEY=your-key ai-gym-trainer
# open http://localhost:8000
```

**Render / Railway:** `render.yaml` is included — connect the repo and set
`LLM_API_KEY` as a secret environment variable.

**Split hosting:** deploy `frontend/` to Vercel/Netlify with
`VITE_API_BASE_URL=https://your-api-host`, and the backend to Render/Railway with
`ALLOWED_ORIGINS=https://your-frontend-host`.

## Project layout

```text
backend/
  app/
    main.py              FastAPI app, CORS, rate limiting, optional static frontend
    config.py            env-driven settings and feature flags
    schemas.py           Pydantic contracts (request/response)
    prompts.py           plan + chat system prompts, JSON schema instructions
    llm_client.py        Gemini and OpenAI-compatible clients behind one interface
    plan_service.py      orchestration, JSON extraction, retries, sanitising
    chat_service.py      chat orchestration with graceful degradation
    safety.py            clearance rules, pattern bans, prompt hygiene
    fallback_planner.py  deterministic 7-day plan builder
    fallback_chat.py     offline canned coach answers
    exercise_library.py  curated exercises for all 13 categories
  tests/test_api.py      offline contract + safety tests
frontend/
  src/components/        IntakeForm, PlanView, ExerciseModal, CategoryExplorer, ChatPanel
  src/lib/               api client, localStorage hooks, no-dependency state
```

## Out of scope (by design)

Accounts and cloud sync · camera-based posture detection · nutrition/calorie tracking ·
hosted demo videos · clinical rehab. See PRD §3 and the V2 roadmap (MediaPipe form
checking, PDF export, optional sync) in the PRD's open questions.

## Privacy

Plans, checkmarks and chat history live in your browser's `localStorage` only. The
backend keeps request data in memory for the duration of a single request and stores
nothing (ADR-001).

## License

MIT — see [LICENSE](./LICENSE). Educational fitness guidance only, not medical advice.
