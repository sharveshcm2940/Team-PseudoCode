# Team 2 ML Subsystem — Web and Mobile Application Development

This directory (`Team-PseudoCode/backend/ml_models/`) contains the standalone, database-independent Machine Learning and Diagnostic Intelligence package for **IITPals**, adapted for **Web and Mobile Application Development**.

> **Status Distinction:**
> - **Implemented & Unit-Tested:** Course taxonomy (`course_topics.py`), Web/Mobile BKT (`bkt.py`), Web/Mobile rule-based error diagnosis (`error_diagnosis.py`), feature engineering (`feature_engineering.py`), explainable diagnostic inference & reassessment comparison (`diagnostic_inference.py`), Team 3 priority handoff (`intervention.py`), bounded local Ollama tutor helper (`llm_tutor.py`, tested with mocked HTTP), structured schemas (`schemas.py`), and backend compatibility adapters (`adapters.py`).
> - **Proposed (Not Institutional Standard):** The 12-module course taxonomy (`PROPOSED_COURSE_ID = "web_mobile_app_dev"`), heuristic initial BKT priors, and the dataset annotation schema (`dataset_schema.py`).
> - **Unverified / Not Yet Available:** Empirical parameter calibration, live backend route integration (backend files under `app/` were intentionally left untouched), live end-to-end execution against a running Ollama server, and supervised classification models (blocked until human-labelled data is collected).

---

## 1. Architecture & Team Responsibility Boundaries

| Team / Component | Owned Responsibilities | Out of Scope for `ml_models/` |
| :--- | :--- | :--- |
| **Team 1 (Curriculum)** | Student profiles, syllabus knowledge base, shared course/module/concept IDs, prerequisites, learning resources | Persisting syllabus tables or editing `app/content/` |
| **Team 2 (ML — this package)** | Feature engineering, concept mastery estimation (BKT), knowledge-gap detection, error-pattern classification, misconception inference, evidence aggregation, diagnostic confidence, reassessment analysis, structured diagnostic outputs | FastAPI routers, SQLAlchemy sessions, auth, authoritative code execution |
| **Team 3 (Tutoring)** | Personalised explanations, teaching interventions, guided learning, hints, learning resources | Duplicating full teaching plans or overriding BKT mastery |
| **Backend Team** | APIs, auth, DB persistence, assessment records, submission snapshots, evaluation, orchestration | Modified only by backend team via integration |

All modules in `ml_models/` are pure Python and Pydantic/dataclasses with zero dependency on FastAPI or SQLAlchemy sessions.

---

## 2. Course Topic Taxonomy (`course_topics.py`, `topics.py`)

Active DSA-only topic defaults were removed from the ML package and replaced with an extensible proposed taxonomy for **Web and Mobile Application Development** (`web_mobile_app_dev`), spanning 12 proposed modules (with mobile initially represented through responsive web design and PWA concepts).

### Initial Six MVP Concepts

| Concept ID | Display Name | Module | Prerequisites |
| :--- | :--- | :--- | :--- |
| `html_forms` | HTML Forms | 1: Web Foundations and HTML5 | `html_semantics` |
| `css_flexbox` | CSS Flexbox | 2: CSS3 Styling and Layout Systems | `css_box_model_selectors` |
| `js_variables_functions` | JavaScript Variables and Functions | 3: JavaScript Programming Fundamentals | `[]` |
| `dom_manipulation` | DOM Manipulation | 4: DOM Manipulation | `html_semantics`, `js_variables_functions` |
| `event_handling` | Event Handling | 5: Browser Events and Interactivity | `dom_manipulation`, `js_variables_functions` |
| `form_validation` | Form Validation | 6: Forms and Input Validation | `html_forms`, `event_handling` |

Additional proposed concepts cover `html_semantics`, `css_box_model_selectors`, `css_grid_responsive`, `js_control_flow_arrays`, `responsive_design`, `browser_apis`, `async_js_rest_apis`, `backend_http_routing`, `databases_sql`, `testing_debugging`, `web_security_basics`, and `pwa_fundamentals`. New concepts can be added dynamically via `CourseTaxonomy.register_concept(...)`.

---

## 3. BKT Methodology (`bkt.py`)

`BayesianKnowledgeTracer` implements standard Corbett & Anderson (1995) Bayesian Knowledge Tracing per `(learner_id, concept_id)` pair:

- **Posterior update** given observation $O \in \{\text{Correct}, \text{Incorrect}\}$:
  - If Correct: $P(L_t \mid O) = \frac{P(L_t)(1 - P(S))}{P(L_t)(1 - P(S)) + (1 - P(L_t))P(G)}$
  - If Incorrect: $P(L_t \mid O) = \frac{P(L_t)P(S)}{P(L_t)P(S) + (1 - P(L_t))(1 - P(G))}$
- **Learning transition**:
  - $P(L_{t+1}) = P(L_t \mid O) + (1 - P(L_t \mid O))P(T)$

Key properties:
- **Per-concept configurable parameters:** `p_init`, `p_learn`, `p_guess`, `p_slip`, `mastery_threshold`.
- **Calibration honesty:** Every default `SkillParameters` has `is_calibrated=False` because no labelled historical dataset is available for empirical EM/grid-search fitting.
- **Distinct from raw score:** `BKTResult` and `LearnerConceptState` expose `estimated_mastery` separately from `raw_accuracy`.
- **Numerical safety:** Validates `NaN`, `inf`, `bool`, and out-of-range inputs; safely handles zero denominators (`EPSILON = 1e-9`) and clamps probabilities to `[0.0, 1.0]`.
- **Batch & serialization:** Supports `update_batch`, `update_multi_concept`, `reset_concept`, `reset_all`, `to_dict()`, and `from_dict()`.

---

## 4. Web & Mobile Error Diagnosis (`error_diagnosis.py`)

`ProgrammingErrorDiagnoser` analyzes supplied source code, validator/linter output, runtime logs, and test failures (default `technology="auto"`, no longer `"java"`). It does **not** compile, execute, or authoritatively grade submissions.

Covered diagnostic domains (each rule has a stable `error_code`, `concept_id`, `category`, `description`, `evidence_conditions`, `severity`, `priority`, `explanation`, `confidence`, and `supporting_evidence_refs`):
- **HTML:** `HTML_SEMANTIC_MISUSE`, `HTML_INVALID_NESTING`, `HTML_MISSING_LABEL`, `HTML_MISSING_ALT`, `HTML_FORM_STRUCTURE`, `HTML_ATTRIBUTE_USAGE`
- **CSS:** `CSS_MARGIN_PADDING_CONFUSION`, `CSS_SELECTOR_SPECIFICITY`, `CSS_BOX_MODEL`, `CSS_FLEXBOX_AXIS`, `CSS_GRID_VS_FLEXBOX`, `CSS_FIXED_WIDTH_OVERFLOW`, `CSS_RESPONSIVE_BREAKPOINT`
- **JavaScript:** `JS_SCOPE_CONFUSION`, `JS_EQUALITY_COERCION`, `JS_RETURN_VALUE`, `JS_ARRAY_METHOD_MISUSE`, `JS_SYNTAX_ERROR`, `JS_VARIABLE_FUNCTION_ERROR`, `JS_CONDITIONAL_LOOP_LOGIC`
- **DOM & Events:** `DOM_SELECTOR_ERROR`, `DOM_TEXT_VS_HTML`, `EVENT_LISTENER_ATTACHMENT`, `EVENT_BUBBLING_MISUNDERSTANDING`, `EVENT_PREVENT_DEFAULT`, `DOM_UPDATE_ERROR`
- **Async JS & APIs:** `ASYNC_UNHANDLED_PROMISE`, `ASYNC_AWAIT_MISUSE`, `API_MISSING_JSON_PARSE`, `API_IGNORED_HTTP_STATUS`, `API_FETCH_HANDLING`
- **Forms & Security:** `FORM_VALIDATION_ERROR`, `SEC_VALIDATION_VS_SANITIZATION`, `SEC_CLIENT_ONLY_VALIDATION`, `SEC_UNSAFE_HTML_INSERTION`, `SEC_XSS_CSRF_SQLI_MISCONCEPTION`, `SEC_EXPOSED_SECRETS`
- **Backend & SQL:** `BACKEND_HTTP_METHOD`, `BACKEND_ROUTE_VS_QUERY`, `BACKEND_REQ_RES_HANDLING`, `SQL_UNSAFE_CONCATENATION`, `SQL_SYNTAX_ERROR`, `SQL_CONSTRAINT_ERROR`, `DATABASE_CONNECTION_ERROR`, `BACKEND_CRUD_LOGIC`
- **Mobile Web / PWA:** `MOBILE_UI_ERROR`, `MOBILE_NAVIGATION_ERROR`

**Misconception Rule:** A single failed test or single error produces `one_off_error` (`misconception=False`). `possible_misconception` (`misconception=True`) requires repeated relevant evidence across distinct tasks via `diagnose_history(...)` or `prior_error_history`. Positive reassessment and clean passes (`is_passed=True`) yield `POSITIVE_EVIDENCE`.

---

## 5. Feature Engineering (`feature_engineering.py`)

`extract_concept_features` validates `AssessmentEvidenceEvent` items and computes `ConceptFeatures` per concept while enforcing:
1. **Conceptual vs practical separation:** `conceptual_correct_rate` and `practical_correct_rate` are tracked independently.
2. **Assisted vs independent separation:** `independent_correct_rate` excludes `was_assisted=True` attempts.
3. **Completion time excluded from ability:** `time_spent_seconds` is never used to infer mastery or ability.
4. **Missing evidence != incorrect:** `is_correct=None` increments `missing_evidence_count` and is excluded from correctness denominators.
5. **Full provenance:** Every `ConceptFeatures` retains `supporting_evidence_ids`.

---

## 6. Diagnostic States & Reassessment (`diagnostic_inference.py`)

`DiagnosticInferenceEngine` classifies each concept into one of six states:

| State | Criteria Summary |
| :--- | :--- |
| `INSUFFICIENT_EVIDENCE` | Fewer than `min_evidence_for_diagnosis` (default: 2) valid graded attempts |
| `POSSIBLE_MISCONCEPTION` | Same error code recurs `>= 2` times across `>= 2` distinct tasks without strong independent mastery |
| `RECURRING_ERROR` | Error code recurs `>= 2` times (e.g., on the same task) without strong independent mastery |
| `KNOWLEDGE_GAP` | Sufficient evidence with low BKT mastery (`< 0.50`) or weak independent accuracy (`< 0.50`), with prerequisite gaps flagged |
| `DEVELOPING` | Moderate mastery (`0.50..0.85`) or assisted-only success (assisted success cannot trigger `STRONG`) |
| `STRONG` | BKT mastery `>= 0.85`, `>= 2` independent attempts, independent accuracy `>= 0.75`, and no recurring errors |

`compare_reassessment(...)` compares before/after states and follow-up events, explicitly enforcing that **a single correct reassessment cannot mark a concept mastered** (`INSUFFICIENT_FOLLOWUP`).

### Structured Output Example (`ConceptDiagnosticOutput`)

```json
{
  "student_id": 101,
  "course_id": "web_mobile_app_dev",
  "assessment_id": "quiz_mod2_01",
  "concept_id": "css_flexbox",
  "mastery_estimate": 0.2814,
  "raw_independent_score": 0.0,
  "raw_overall_score": 0.0,
  "mastery_status": "in_progress",
  "diagnosis_state": "POSSIBLE_MISCONCEPTION",
  "error_category": "css_flexbox_error",
  "confidence": 0.67,
  "evidence_count": 2,
  "supporting_evidence_ids": ["e1", "e2"],
  "reason": "Repeated error pattern(s) ['CSS_FLEXBOX_AXIS'] observed across multiple tasks...",
  "recommended_priority": "critical",
  "reassessment_status": "not_reassessed",
  "model_version": "2.0.0-web-diagnostic-rules",
  "prerequisite_gaps": []
}
```

---

## 7. Team 3 Handoff (`intervention.py`)

`LearningPriorityPlanner.recommend_priorities(...)` converts diagnostic outputs into `LearningPriorityRecommendation` objects containing `concept_id`, `concept_name`, `priority`, `reason`, `supporting_evidence_ids`, `suggested_learning_focus`, and `reassessment_needed` — without generating lessons or duplicating `app/intelligence/intervention.py`.

---

## 8. Ollama Tutor Configuration & Boundaries (`llm_tutor.py`)

- Local Ollama configuration via `.env`:
  - `OLLAMA_BASE_URL=http://localhost:11434`
  - `OLLAMA_MODEL=llama3.2`
- Bounded role: `LLMTutor` does not grade submissions, determine mastery, or independently declare misconceptions.
- Grounding integrity: `TutorResponse.is_grounded` is `True` **only** when non-empty `approved_content` is supplied; otherwise `grounding_status="ungrounded_no_approved_content"`.

---

## 9. Dataset Availability & Labelling Plan (`dataset_schema.py`)

No labelled historical Web & Mobile learner dataset exists in this repository. Therefore:
- No synthetic dataset was fabricated and no precision/recall/F1 claims are reported.
- Deterministic rules + BKT + explainable inference remain the active baseline.
- `LabelledDiagnosticRecord` and `ANNOTATION_PLAN_METADATA` in `dataset_schema.py` define the schema and inter-annotator requirements (`kappa >= 0.75`, student-grouped splits) before any future Decision Tree or Random Forest model may be trained.

---

## 10. Known Limitations & Backend Integration Requirements

1. **Uncalibrated BKT Priors:** Initial per-concept BKT parameters are heuristic priors (`is_calibrated=False`) until real learner interaction logs are collected.
2. **Backend Integration Status:** Backend modules (`app/content/`, `app/intelligence/`, `app/services/web_execution_service.py`, `app/routes/execution_routes.py`, `app/routes/tutoring_routes.py`) have been migrated to Web and Mobile Application Development and connect to `ml_models/` via `ml_models.adapters`, `ml_models.diagnostic_inference`, `ml_models.course_topics`, `ml_models.error_diagnosis`, and `ml_models.intervention`.
3. **Remaining External Integration Items:**
   - Configure `WEB_RUNNER_URL` if isolated live JavaScript/DOM/API runtime execution is required beyond the built-in static HTML5/CSS3 validators.
   - Collect anonymized, human-annotated learner records using `ml_models/dataset_schema.py` before calibrating BKT parameters or evaluating supervised classifiers.

---

## 11. Running ML Unit Tests

From `Team-PseudoCode/backend`:

```powershell
.\.venv-ml\Scripts\python.exe -m pytest ml_models/tests -v
```

All Ollama tests mock `httpx.post` and do not require a running Ollama server.
