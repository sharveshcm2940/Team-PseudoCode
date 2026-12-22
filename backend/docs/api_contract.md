# API contract (v1)

Base path: `/api/v1`. All JSON responses use the envelope `{ success, message, data, error, timestamp }`.
Interactive docs: `/docs`.

## Authentication
- `POST /auth/register` `{student_id, full_name, email, password(8+)}` → `{token, learner}`
- `POST /auth/login` `{student_id, password}` → `{token, learner}` (5 failures per 5 minutes per id+IP → 429)
- `GET /auth/me`
- Send `Authorization: Bearer <token>` on every learner endpoint. With `AUTH_REQUIRED=true` (default) a missing or
  invalid token is **401**, and asking for another learner's data is **403**. A learner id in a body or path is
  optional: the token's identity is used, and a different id is refused.
- Faculty endpoints use `X-Faculty-Key` (`FACULTY_API_KEY`); with no key set they are open only in `APP_ENV=development`.

## Course and content
| Method | Path | Notes |
|---|---|---|
| GET | `/courses` | course list |
| GET | `/courses/{course_id}/topics` | topic ids/codes, modules, prerequisites, `activity_ids` |
| GET | `/problems` / `/problems/{id}` | activities. Questions return `question {format, multi, options}` and **never** the answer key. Hidden checks are not returned. |

## Attempts
- `POST /attempts` — unified: `{activity_id, answer:{code,language | selected,text,session_id}, include_tutor?}` →
  `{attempt_id, activity_id, topic_code, correct, score, mastery:{probability,status,is_estimate}, diagnosis[], intervention, tutor?, evaluation}`.
  Correctness is computed on the server. `mastery.status`: `emerging` (<0.40), `developing`, `mastered` (≥0.85); thresholds are product config.
- Lower-level: `POST /execution/run|submit` (code), `POST /assessments/answer` (questions), `GET /execution/history/{id}`.
- Question formats: `mcq`, `multi_select`, `output_prediction`, `debugging`, `scenario`.
- Timed quiz: `POST /assessments/sessions`, `GET /assessments/sessions/{id}`, `POST /assessments/sessions/{id}/finish`.
  The server owns the deadline (`QUIZ_TIME_LIMIT_MINUTES`, or the faculty setting). Late answers and repeat answers → **409**.
- Graders: HTML/CSS static checks (always available); JavaScript, DOM and SQL need the runner (`WEB_RUNNER_URL`, see `runner/`).
  Without it these report `Runner Unconfigured` and are never faked.
- Each code submission stores which check-set version it was graded against (`submission_versions.tests_sha256`, `grader`).

## Learner data
- `GET /learners/{id}/mastery`, `/attempts?topic_id=&limit=&offset=`, `/report`, `/profile`.

## Knowledge-gap report (`GET /learners/{id}/report`)
Observed facts are separate from inferences. Fields per concept: `concept_id`, `model_version`, `diagnosis_state`
(`STRONG | DEVELOPING | NEEDS_ATTENTION | INSUFFICIENT_EVIDENCE`), `estimated_mastery`, `evidence_count`,
`supporting_attempt_ids`, `trend`, `first_score`, `latest_score`, `change` (`IMPROVED | DECLINED | UNCHANGED | NONE`),
`recommended_priority`. Fields per error: `concept_id`, `rule_code`, `diagnosis_state`
(`ONE_OFF_ERROR | RECURRING_ERROR | POSSIBLE_MISCONCEPTION`), `confidence` (`low | moderate`, a rule-specificity label,
not a probability), `supporting_attempt_ids`, `reassessment_status` (`PENDING | IMPROVED | PERSISTENT`),
`faculty_review`. `next_priorities[]` is the structured hand-off for Team 3 (`topic_code`, `priority`, `reason`).
`assessment_score` is the mean of the latest score per task and is **not** mastery.

## Faculty (`/faculty/*`)
`overview`, `students/{id}/report`, `students/{id}/reviews` (confirm/dismiss a finding), `export.csv` (pseudonymous ids only),
`activities` + `activities/{id}/visibility` (hide/show checks), `quiz-settings` (time limit).

## Errors
Non-2xx responses keep the envelope with `success=false` and a human-readable `message`. 401 = sign in, 403 = not yours,
404 = unknown id, 409 = conflict (late or repeated answer), 422 = invalid input, 429 = too many sign-in attempts.
