"""
Web and Mobile Code Validation & Execution Routes.
Integrates WebExecutionService, cognitive misconception diagnosis, Attempt/Submission persistence,
BKT LearnerSkillState updates, and Team 2 ML diagnostic inference.
"""

from datetime import datetime, timezone
import hashlib
import json
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.content.web_misconceptions import get_default_web_rules
from app.core.auth import get_auth_learner_id, resolve_learner
from app.core.database import get_db
from app.crud.crud_skill_state import learner_skill_state
from app.intelligence.intervention_selector import AdaptiveInterventionSelector
from app.intelligence.misconception_engine import MisconceptionEngine
from app.models.activity import Activity
from app.models.assessment_session import SubmissionVersion
from app.models.attempt import Attempt
from app.models.code_submission import CodeSubmission
from app.models.execution_result import ExecutionResult
from app.models.intervention import Intervention
from app.schemas.submission import (
    CodeSubmissionRequest,
    ExecutionResultResponse,
    SubmissionResponse,
    TestCaseResult,
)
from app.services.web_execution_service import web_execution_service
from app.content.assessment_items import QUESTION_FORMATS
from app.utilities.exceptions import AppException, ResourceNotFoundException
from app.utilities.response import ApiResponse, success_response
from ml_models.adapters import (
    evidence_event_from_backend_attempt,
    summarize_diagnostics_for_backend,
)
from ml_models.course_topics import COURSE_TAXONOMY
from ml_models.diagnostic_inference import diagnostic_inference_engine
from ml_models.intervention import learning_priority_planner

router = APIRouter()
diagnostic_engine = MisconceptionEngine(rules=get_default_web_rules())


async def _evaluate_code_against_test_cases(
    code: str,
    language: str,
    raw_test_cases: List[Dict[str, Any]],
    only_public: bool = False,
) -> Dict[str, Any]:
    """Helper to evaluate Web/Mobile code against test cases using WebExecutionService."""
    test_case_results: List[TestCaseResult] = []
    passed_count = 0
    first_error = None
    all_passed = True
    total_time = 0.0
    status_str = "Accepted"
    compilation_error = None
    runtime_error = None

    cases_to_run = (
        [tc for tc in raw_test_cases if not tc.get("is_hidden", False)]
        if only_public
        else raw_test_cases
    )

    # If an activity has no explicit test cases yet, run structural validation once
    if not cases_to_run:
        cases_to_run = [{"id": 1, "input": "structure", "expected": "", "is_hidden": False}]

    for tc in cases_to_run:
        exec_result = await web_execution_service.execute_web_code(
            source_code=code,
            language=language,
            stdin_input=tc.get("input", ""),
            expected_output=tc.get("expected"),
        )

        tc_passed = exec_result.get("is_passed", False)
        err_type = exec_result.get("error_type")

        if exec_result.get("compile_output") and not compilation_error:
            compilation_error = exec_result.get("compile_output")
            status_str = exec_result.get("status") or "Validation Error"
            first_error = compilation_error

        if exec_result.get("stderr") and not runtime_error:
            runtime_error = exec_result.get("stderr")
            if status_str not in ("Validation Error", "Unsupported Language"):
                status_str = exec_result.get("status") or "Runtime Error"
                first_error = runtime_error

        if err_type == "TIME_LIMIT_EXCEEDED" and status_str not in ("Validation Error", "Runtime Error"):
            status_str = "Time Limit Exceeded"
            first_error = "Execution timed out."

        if err_type in ("RUNNER_UNCONFIGURED", "UNSUPPORTED_LANGUAGE"):
            status_str = exec_result.get("status") or status_str

        if tc_passed:
            passed_count += 1
        else:
            all_passed = False
            if not first_error:
                first_error = f"Expected '{tc.get('expected', '')}' but got '{(exec_result.get('stdout') or '').strip()}'"
                if status_str not in ("Validation Error", "Runtime Error", "Time Limit Exceeded", "Runner Unconfigured", "Unsupported Language"):
                    status_str = "Wrong Answer"

        total_time += exec_result.get("execution_time_ms", 0.0)

        if not tc.get("is_hidden", False) or only_public:
            test_case_results.append(
                TestCaseResult(
                    test_case_id=tc["id"],
                    passed=tc_passed,
                    input=tc.get("input", ""),
                    expected_output=tc.get("expected", ""),
                    actual_output=exec_result.get("stdout"),
                    error=exec_result.get("compile_output") or exec_result.get("stderr"),
                    execution_time_ms=exec_result.get("execution_time_ms"),
                )
            )

    if not all_passed and status_str == "Accepted":
        status_str = "Wrong Answer"

    return {
        "status_str": status_str,
        "all_passed": all_passed,
        "passed_count": passed_count,
        "total_cases": len(cases_to_run),
        "total_time": round(total_time, 2),
        "test_case_results": test_case_results,
        "first_error": first_error,
        "compile_error": compilation_error,
        "runtime_error": runtime_error,
    }


@router.post("/run", response_model=ApiResponse[ExecutionResultResponse], summary="Validate or run Web/Mobile code")
async def run_code(
    payload: CodeSubmissionRequest,
    db: Session = Depends(get_db),
    auth_id: Optional[int] = Depends(get_auth_learner_id),
):
    payload.learner_id = resolve_learner(auth_id, payload.learner_id)
    """
    Dry-run validation/execution endpoint for HTML, CSS, JavaScript, or SQL submissions.
    Does not finalize or lock official assessment scores.
    """
    activity_obj = db.query(Activity).filter(Activity.id == payload.problem_id).first()
    if not activity_obj:
        raise ResourceNotFoundException("Activity", payload.problem_id)
    if activity_obj.activity_type in QUESTION_FORMATS:
        raise AppException("This activity is a question. Use /assessments/answer.", status_code=400)

    raw_test_cases = json.loads(activity_obj.test_cases_json or "[]")
    eval_data = await _evaluate_code_against_test_cases(
        code=payload.code,
        language=payload.language,
        raw_test_cases=raw_test_cases,
        only_public=False,
    )

    response_payload = ExecutionResultResponse(
        status=eval_data["status_str"],
        is_passed=eval_data["all_passed"],
        test_cases_passed=eval_data["passed_count"],
        total_test_cases=eval_data["total_cases"],
        test_case_results=eval_data["test_case_results"],
        compile_error=eval_data["compile_error"],
        runtime_error=eval_data["runtime_error"],
        execution_time_ms=eval_data["total_time"],
        memory_kb=0.0,
        bkt_updated_mastery=None,
        triggered_intervention=None,
    )

    return success_response(
        data=response_payload,
        message=f"Validation/run completed: {eval_data['status_str']} ({eval_data['passed_count']}/{eval_data['total_cases']} passed)",
    )


@router.post("/submit", response_model=ApiResponse[ExecutionResultResponse], summary="Submit solution for assessment")
async def submit_code(
    payload: CodeSubmissionRequest,
    db: Session = Depends(get_db),
    auth_id: Optional[int] = Depends(get_auth_learner_id),
):
    payload.learner_id = resolve_learner(auth_id, payload.learner_id)
    """
    Submits Web/Mobile code for evaluation.
    Persists Attempt, CodeSubmission, and ExecutionResult.
    Updates BKT skill states via `ml_models` and runs Web/Mobile error diagnosis.
    """
    activity_obj = db.query(Activity).filter(Activity.id == payload.problem_id).first()
    if not activity_obj:
        raise ResourceNotFoundException("Activity", payload.problem_id)
    if activity_obj.activity_type in QUESTION_FORMATS:
        raise AppException("This activity is a question. Use /assessments/answer.", status_code=400)

    raw_test_cases = json.loads(activity_obj.test_cases_json or "[]")
    eval_data = await _evaluate_code_against_test_cases(
        code=payload.code,
        language=payload.language,
        raw_test_cases=raw_test_cases,
        only_public=False,
    )

    all_passed = eval_data["all_passed"]
    status_str = eval_data["status_str"]
    passed_count = eval_data["passed_count"]
    total_cases = eval_data["total_cases"]

    # 1. Detect whether hints/scaffolding were used on this activity since the last correct attempt
    def _aware(dt: Optional[datetime]) -> Optional[datetime]:
        if dt is None:
            return None
        return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)

    prior_attempts_count = (
        db.query(Attempt)
        .filter(Attempt.student_id == payload.learner_id, Attempt.activity_id == payload.problem_id)
        .count()
    )
    last_correct = (
        db.query(Attempt)
        .filter(
            Attempt.student_id == payload.learner_id,
            Attempt.activity_id == payload.problem_id,
            Attempt.is_correct == True,  # noqa: E712
        )
        .order_by(Attempt.completed_at.desc(), Attempt.id.desc())
        .first()
    )
    prior_interventions = (
        db.query(Intervention)
        .filter(
            Intervention.student_id == payload.learner_id,
            Intervention.activity_id == payload.problem_id,
        )
        .all()
    )
    cutoff = _aware(last_correct.completed_at) if last_correct else None
    if cutoff is not None:
        prior_interventions = [
            inv for inv in prior_interventions
            if (_aware(inv.created_at) or cutoff) > cutoff
        ]
    scaffolding_level_accessed = max((inv.scaffolding_tier for inv in prior_interventions), default=0)
    was_assisted = scaffolding_level_accessed > 0 or bool(prior_interventions)

    # 2. Persist Attempt
    score = 100.0 if all_passed else ((passed_count / total_cases * 100.0) if total_cases else 0.0)
    attempt_obj = Attempt(
        student_id=payload.learner_id,
        activity_id=payload.problem_id,
        attempt_number=prior_attempts_count + 1,
        is_correct=all_passed,
        score=round(score, 1),
        was_assisted=was_assisted,
        scaffolding_level_accessed=scaffolding_level_accessed,
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
    )
    db.add(attempt_obj)
    db.flush()

    # 3. Persist CodeSubmission
    code_sub = CodeSubmission(
        attempt_id=attempt_obj.id,
        student_id=payload.learner_id,
        activity_id=payload.problem_id,
        source_code=payload.code,
        language=payload.language,
        submission_timestamp=datetime.now(timezone.utc),
    )
    db.add(code_sub)
    db.flush()
    grader = {"html": "static_html", "css": "static_css"}.get(payload.language.lower(), f"runner_{payload.language.lower()}")
    db.add(SubmissionVersion(code_submission_id=code_sub.id, tests_sha256=hashlib.sha256((activity_obj.test_cases_json or "").encode()).hexdigest(), grader=grader))

    # 4. Persist ExecutionResult
    exec_record = ExecutionResult(
        code_submission_id=code_sub.id,
        status=status_str,
        is_passed=all_passed,
        tests_passed=passed_count,
        total_tests=total_cases,
        stdout="",
        stderr=eval_data["runtime_error"],
        compiler_output=eval_data["compile_error"],
        execution_time_ms=eval_data["total_time"],
        created_at=datetime.now(timezone.utc),
    )
    db.add(exec_record)

    # 5. Update Fine-Grained Concept Skill State (BKT Engine backed by ml_models.bkt)
    updated_state = learner_skill_state.record_attempt_outcome(
        db,
        student_id=payload.learner_id,
        topic_id=activity_obj.topic_id,
        is_correct=all_passed,
        was_assisted=was_assisted,
        evidence_type="practical",
    )

    # 6. Diagnostic Misconception, Historical ML Diagnostic Inference, and Adaptive Intervention
    raw_diagnosed: List[Dict[str, Any]] = []
    recommended_intervention = None

    if not all_passed:
        raw_diagnosed = diagnostic_engine.diagnose(
            code=payload.code,
            compiler_error=eval_data["compile_error"] or "",
            runtime_error=eval_data["runtime_error"] or "",
        )
        recommended_intervention = AdaptiveInterventionSelector.select_intervention(
            consecutive_failures=updated_state.consecutive_failures,
            p_known=updated_state.p_known,
            has_compilation_error="Validation Error" in status_str,
            has_runtime_error="Error" in status_str,
            misconceptions=raw_diagnosed,
        )

    # Gather historical attempts for this learner (bounded to latest 100, chronological order)
    history_attempts = (
        db.query(Attempt)
        .filter(Attempt.student_id == payload.learner_id, Attempt.activity_id.isnot(None))
        .order_by(Attempt.completed_at.desc(), Attempt.id.desc())
        .limit(100)
        .all()
    )
    history_attempts.reverse()
    hist_activity_ids = {a.activity_id for a in history_attempts if a.activity_id is not None}
    hist_activities = {
        a.id: a for a in db.query(Activity).filter(Activity.id.in_(hist_activity_ids)).all()
    } if hist_activity_ids else {}
    hist_failed_ids = [a.id for a in history_attempts if not a.is_correct and a.id != attempt_obj.id]
    hist_subs_by_attempt: Dict[int, CodeSubmission] = {}
    if hist_failed_ids:
        for sub in db.query(CodeSubmission).filter(CodeSubmission.attempt_id.in_(hist_failed_ids)).all():
            hist_subs_by_attempt[sub.attempt_id] = sub

    ml_events = []
    allow_unknown = False
    for att in history_attempts:
        act = hist_activities.get(att.activity_id)
        if not act:
            continue
        c_code = act.topic.code if act.topic else "html_forms"
        if not COURSE_TAXONOMY.is_valid(c_code):
            allow_unknown = True

        err_codes: List[str] = []
        err_cats: List[str] = []
        exec_summary: Optional[Dict[str, Any]] = None
        if att.id == attempt_obj.id:
            err_codes = [d["rule_code"] for d in raw_diagnosed]
            err_cats = [d["category"] for d in raw_diagnosed if d.get("category")]
            exec_summary = {"tests_passed": passed_count, "total_tests": total_cases}
        elif not att.is_correct and att.id in hist_subs_by_attempt:
            sub = hist_subs_by_attempt[att.id]
            ex = sub.execution_results[0] if sub.execution_results else None
            diag = diagnostic_engine.diagnose(
                code=sub.source_code,
                compiler_error=(ex.compiler_output if ex else "") or "",
                runtime_error=(ex.stderr if ex else "") or "",
            )
            err_codes = [d["rule_code"] for d in diag]
            err_cats = [d["category"] for d in diag if d.get("category")]
            if ex:
                exec_summary = {"tests_passed": ex.tests_passed, "total_tests": ex.total_tests}

        ml_events.append(
            evidence_event_from_backend_attempt(
                attempt={
                    "id": att.id,
                    "student_id": att.student_id,
                    "activity_id": att.activity_id,
                    "attempt_number": att.attempt_number,
                    "is_correct": att.is_correct,
                    "score": att.score,
                    "was_assisted": att.was_assisted,
                    "scaffolding_level_accessed": att.scaffolding_level_accessed,
                },
                concept_id=c_code,
                error_codes=err_codes,
                error_categories=err_cats,
                execution_result=exec_summary,
            )
        )

    ml_diags = diagnostic_inference_engine.diagnose_from_events(
        student_id=payload.learner_id,
        events=ml_events,
        allow_unknown_concepts=allow_unknown,
    )
    priorities = learning_priority_planner.recommend_priorities(ml_diags.values())
    ml_summary = summarize_diagnostics_for_backend(ml_diags.values())
    ml_summary["learning_priorities"] = [p.model_dump(mode="json") for p in priorities]

    db.commit()

    response_payload = ExecutionResultResponse(
        status=status_str,
        is_passed=all_passed,
        test_cases_passed=passed_count,
        total_test_cases=total_cases,
        test_case_results=eval_data["test_case_results"],
        compile_error=eval_data["compile_error"],
        runtime_error=eval_data["runtime_error"],
        execution_time_ms=eval_data["total_time"],
        memory_kb=0.0,
        bkt_updated_mastery=updated_state.p_known,
        triggered_intervention=recommended_intervention,
        ml_diagnostics=ml_summary,
    )

    return success_response(
        data=response_payload,
        message=f"Solution submitted: {status_str} ({passed_count}/{total_cases} passed). Cognitive state updated.",
    )


@router.get("/history/{student_id}", response_model=ApiResponse[List[SubmissionResponse]], summary="Get student submission history")
def get_submission_history(student_id: int, db: Session = Depends(get_db), auth_id: Optional[int] = Depends(get_auth_learner_id)):
    student_id = resolve_learner(auth_id, student_id)
    """Retrieves all past code submissions and execution outcomes for a student."""
    submissions = (
        db.query(CodeSubmission)
        .filter(CodeSubmission.student_id == student_id)
        .order_by(CodeSubmission.submission_timestamp.desc())
        .limit(20)
        .all()
    )

    items = []
    for sub in submissions:
        exec_res = sub.execution_results[0] if sub.execution_results else None
        items.append(
            SubmissionResponse(
                id=sub.id,
                learner_id=sub.student_id,
                problem_id=sub.activity_id,
                status=exec_res.status if exec_res else "Pending",
                is_passed=exec_res.is_passed if exec_res else False,
                test_cases_passed=exec_res.tests_passed if exec_res else 0,
                total_test_cases=exec_res.total_tests if exec_res else 0,
                execution_time_ms=exec_res.execution_time_ms if exec_res else 0.0,
                created_at=sub.submission_timestamp,
            )
        )

    return success_response(data=items, message=f"Retrieved {len(items)} submission(s)")
