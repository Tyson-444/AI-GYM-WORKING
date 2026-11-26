# Design Doc & PRD: AI Beginner Gym Trainer

## 1. Title, Author, Reviewers, Status, Date
* **Title:** AI Beginner Gym Trainer — AI-Powered Personalized Fitness & Workout Guidance System
* **Tagline:** *Your First Step Towards Fitness, Guided by AI.*
* **Author:** Project Lead / Full-Stack AI Developer
* **Reviewers:** Open-Source Contributors, Fitness Domain Advisors, Technical Leads
* **Status:** Draft / Ready for MVP Implementation (V1.0 Demo)
* **Date:** November 26, 2026

---

## 2. Context
Walking into a gym for the first time is intimidating, and beginners often struggle with "gymtimidation," lack of structured routines, and uncertainty around proper exercise form. What exists today—commercial fitness apps, static PDF workout templates, and expensive personal trainers—is not enough because existing apps gate basic features behind mandatory sign-ups, subscriptions, and complex tracking dashboards built for experienced lifters, while static guides cannot adapt to a beginner's age, available equipment, or physical limitations. To bridge this gap, we need a zero-friction, open-source web application that acts as a Day-1 virtual gym trainer without requiring user accounts or a backend database.

---

## 3. Goals and Non-Goals

### Goals (What this will do)
* **Zero-Friction Onboarding:** Allow users to enter basic parameters (Age, Fitness Goal, Experience Level, Days/Week, Available Equipment, and Optional Limitations/Injuries) and generate a personalized multi-day workout plan without creating an account or logging in.
* **Comprehensive Beginner Guidance:** Deliver structured daily schedules (including recovery days), warm-up/cool-down routines, and coverage across 13 core workout categories (Chest, Back, Shoulders, Biceps, Triceps, Legs, Core, Abs, Cardio, Full Body, Warm-up, Cool-down, and Stretching).
* **Actionable Exercise Education:** Provide step-by-step instructions for every exercise, including sets, repetitions, rest times, common mistakes to avoid, and beginner-friendly alternatives.
* **Interactive AI Fitness Chatbot:** Enable real-time Q&A so beginners can ask practical questions (e.g., *"How to perform squats?"*, *"What should I do on my first gym day?"*).
* **Lightweight Progress Interface:** Let users check off completed exercises and sets during their gym session using client-side state.

### Non-Goals (What this deliberately will NOT do)
* **No User Authentication or Server Database (V1.0):** We will not build login systems, user profiles, or cloud database storage in the MVP demo.
* **No Real-Time Camera Posture Tracking in V1.0:** MediaPipe and OpenCV computer-vision form correction are explicitly deferred to future versions.
* **No Medical Diagnosis or Clinical Rehab:** The AI will offer general fitness modifications for minor limitations, not medical prescriptions.
* **No Nutrition/Calorie Tracking or Video Hosting in V1.0:** Diet plans, BMI/calorie calculators, and hosted demonstration videos are out of scope for the initial release.

---

## 4. Design

### System Architecture Diagram
```text
+-------------------+       HTTP / JSON (REST)       +-------------------------+
|                   |  --------------------------->  |                         |
|  React.js         |  POST /api/generate-plan       |  Python FastAPI         |
|  Frontend         |  POST /api/chat                |  Backend                |
|  (State +         |  <---------------------------  |  (Prompt Engineering &  |
|   localStorage)   |       Structured JSON          |   Safety Guardrails)    |
+-------------------+                                +------------+------------+
                                                                  |
                                                                  | HTTPS / API Key
                                                                  v
                                                     +-------------------------+
                                                     |   External LLM API      |
                                                     |   (Workout & Chat AI)   |
                                                     +-------------------------+
```

### Interfaces Before Internals

#### A. Frontend Interface (React.js + HTML/CSS/JS)
1. **Home & Intake View:** Clean onboarding form collecting `age` (13–100), `goal` (`Weight Loss` | `Muscle Gain` | `General Fitness`), `experience` (`Beginner` | `Intermediate` | `Advanced`), `days_per_week` (2–6), `equipment` (multi-select), and `limitations` (optional text).
2. **Daily Workout Schedule & Progress View:** Interactive day-by-day tabs (e.g., *Day 1: Full Body Introduction*, *Day 2: Recovery*, *Day 3: Full Body Workout*) with completion checkboxes persisted in `localStorage`.
3. **Exercise Detail Drawer/Modal:** Displays execution steps, sets, reps, rest countdown, common mistakes, and beginner alternatives.
4. **Category Explorer:** Quick-filter directory for all 13 workout and mobility categories.
5. **AI Fitness Chatbot Panel:** Persistent conversational widget pre-loaded with beginner starter prompts.

#### B. Backend API Contract (Python FastAPI)

**1. Generate Personalized Workout Plan**
* **Endpoint:** `POST /api/v1/workout/generate`
* **Request Payload:**
```json
{
  "age": 24,
  "fitness_goal": "General Fitness",
  "experience_level": "Beginner",
  "days_per_week": 5,
  "available_equipment": ["Treadmill", "Machines", "Dumbbells"],
  "limitations": "Mild lower back stiffness"
}
```
* **Response Payload (`200 OK`):**
```json
{
  "plan_title": "5-Day Gentle Full-Body Beginner Foundation",
  "beginner_first_day_tips": ["Start light to learn movement patterns", "Rest 60-90s between sets"],
  "schedule": [
    {
      "day": 1,
      "focus": "Full Body Introduction",
      "is_recovery": false,
      "warmup": ["5 min Treadmill Walking", "Arm Circles & Hip Hinges"],
      "exercises": [
        {
          "name": "Machine Chest Press",
          "category": "Chest Workout",
          "sets": 3,
          "reps": "10-12",
          "rest_seconds": 60,
          "instructions": ["Adjust seat so handles align with mid-chest.", "Press forward smoothly without locking elbows."],
          "common_mistakes": ["Arching lower back off the pad", "Dropping weights too quickly"],
          "beginner_alternative": "Wall Push-ups or Incline Push-ups"
        }
      ],
      "cooldown": ["Chest Doorway Stretch (30s)", "Deep Breathing"]
    }
  ]
}
```

**2. AI Fitness Chatbot**
* **Endpoint:** `POST /api/v1/chat`
* **Request Payload:**
```json
{
  "message": "How much rest should I take between sets?",
  "user_context": {
    "experience_level": "Beginner",
    "fitness_goal": "General Fitness"
  }
}
```
* **Response Payload (`200 OK`):**
```json
{
  "reply": "As a beginner focusing on general fitness, aim for 60 to 90 seconds of rest between sets. This gives your muscles enough recovery to maintain good form on your next set without cooling down."
}
```

#### C. Internals (FastAPI + Prompt Engineering)
* **Stateless Orchestration:** FastAPI validates incoming Pydantic models, injects user parameters into structured system prompts (enforcing beginner safety rules, mandatory warm-ups/cool-downs, and strict JSON schema output), and proxies requests to the LLM API.
* **Client-Side Persistence:** The generated JSON plan and checklist progress are saved in the browser's `localStorage` so refreshing the page does not wipe the user's workout.

---

## 5. Alternatives Considered

1. **Static Hardcoded Workout Templates (Rule-Based JSON Only)**
   * *Why it lost:* While fast and free, static templates cannot dynamically adapt exercise selection when a user enters specific combinations like *"45 years old, dumbbells only, knee pain."* It fails the core goal of personalized AI guidance and eliminates conversational Q&A.
2. **Full-Stack App with User Accounts & PostgreSQL Database**
   * *Why it lost:* Requiring registration creates high drop-off friction for first-time gym visitors who just want immediate help. Adding authentication, password resets, and database hosting increases maintenance overhead for an open-source demo without improving the core Day-1 user experience.
3. **Doing Nothing (Relying on Generic Online Articles / Videos)**
   * *Why it lost:* Beginners remain overwhelmed by conflicting fitness advice and lack a unified, step-by-step schedule tailored to their exact starting point.

---

## 6. Sovereignty and Privacy

* **Where Data Lives:** User inputs, generated workout plans, and progress checklists live **exclusively in the user's browser memory (`React State` and `localStorage`)**. Zero personally identifiable information (PII) is stored on backend servers.
* **Dependencies Added:**
  * *Frontend:* React.js (MIT License), standard CSS/JS.
  * *Backend:* Python, FastAPI, Uvicorn, Pydantic (MIT License).
  * *External AI Dependency:* Commercial or open-weight LLM API (e.g., Gemini API / OpenAI API) accessed via server-side environment variables (`LLM_API_KEY`).
* **How Dependencies Can Be Replaced:** The FastAPI backend uses an abstract `LLMClient` service wrapper. If an external LLM provider becomes unavailable, costly, or raises privacy concerns, the backend can be switched to a self-hosted open-source model (e.g., Llama or Mistral via Ollama/vLLM) by changing a single environment endpoint without modifying the React frontend.

---

## 7. Language

* **Affected Languages and Scripts:**
  * **Interface & AI Output Language:** English (Latin script) for V1.0 MVP, written at a clear, accessible 6th–8th grade reading level free of unexplained bodybuilding jargon.
  * **Codebase Languages:** JavaScript/JSX (Frontend), Python 3.10+ (Backend).
* **Evaluation Strategy:**
  * Automated schema validation (Pydantic) ensures every AI response returns valid JSON with all required fields (`instructions`, `common_mistakes`, `beginner_alternative`).
  * Manual prompt-testing rubric across 10 diverse beginner personas (varying ages, equipment, and injuries) to verify clarity, tone, and safety before release.

---

## 8. Evaluation and Rollout

* **Evaluation Gate (Pre-Release Checklist):**
  * 100% valid JSON parsing across 25 consecutive workout generation test runs.
  * End-to-end plan generation latency under `8 seconds`.
  * Safety check: Prompts with injury inputs (e.g., *"lower back pain"*) must automatically exclude high-risk axial-loading exercises (e.g., heavy barbell deadlifts) and suggest safe machine/bodyweight alternatives.
* **Canary / Staged Rollout Plan:**
  * *Phase 1 (Local Dev & Internal Testing):* Verify all 13 workout categories and chatbot prompts locally.
  * *Phase 2 (Public Open-Source Demo):* Deploy frontend (Vercel/Netlify) and FastAPI backend (Render/Railway) with rate limiting (`10 requests/minute per IP`) to prevent API abuse.
  * *Phase 3 (Future V2 Expansion):* Introduce MediaPipe/OpenCV posture detection, diet/calorie tools, and demonstration videos.
* **Key Metrics:**
  * Plan Generation Completion Rate (`Plans Generated / Form Submissions > 95%`).
  * Chatbot Engagement Rate (`% of sessions asking at least 1 follow-up question`).
  * Session Checklist Interaction (`% of users checking off at least 1 exercise`).
* **Rollback Plan:** If LLM API latency spikes or output quality degrades, toggle a backend feature flag (`USE_FALLBACK_PLANS=true`) to serve curated, safety-vetted beginner JSON workout plans immediately while debugging prompt/API issues.

---

## 9. Cost Estimate

Designed as an open-source / demo project, infrastructure and running costs are kept near zero:

* **Hardware Cost:** `$0` (Developers use existing personal machines; cloud hosting uses serverless/container free tiers).
* **People Cost:** `1 Full-Stack AI Developer` (Open-source / academic project build, ~2–3 weeks for MVP).
* **Running Cost (Monthly Demo Traffic — assuming ~1,000 user sessions/month):**
  * *Frontend Hosting (Vercel / GitHub Pages):* `$0.00 / month` (Free tier).
  * *Backend Hosting (Render / Railway Free or Starter Tier):* `$0.00 – $5.00 / month`.
  * *LLM API Token Cost:*
    * Average workout generation: `~400 input tokens` + `~1,200 output tokens` = `1,600 tokens/plan`.
    * Average chatbot exchange (3 turns): `~1,500 tokens/session`.
    * Total monthly usage for 1,000 sessions: `~3.1M tokens/month`.
    * Using a lightweight, fast LLM tier (e.g., Gemini Flash / GPT-4o-mini at `~$0.10–$0.40 per 1M tokens`): **`~$0.50 – $1.25 / month`**.
  * **Total Estimated Running Cost:** **`~$0.50 to $6.25 / month`**.

---

## 10. Open Questions

1. **Injury & Limitation Guardrails:** How strictly should the system restrict workout generation when a user enters severe medical conditions (e.g., *"recent heart surgery"* or *"herniated disc"*)—should it display a hard stop advising physician clearance before generating exercises?
2. **State Persistence Across Devices:** Is `localStorage` sufficient for the open-source demo, or should we add a one-click **"Export Plan as PDF / Copy Shareable Link"** button so users can easily view their routine on their phone at the gym?
3. **LLM Output Consistency:** Should the 13 static workout categories (Chest, Back, Warm-up, etc.) be generated dynamically on click, or pre-cached as fast JSON templates with AI customization on demand to save latency and API tokens?

---

## Appendix: Architecture Decision Record (ADR-001)

* **1. Context:** We need to store and retrieve a beginner's generated workout plan and daily checklist progress during their gym visit without forcing them to sign up or maintain a backend database.
* **2. Options:**
  1. *Do Nothing (In-Memory React State only):* Refreshing the mobile browser at the gym wipes the entire workout plan.
  2. *Backend Database + Anonymous Session Cookies:* Requires database hosting, cleanup cron jobs, and backend state management.
  3. *Browser `localStorage` Persistence:* Saves the generated JSON plan and progress checkboxes locally on the user's device.
* **3. Decision:** We will store generated workout plans and exercise completion progress in the browser's `localStorage` with a reset option, avoiding any server-side database for V1.0.
* **4. Owner and Date:** Project Lead — November 26, 2026.
* **5. Consequences:**
  * *What becomes easier:* Zero-latency state recovery on page reload, `$0` database infrastructure cost, and complete user data privacy.
  * *What becomes harder:* Users cannot sync their workout progress across different devices (e.g., generating on a laptop and viewing on a phone) unless they use the same device or export the plan.
* **6. Reversal Condition:** If user feedback shows that `>30%` of beginners generate their plan on a desktop computer and struggle to transfer it to their mobile phone at the gym, we will add an export/shareable URL encoder or lightweight cloud sync in V2.0.