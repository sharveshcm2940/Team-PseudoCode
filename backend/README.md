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
  - `app/ai_tutor/` supports Google Gemini (`GEMINI_API_KEY`) with deterministic Web & Mobile fallbacks when unconfigured.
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
