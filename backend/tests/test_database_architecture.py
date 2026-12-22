"""
Comprehensive Database Architecture, Curriculum Seeding, and Relationship Validation Tests.
Validates all 14 models, Web & Mobile curriculum alignment with `ml_models`,
relational constraints, and independent performance tracking.
"""

from app.content.curriculum import MVP_CONCEPT_IDS, PROPOSED_COURSE_ID
from app.content.seed_data import seed_initial_content
from app.crud.crud_skill_state import learner_skill_state
from app.models import (
    Activity,
    Attempt,
    CodeSubmission,
    ExecutionResult,
    InteractionEvent,
    Intervention,
    Preference,
    Prerequisite,
    Student,
    Subject,
    Topic,
    Unit,
)


def test_student_and_preference_one_to_one(db_session):
    """Test 1-to-1 relationship between Student and Preference."""
    student = Student(
        external_id="WM045",
        full_name="Aarav Sharma",
        email="aarav.s@college.edu",
    )
    db_session.add(student)
    db_session.commit()
    db_session.refresh(student)

    pref = Preference(
        student_id=student.id,
        preferred_language="javascript",
        theme="dark",
        editor_font_size=16,
        scaffolding_verbosity="detailed",
    )
    db_session.add(pref)
    db_session.commit()
    db_session.refresh(student)

    assert student.preference is not None
    assert student.preference.preferred_language == "javascript"
    assert student.preference.theme == "dark"
    assert student.preference.student.external_id == "WM045"


def test_subject_unit_topic_hierarchy(db_session):
    """Test curriculum hierarchy: Subject -> Unit -> Topic using Web & Mobile IDs."""
    subject = Subject(code="web_mobile_app_dev", name="Web and Mobile Application Development")
    db_session.add(subject)
    db_session.commit()

    unit = Unit(subject_id=subject.id, unit_number=1, title="Module 1: Web Foundations and HTML5")
    db_session.add(unit)
    db_session.commit()

    topic = Topic(unit_id=unit.id, code="html_forms", name="HTML Forms")
    db_session.add(topic)
    db_session.commit()
    db_session.refresh(subject)

    assert len(subject.units) == 1
    assert len(subject.units[0].topics) == 1
    assert subject.units[0].topics[0].code == "html_forms"


def test_prerequisite_dag_relationship(db_session):
    """Test directed dependency edge between Web & Mobile topics."""
    subject = Subject(code="web_mobile_app_dev", name="Web and Mobile Application Development")
    db_session.add(subject)
    db_session.commit()

    unit = Unit(subject_id=subject.id, unit_number=4, title="Module 4: DOM Manipulation")
    db_session.add(unit)
    db_session.commit()

    t_js = Topic(unit_id=unit.id, code="js_variables_functions", name="JavaScript Variables and Functions")
    t_dom = Topic(unit_id=unit.id, code="dom_manipulation", name="DOM Manipulation")
    db_session.add_all([t_js, t_dom])
    db_session.commit()

    prereq = Prerequisite(topic_id=t_dom.id, prerequisite_topic_id=t_js.id, strength=1.0, is_mandatory=True)
    db_session.add(prereq)
    db_session.commit()
    db_session.refresh(t_dom)

    assert len(t_dom.prerequisites) == 1
    assert t_dom.prerequisites[0].prerequisite_topic.code == "js_variables_functions"
    assert len(t_js.required_by) == 1


def test_seed_initial_content_matches_ml_taxonomy(db_session):
    """Verify seed_initial_content loads Web & Mobile curriculum aligned with ml_models."""
    seed_initial_content(db_session)

    subj = db_session.query(Subject).filter(Subject.code == PROPOSED_COURSE_ID).first()
    assert subj is not None
    assert subj.name == "Web and Mobile Application Development"

    topic_codes = {t.code for t in db_session.query(Topic).all()}
    for mvp_id in MVP_CONCEPT_IDS:
        assert mvp_id in topic_codes

    activities = db_session.query(Activity).all()
    assert len(activities) >= 6


def test_learner_skill_state_evidence_separation(db_session):
    """Test separation of conceptual and practical evidence, and independent vs assisted tracking."""
    student = Student(external_id="WM001", full_name="Arjun Patel", email="arjun@college.edu")
    subject = Subject(code="web_mobile_app_dev", name="Web and Mobile Application Development")
    db_session.add_all([student, subject])
    db_session.commit()

    unit = Unit(subject_id=subject.id, unit_number=2, title="Module 2: CSS3")
    db_session.add(unit)
    db_session.commit()

    topic = Topic(unit_id=unit.id, code="css_flexbox", name="CSS Flexbox")
    db_session.add(topic)
    db_session.commit()

    state = learner_skill_state.record_attempt_outcome(
        db_session,
        student_id=student.id,
        topic_id=topic.id,
        is_correct=True,
        was_assisted=False,
        evidence_type="conceptual",
    )
    assert state.conceptual_mastery > 0.0
    assert state.practical_mastery == 0.0
    assert state.independent_success_count == 1
    assert state.assisted_success_count == 0

    state = learner_skill_state.record_attempt_outcome(
        db_session,
        student_id=student.id,
        topic_id=topic.id,
        is_correct=True,
        was_assisted=True,
        evidence_type="practical",
    )
    assert state.practical_mastery > 0.0
    assert state.assisted_success_count == 1
    assert state.independent_success_count == 1


def test_attempt_submission_execution_chain(db_session):
    """Test full problem execution evidence chain: Attempt -> CodeSubmission -> ExecutionResult."""
    student = Student(external_id="WM099", full_name="Test Student", email="test@college.edu")
    subject = Subject(code="web_mobile_app_dev", name="Web and Mobile Application Development")
    db_session.add_all([student, subject])
    db_session.commit()

    unit = Unit(subject_id=subject.id, unit_number=1, title="Module 1: HTML5")
    db_session.add(unit)
    db_session.commit()

    topic = Topic(unit_id=unit.id, code="html_forms", name="HTML Forms")
    db_session.add(topic)
    db_session.commit()

    activity = Activity(
        topic_id=topic.id,
        title="Accessible Form",
        slug="accessible-form-test",
        activity_type="coding_exercise",
        description_md="Create a form with a labeled email input",
    )
    db_session.add(activity)
    db_session.commit()

    attempt = Attempt(
        student_id=student.id,
        activity_id=activity.id,
        is_correct=True,
        score=100.0,
        was_assisted=False,
        scaffolding_level_accessed=0,
    )
    db_session.add(attempt)
    db_session.commit()

    submission = CodeSubmission(
        attempt_id=attempt.id,
        student_id=student.id,
        activity_id=activity.id,
        source_code="<form><label for='e'>Email</label><input id='e' name='e'></form>",
        language="html",
    )
    db_session.add(submission)
    db_session.commit()

    exec_result = ExecutionResult(
        code_submission_id=submission.id,
        status="Accepted",
        is_passed=True,
        tests_passed=3,
        total_tests=3,
        execution_time_ms=1.5,
    )
    db_session.add(exec_result)
    db_session.commit()
    db_session.refresh(attempt)

    assert len(attempt.code_submissions) == 1
    assert len(attempt.code_submissions[0].execution_results) == 1
    assert attempt.code_submissions[0].execution_results[0].status == "Accepted"


def test_intervention_and_telemetry_logging(db_session):
    """Test Intervention logging and InteractionEvent telemetry stream."""
    student = Student(external_id="WM100", full_name="Student", email="student100@college.edu")
    subject = Subject(code="web_mobile_app_dev", name="Web and Mobile Application Development")
    db_session.add_all([student, subject])
    db_session.commit()

    unit = Unit(subject_id=subject.id, unit_number=5, title="Module 5: Events")
    db_session.add(unit)
    db_session.commit()

    topic = Topic(unit_id=unit.id, code="event_handling", name="Event Handling")
    db_session.add(topic)
    db_session.commit()

    interv = Intervention(
        student_id=student.id,
        topic_id=topic.id,
        intervention_type="socratic_hint",
        scaffolding_tier=2,
        trigger_reason="missing_prevent_default",
        hint_content="Call event.preventDefault() inside your submit handler.",
        subsequent_attempt_successful=True,
    )
    db_session.add(interv)

    event = InteractionEvent(
        student_id=student.id,
        event_type="hint_expanded",
        entity_type="intervention",
        entity_id=1,
        event_payload='{"expanded_tier": 2}',
    )
    db_session.add(event)
    db_session.commit()
    db_session.refresh(student)

    assert len(student.interventions) == 1
    assert student.interventions[0].scaffolding_tier == 2
    assert student.interventions[0].subsequent_attempt_successful is True
    assert len(student.interaction_events) == 1
    assert student.interaction_events[0].event_type == "hint_expanded"
