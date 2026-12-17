"""
Unit and Integration Tests for Web & Mobile Validation and Execution Infrastructure.
Validates WebExecutionService static HTML/CSS validators, external runner honesty,
seeded Web & Mobile activities, DB persistence, BKT updates, and ML diagnostics.
"""

import json
from unittest.mock import AsyncMock, patch
import pytest

from app.content.curriculum import MVP_CONCEPT_IDS, PROPOSED_COURSE_ID
from app.content.seed_data import seed_initial_content
from app.models.activity import Activity
from app.models.attempt import Attempt
from app.models.code_submission import CodeSubmission
from app.models.execution_result import ExecutionResult
from app.models.learner_skill_state import LearnerSkillState
from app.models.subject import Subject
from app.services.web_execution_service import WebExecutionServiceClient


# ==========================================
# 1. WebExecutionService Static & Runner Tests
# ==========================================
def test_web_execution_client_configuration():
    svc = WebExecutionServiceClient(runner_url="", api_key="", timeout_seconds=5.0)
    assert svc.has_external_runner is False
    assert svc.timeout == 5.0


@pytest.mark.asyncio
async def test_web_execution_health_reports_static_only_when_unconfigured():
    svc = WebExecutionServiceClient(runner_url="")
    health = await svc.check_health()
    assert health["is_healthy"] is True
    assert health["status"] == "static_only"
    assert "static HTML5/CSS3" in health["message"]


@pytest.mark.asyncio
async def test_html_static_validation_detects_missing_label_and_unclosed_tag():
    svc = WebExecutionServiceClient(runner_url="")
    res = await svc.execute_web_code(
        source_code="<form><input id='email' type='email'></form",
        language="html",
    )
    assert not res["is_passed"]
    assert res["status"] == "Validation Error"
    assert res["error_type"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_css_static_validation_detects_unmatched_braces_and_negative_padding():
    svc = WebExecutionServiceClient(runner_url="")
    res = await svc.execute_web_code(
        source_code=".navbar { display: flex; padding: -5px;",
        language="css",
    )
    assert not res["is_passed"]
    assert res["status"] == "Validation Error"
    assert "unmatched curly braces" in res["compile_output"]


@pytest.mark.asyncio
async def test_js_unconfigured_runner_reports_honestly_without_faking():
    svc = WebExecutionServiceClient(runner_url="")
    res = await svc.execute_web_code(
        source_code="function add(a, b) { return a + b; }",
        language="javascript",
    )
    assert not res["is_passed"]
    assert res["status"] == "Runner Unconfigured"
    assert res["error_type"] == "RUNNER_UNCONFIGURED"
    assert res["is_service_available"] is False


@pytest.mark.asyncio
async def test_java_language_explicitly_rejected():
    svc = WebExecutionServiceClient(runner_url="")
    res = await svc.execute_web_code(
        source_code="public class Main {}",
        language="java",
    )
    assert not res["is_passed"]
    assert res["status"] == "Unsupported Language"
    assert res["error_type"] == "UNSUPPORTED_LANGUAGE"


@pytest.mark.asyncio
async def test_external_web_runner_mock_execution():
    svc = WebExecutionServiceClient(runner_url="http://mock-web-runner")

    mock_runner_response = {
        "status": "Runtime Error",
        "is_passed": False,
        "stdout": "",
        "stderr": "TypeError: Cannot read properties of null",
        "compile_output": "",
        "execution_time_ms": 14.0,
        "memory_kb": 18000.0,
        "error_type": "RUNTIME_ERROR",
    }

    with patch("httpx.AsyncClient.post") as mock_post:
        mock_resp = AsyncMock()
        mock_resp.status_code = 200
        mock_resp.json = lambda: mock_runner_response
        mock_post.return_value = mock_resp

        res = await svc.execute_web_code("document.querySelector('#x').textContent = 'hi';", language="javascript")
        assert not res["is_passed"]
        assert res["error_type"] == "RUNTIME_ERROR"
        assert "TypeError" in res["stderr"]


# ==========================================
# 2. Curriculum & Activity Seed Tests
# ==========================================
def test_web_mobile_seed_data_and_problem_detail(client, db_session):
    seed_initial_content(db_session)

    subj = db_session.query(Subject).filter(Subject.code == PROPOSED_COURSE_ID).first()
    assert subj is not None

    act = db_session.query(Activity).filter(Activity.slug == "accessible-registration-form").first()
    assert act is not None

    res = client.get("/api/v1/concepts")
    assert res.status_code == 200
    codes = {item["code"] for item in res.json()["data"]}
    for cid in MVP_CONCEPT_IDS:
        assert cid in codes

    detail_res = client.get(f"/api/v1/problems/{act.id}")
    assert detail_res.status_code == 200
    detail = detail_res.json()["data"]
    assert detail["concept_code"] == "html_forms"
    assert detail["language"] == "html"
    assert detail["starter_code"] != ""
    assert detail["starter_code_java"] == detail["starter_code"]


# ==========================================
# 3. Execution Routes Integration Tests
# ==========================================
def test_execution_run_endpoint_html_validation_passes(client, db_session):
    seed_initial_content(db_session)
    act = db_session.query(Activity).filter(Activity.slug == "accessible-registration-form").first()
    assert act is not None

    payload = {
        "learner_id": 1,
        "problem_id": act.id,
        "code": (
            "<form action='/register' method='post'>"
            "<label for='email'>Email</label>"
            "<input id='email' name='email' type='email' required>"
            "<button type='submit'>Register</button>"
            "</form>"
        ),
        "language": "html",
    }
    res = client.post("/api/v1/execution/run", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    result = data["data"]
    assert result["status"] == "Accepted"
    assert result["is_passed"] is True
    assert result["test_cases_passed"] == result["total_test_cases"]


def test_execution_submit_persists_attempt_updates_bkt_and_runs_ml_diagnostics(client, db_session):
    seed_initial_content(db_session)
    act = db_session.query(Activity).filter(Activity.slug == "accessible-registration-form").first()
    assert act is not None

    payload = {
        "learner_id": 1,
        "problem_id": act.id,
        "code": "<form><input id='email' type='email'></form>",
        "language": "html",
    }
    res = client.post("/api/v1/execution/submit", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    result = data["data"]
    assert result["is_passed"] is False
    assert result["bkt_updated_mastery"] is not None
    assert result["triggered_intervention"] is not None
    assert result["ml_diagnostics"] is not None
    assert result["ml_diagnostics"]["concepts_evaluated"] == 1

    attempt = (
        db_session.query(Attempt)
        .filter(Attempt.student_id == 1, Attempt.activity_id == act.id)
        .order_by(Attempt.id.desc())
        .first()
    )
    assert attempt is not None
    assert attempt.is_correct is False

    code_sub = db_session.query(CodeSubmission).filter(CodeSubmission.attempt_id == attempt.id).first()
    assert code_sub is not None
    assert code_sub.language == "html"

    exec_res = db_session.query(ExecutionResult).filter(ExecutionResult.code_submission_id == code_sub.id).first()
    assert exec_res is not None

    skill_state = (
        db_session.query(LearnerSkillState)
        .filter(LearnerSkillState.student_id == 1, LearnerSkillState.topic_id == act.topic_id)
        .first()
    )
    assert skill_state is not None
    assert skill_state.total_attempts >= 1

    # Also verify /history endpoint
    hist_res = client.get("/api/v1/execution/history/1")
    assert hist_res.status_code == 200
    hist_data = hist_res.json()
    assert hist_data["success"] is True
    assert len(hist_data["data"]) >= 1
