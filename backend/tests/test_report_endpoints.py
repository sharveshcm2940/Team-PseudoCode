"""Tests for course topics, mastery, attempt history and knowledge-gap report endpoints."""

from app.core.database import init_db


def _seed(db_session):
    from app.content.seed_data import seed_initial_content

    seed_initial_content(db_session)


def _submit(client, problem_id, code, language):
    return client.post(
        "/api/v1/execution/submit",
        json={"learner_id": 1, "problem_id": problem_id, "code": code, "language": language},
    )


def test_course_topics_contract(client, db_session):
    _seed(db_session)
    res = client.get("/api/v1/courses/web_mobile_app_dev/topics")
    assert res.status_code == 200
    data = res.json()["data"]
    assert data["course_id"] == "web_mobile_app_dev"
    assert len(data["topics"]) >= 12
    assert all("code" in t and "activity_ids" in t for t in data["topics"])
    assert client.get("/api/v1/courses/unknown/topics").status_code == 404


def test_empty_learner_report_is_insufficient_evidence(client, db_session):
    _seed(db_session)
    client.get("/api/v1/learners/1/profile")
    res = client.get("/api/v1/learners/1/report").json()["data"]
    assert res["attempt_count"] == 0
    assert res["assessment_score"] is None
    assert {c["diagnosis_state"] for c in res["concepts"]} == {"INSUFFICIENT_EVIDENCE"}
    assert res["errors"] == []


def test_attempts_history_and_report_after_submissions(client, db_session):
    _seed(db_session)
    client.get("/api/v1/learners/1/profile")
    bad = "<form><input></form>"
    for _ in range(2):
        assert _submit(client, 1, bad, "html").status_code == 200

    hist = client.get("/api/v1/learners/1/attempts?limit=1").json()["data"]
    assert hist["total"] == 2 and len(hist["items"]) == 1
    assert hist["items"][0]["is_correct"] is False

    topic_id = None
    for t in client.get("/api/v1/courses/web_mobile_app_dev/topics").json()["data"]["topics"]:
        if t["code"] == "html_forms":
            topic_id = t["id"]
    filtered = client.get(f"/api/v1/learners/1/attempts?topic_id={topic_id}").json()["data"]
    assert filtered["total"] == 2

    report = client.get("/api/v1/learners/1/report").json()["data"]
    assert report["attempt_count"] == 2
    assert report["assessment_score"] is not None
    forms = next(c for c in report["concepts"] if c["topic_code"] == "html_forms")
    assert forms["evidence_count"] == 2
    assert forms["diagnosis_state"] in ("NEEDS_ATTENTION", "DEVELOPING")
    for e in report["errors"]:
        assert e["supporting_attempt_ids"]

    mastery = client.get("/api/v1/learners/1/mastery").json()["data"]
    assert any(t["topic_code"] == "html_forms" and t["total_attempts"] == 2 for t in mastery["topics"])


def test_question_answers_graded_server_side_and_key_hidden(client, db_session):
    from app.content.assessment_items import seed_assessment_items

    _seed(db_session)
    seed_assessment_items(db_session)
    probs = client.get("/api/v1/problems").json()["data"]
    by_slug = {p["slug"]: p for p in probs}
    mcq = by_slug["q-html-label-for"]
    assert mcq["activity_type"] == "mcq"

    detail = client.get(f"/api/v1/problems/{mcq['id']}").json()["data"]
    assert detail["question"]["format"] == "mcq"
    assert "correct" not in str(detail) and "explanation" not in str(detail)

    def answer(pid, **kw):
        return client.post("/api/v1/assessments/answer", json={"learner_id": 1, "problem_id": pid, **kw}).json()["data"]

    assert answer(mcq["id"], selected=["a"])["is_correct"] is True
    assert answer(mcq["id"], selected=["b"])["is_correct"] is False

    ms = by_slug["q-html-input-types"]["id"]
    assert answer(ms, selected=["a", "b", "c"])["is_correct"] is True
    partial = answer(ms, selected=["a", "b"])
    assert partial["is_correct"] is False and 0 < partial["score"] < 100
    assert answer(ms, selected=["a", "b", "c", "d"])["is_correct"] is False

    op = by_slug["q-js-scope-output"]["id"]
    assert answer(op, text=" 2, 1 ")["is_correct"] is True
    assert answer(op, text="1 2")["is_correct"] is False

    # code endpoints refuse question items; empty answers rejected
    assert _submit(client, mcq["id"], "x", "html").status_code == 400
    r = client.post("/api/v1/assessments/answer", json={"learner_id": 1, "problem_id": mcq["id"]})
    assert r.status_code == 422

    attempts = client.get("/api/v1/learners/1/attempts").json()["data"]
    assert attempts["total"] >= 7


def test_report_reassessment_change(client, db_session):
    _seed(db_session)
    client.get("/api/v1/learners/1/profile")
    _submit(client, 1, "<form><input></form>", "html")
    good = '<form action="/register" method="post"><label for="email">Email</label><input id="email" name="email" type="email" required><button type="submit">Register</button></form>'
    _submit(client, 1, good, "html")
    forms = next(c for c in client.get("/api/v1/learners/1/report").json()["data"]["concepts"] if c["topic_code"] == "html_forms")
    assert forms["change"] == "IMPROVED" and forms["latest_score"] == 100.0 and forms["first_score"] < 100.0


def test_timed_session_and_one_answer_per_item(client, db_session, monkeypatch):
    from datetime import datetime, timedelta, timezone

    from app.content.assessment_items import seed_assessment_items
    from app.models.assessment_session import AssessmentSession

    _seed(db_session)
    seed_assessment_items(db_session)
    client.get("/api/v1/learners/1/profile")
    ids = {p["slug"]: p["id"] for p in client.get("/api/v1/problems").json()["data"]}

    s = client.post("/api/v1/assessments/sessions", json={"learner_id": 1}).json()["data"]
    assert s["seconds_remaining"] > 0 and not s["finished"]
    assert client.post("/api/v1/assessments/sessions", json={"learner_id": 1}).json()["data"]["session_id"] == s["session_id"]

    body = {"learner_id": 1, "problem_id": ids["q-html-label-for"], "selected": ["a"], "session_id": s["session_id"]}
    assert client.post("/api/v1/assessments/answer", json=body).status_code == 200
    assert client.post("/api/v1/assessments/answer", json=body).status_code == 409  # no second guess

    row = db_session.get(AssessmentSession, s["session_id"])
    row.deadline = datetime.now(timezone.utc) - timedelta(seconds=1)
    db_session.commit()
    late = {**body, "problem_id": ids["q-js-typeof-null"], "selected": ["b"]}
    r = client.post("/api/v1/assessments/answer", json=late)
    assert r.status_code == 409 and "Time is up" in r.json()["message"]
    state = client.get(f"/api/v1/assessments/sessions/{s['session_id']}?learner_id=1").json()["data"]
    assert state["finished"] and state["correct_count"] == 1


def test_debugging_and_scenario_formats(client, db_session):
    from app.content.assessment_items import seed_assessment_items

    _seed(db_session)
    seed_assessment_items(db_session)
    probs = {p["slug"]: p for p in client.get("/api/v1/problems").json()["data"]}
    assert probs["q-debug-js-undefined"]["activity_type"] == "debugging"
    assert probs["q-scenario-xss-comment"]["activity_type"] == "scenario"
    d = client.get(f"/api/v1/problems/{probs['q-debug-js-undefined']['id']}").json()["data"]
    assert d["question"]["multi"] is False
    ans = client.post("/api/v1/assessments/answer", json={"learner_id": 1, "problem_id": d["id"], "selected": ["a"]}).json()["data"]
    assert ans["is_correct"] is True


def test_faculty_access_overview_review_and_export(client, db_session, monkeypatch):
    from app.core.config import settings

    _seed(db_session)
    client.get("/api/v1/learners/1/profile")
    for _ in range(2):
        _submit(client, 1, "<form><input></form>", "html")

    ov = client.get("/api/v1/faculty/overview").json()["data"]  # development + no key: open
    assert ov["learner_count"] >= 1 and ov["students"][0]["attempts"] == 2
    assert ov["recurring_gaps"] and ov["topics"]

    rule = ov["recurring_gaps"][0]["rule_code"]
    r = client.post("/api/v1/faculty/students/1/reviews", json={"rule_code": rule, "decision": "DISMISSED", "note": "Intended"})
    assert r.status_code == 200
    errs = client.get("/api/v1/learners/1/report").json()["data"]["errors"]
    assert next(e for e in errs if e["rule_code"] == rule)["faculty_review"] == "DISMISSED"
    assert client.post("/api/v1/faculty/students/1/reviews", json={"rule_code": rule, "decision": "MAYBE"}).status_code == 422

    csv_res = client.get("/api/v1/faculty/export.csv")
    assert csv_res.status_code == 200 and "student_id,topic_code" in csv_res.text
    assert "@" not in csv_res.text.split("\n")[1]  # no emails in the export

    monkeypatch.setattr(settings, "FACULTY_API_KEY", "secret")
    assert client.get("/api/v1/faculty/overview").status_code == 403
    assert client.get("/api/v1/faculty/overview", headers={"X-Faculty-Key": "wrong"}).status_code == 403
    assert client.get("/api/v1/faculty/overview", headers={"X-Faculty-Key": "secret"}).status_code == 200
    monkeypatch.setattr(settings, "FACULTY_API_KEY", "")
    monkeypatch.setattr(settings, "APP_ENV", "production")
    assert client.get("/api/v1/faculty/overview").status_code == 403
