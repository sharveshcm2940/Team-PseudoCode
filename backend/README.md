# IITPals Backend — Web and Mobile Application Development

FastAPI backend for the **IITPals / Team-PseudoCode** Intelligent Tutoring System, migrated from the legacy IT22301 DSA/Java subject to **Web and Mobile Application Development**.

---

## Architecture & ML Integration

- **Curriculum & Seed Data (`app/content/`):**
  - `curriculum.py` and `seed_data.py` consume `ml_models.course_topics` (`PROPOSED_COURSE_ID = "web_mobile_app_dev"`, 12 modules, 18 concepts) as the single authoritative source of concept IDs and prerequisite edges.
  - `web_misconceptions.py` adapts `ml_models.error_diagnosis.WEB_DIAGNOSTIC_RULES` into `MisconceptionRule` instances with zero duplicate catalogs.
- **Backend Intelligence Adapters (`app/intelligence/`):**
  - `bkt.py` and `bkt_engine.py` delegate all Corbett & Anderson BKT equations to `ml_models.bkt.BayesianKnowledgeTracer` and `ml_models.adapters`.
  - `error_classifier.py` delegates error pattern detection to `ml_models.error_diagnosis.error_diagnoser`.
  - `misconceptions.py` enforces candidate (`count = 1`) vs confirmed (`count >= 2`) misconception promotion using the Web & Mobile rule catalog.
  - `scaffolding.py` provides 6-tier progressive scaffolding (`L0`–`L5`) for HTML5, CSS3, JavaScript, DOM, Events, and Form Validation.
  - `state_manager.py` and `routes/execution_routes.py` produce structured ML diagnostics (`ConceptDiagnosticOutput`) and Team 3 learning priorities (`LearningPriorityRecommendation`) via `ml_models.diagnostic_inference` and `ml_models.intervention`.
- **Web Validation & Execution (`app/services/web_execution_service.py`):**
  - **HTML5 & CSS3:** Built-in deterministic static validation via Python's `html.parser` and CSS rule checks (`status: "static_only"` when `WEB_RUNNER_URL` is unset).
  - **JavaScript / DOM / API / SQL Runtime Execution:** Requires configuring an isolated external runner via `WEB_RUNNER_URL`. Untrusted student JS is never executed inside FastAPI, and unconfigured runtime execution explicitly reports `RUNNER_UNCONFIGURED` rather than faking results.
- **AI Tutoring (`app/ai_tutor/` & `ml_models/llm_tutor.py`):**
  - `app/ai_tutor/` uses a local Ollama model (`OLLAMA_BASE_URL`, `OLLAMA_MODEL`) with deterministic Web & Mobile fallbacks when Ollama is offline or the model is missing.
  - `ml_models/llm_tutor.py` supports local Ollama (`OLLAMA_BASE_URL`, `OLLAMA_MODEL`) with strict grounding metadata.

---

## Safe Database Migration Notes (Existing SQLite / PostgreSQL Instances)

`seed_initial_content()` checks for `Subject.code == "web_mobile_app_dev"` and inserts the Web & Mobile curriculum without dropping tables or deleting existing learner records. For existing production databases previously seeded with `IT22301`:
1. Back up the database before startup.
2. Allow `init_db()` (or `seed_initial_content`) to add the `web_mobile_app_dev` subject, modules, concepts, prerequisites, and MVP activities non-destructively.
3. Optionally archive or deactivate (`is_active = False`) legacy `IT22301` activities rather than deleting historical student `Attempt` rows.

---

## Running Tests

From `Team-PseudoCode/backend`:

```powershell
.\venv\Scripts\python.exe -m pytest -v
.\venv\Scripts\python.exe -m pytest ml_models/tests -v
```

---

## JavaScript / DOM Runner (`runner/`)

A small Node service that grades JavaScript and DOM tasks on the server. Start it with:

```bash
cd runner && npm install && npm start      # listens on http://127.0.0.1:8100
# then set WEB_RUNNER_URL=http://127.0.0.1:8100 in backend/.env
```

Each test runs in a fresh Node child process with `--permission` (no file writes, no child processes), an empty
environment, a hard timeout and blocked network/process modules, against a jsdom page. Test protocol: `input` is a
JavaScript expression evaluated after the student's code (compared to `expected`; if it returns nothing, the page
text is compared), or a bare token such as `strict_equality`, which checks that `expected` appears in the source.
**This is process-level isolation for development. For production, run the runner inside a container or VM with no
network access.**

## Faculty access

`/api/v1/faculty/*` requires the header `X-Faculty-Key` matching `FACULTY_API_KEY`. If the key is unset, access is
allowed only when `APP_ENV=development`. There is no student login yet, so treat every learner id as unauthenticated.

## Authentication

Students register and sign in at `/login`; every learner endpoint requires `Authorization: Bearer <token>` and a learner
can only access their own data. Set `AUTH_SECRET` in production (otherwise a random per-process secret is used and tokens
expire on restart). `AUTH_REQUIRED=false` restores the old trust-the-request behaviour for scripts and tests only.
The full endpoint list is in `docs/api_contract.md`.

## Production runner isolation

`runner/Dockerfile` and `runner/docker-compose.yml` run the runner read-only, with all capabilities dropped, resource limits
and on an internal network with no internet access. The backend must join that network (see the compose comments).
