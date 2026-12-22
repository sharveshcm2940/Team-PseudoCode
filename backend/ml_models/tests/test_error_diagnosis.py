import pytest

from ml_models.error_diagnosis import (
    DiagnosisClassification,
    ErrorCategory,
    ProgrammingErrorDiagnoser,
    Severity,
)


@pytest.fixture
def diagnoser():
    return ProgrammingErrorDiagnoser()


# ---------------------------------------------------------
# 1. HTML CATEGORIES
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "kwargs,expected_code,expected_category",
    [
        (
            {"code": "<div onclick='submit()'>Go</div>", "technology": "html"},
            "HTML_SEMANTIC_MISUSE",
            ErrorCategory.HTML_SEMANTICS,
        ),
        (
            {"code": "<form><form><input></form></form>", "technology": "html"},
            "HTML_INVALID_NESTING",
            ErrorCategory.HTML_SYNTAX,
        ),
        (
            {"test_failures": ["Missing form label for email input"], "technology": "html"},
            "HTML_MISSING_LABEL",
            ErrorCategory.HTML_ACCESSIBILITY,
        ),
        (
            {"code": "<img src='logo.png'>", "technology": "html"},
            "HTML_MISSING_ALT",
            ErrorCategory.HTML_ACCESSIBILITY,
        ),
        (
            {"test_failures": ["Incorrect form structure: input missing name attribute"], "technology": "html"},
            "HTML_FORM_STRUCTURE",
            ErrorCategory.HTML_STRUCTURE,
        ),
        (
            {"compile_output": "Attribute foo not allowed on element input", "technology": "html"},
            "HTML_ATTRIBUTE_USAGE",
            ErrorCategory.HTML_ATTRIBUTE,
        ),
    ],
)
def test_html_error_categories(diagnoser, kwargs, expected_code, expected_category):
    results = diagnoser.diagnose(**kwargs)
    assert any(
        r.error_code == expected_code and r.category == expected_category
        for r in results
    )


# ---------------------------------------------------------
# 2. CSS CATEGORIES
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "kwargs,expected_code",
    [
        ({"code": ".card { padding: -10px; }", "technology": "css"}, "CSS_MARGIN_PADDING_CONFUSION"),
        ({"compile_output": "Invalid CSS selector: div > > span", "technology": "css"}, "CSS_SELECTOR_SPECIFICITY"),
        ({"test_failures": ["Box-model width exceeds container with padding and border"], "technology": "css"}, "CSS_BOX_MODEL"),
        ({"test_failures": ["Flexbox main-axis vs cross-axis confusion"], "technology": "css"}, "CSS_FLEXBOX_AXIS"),
        ({"code": ".box { display: flex; grid-template-columns: 1fr 1fr; }", "technology": "css"}, "CSS_GRID_VS_FLEXBOX"),
        ({"test_failures": ["Horizontal overflow on 375px mobile viewport"], "technology": "css"}, "CSS_FIXED_WIDTH_OVERFLOW"),
        ({"test_failures": ["Responsive layout failure at mobile breakpoint"], "technology": "css"}, "CSS_RESPONSIVE_BREAKPOINT"),
    ],
)
def test_css_error_categories(diagnoser, kwargs, expected_code):
    results = diagnoser.diagnose(**kwargs)
    assert any(r.error_code == expected_code for r in results)


# ---------------------------------------------------------
# 3. JAVASCRIPT CATEGORIES
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "kwargs,expected_code",
    [
        ({"runtime_output": "TypeError: Assignment to constant variable.", "technology": "js"}, "JS_SCOPE_CONFUSION"),
        ({"code": "if (x == 5) { return true; }", "technology": "js"}, "JS_EQUALITY_COERCION"),
        ({"test_failures": ["Function returned undefined instead of total"], "technology": "js"}, "JS_RETURN_VALUE"),
        ({"test_failures": ["Array.prototype.map expected a return value"], "technology": "js"}, "JS_ARRAY_METHOD_MISUSE"),
        ({"runtime_output": "SyntaxError: Unexpected token '}'", "technology": "js"}, "JS_SYNTAX_ERROR"),
        ({"runtime_output": "ReferenceError: totalPrice is not defined", "technology": "js"}, "JS_VARIABLE_FUNCTION_ERROR"),
        ({"code": "if (isLoggedIn = true) { allow(); }", "technology": "js"}, "JS_CONDITIONAL_LOOP_LOGIC"),
    ],
)
def test_javascript_error_categories(diagnoser, kwargs, expected_code):
    results = diagnoser.diagnose(**kwargs)
    assert any(r.error_code == expected_code for r in results)


# ---------------------------------------------------------
# 4. DOM, EVENTS, ASYNC/APIS, FORMS/SECURITY, BACKEND/SQL, MOBILE
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "kwargs,expected_code",
    [
        ({"code": "document.getElementById('#btn');", "technology": "dom"}, "DOM_SELECTOR_ERROR"),
        ({"test_failures": ["Used textContent instead of innerHTML so tags rendered as text"], "technology": "dom"}, "DOM_TEXT_VS_HTML"),
        ({"code": "btn.addEventListener('click', handleSubmit());", "technology": "events"}, "EVENT_LISTENER_ATTACHMENT"),
        ({"test_failures": ["Event bubbling caused parent click handler triggered unexpectedly"], "technology": "events"}, "EVENT_BUBBLING_MISUNDERSTANDING"),
        ({"test_failures": ["Page reloaded on form submit; missing event.preventDefault()"], "technology": "events"}, "EVENT_PREVENT_DEFAULT"),
        ({"test_failures": ["DOM update failed: expected DOM element list to update"], "technology": "dom"}, "DOM_UPDATE_ERROR"),
        ({"runtime_output": "UnhandledPromiseRejection: Network error", "technology": "async"}, "ASYNC_UNHANDLED_PROMISE"),
        ({"runtime_output": "SyntaxError: await is only valid in async functions", "technology": "async"}, "ASYNC_AWAIT_MISUSE"),
        ({"test_failures": ["Missing response.json() call on fetch response"], "technology": "api"}, "API_MISSING_JSON_PARSE"),
        ({"test_failures": ["Fetch ignored HTTP error status 404 without checking response.ok"], "technology": "api"}, "API_IGNORED_HTTP_STATUS"),
        ({"test_failures": ["Fetch failed: missing headers Content-Type application/json"], "technology": "api"}, "API_FETCH_HANDLING"),
        ({"test_failures": ["Form validation failed: invalid email"], "technology": "forms"}, "FORM_VALIDATION_ERROR"),
        ({"test_failures": ["Validation vs sanitization confusion on comment input"], "technology": "security"}, "SEC_VALIDATION_VS_SANITIZATION"),
        ({"test_failures": ["Client-side validation only; missing server-side validation"], "technology": "security"}, "SEC_CLIENT_ONLY_VALIDATION"),
        ({"code": "commentEl.innerHTML = req.body.comment;", "technology": "security"}, "SEC_UNSAFE_HTML_INSERTION"),
        ({"test_failures": ["CSRF token missing on state-changing endpoint"], "technology": "security"}, "SEC_XSS_CSRF_SQLI_MISCONCEPTION"),
        ({"test_failures": ["HTTP method confusion: used GET instead of POST"], "technology": "backend"}, "BACKEND_HTTP_METHOD"),
        ({"test_failures": ["Read req.query instead of req.params for route parameter"], "technology": "backend"}, "BACKEND_ROUTE_VS_QUERY"),
        ({"runtime_output": "ERR_HTTP_HEADERS_SENT: Cannot set headers after they are sent", "technology": "backend"}, "BACKEND_REQ_RES_HANDLING"),
        ({"code": "const q = 'SELECT * FROM users WHERE id = ' + userId;", "technology": "sql"}, "SQL_UNSAFE_CONCATENATION"),
        ({"runtime_output": "sqlite3.OperationalError: no such column: user_email", "technology": "sql"}, "SQL_SYNTAX_ERROR"),
        ({"runtime_output": "UNIQUE constraint failed: users.email", "technology": "sql"}, "SQL_CONSTRAINT_ERROR"),
        ({"runtime_output": "Database connection failed: connection refused", "technology": "database"}, "DATABASE_CONNECTION_ERROR"),
        ({"runtime_output": "Database operation failed: transaction failed", "technology": "database"}, "BACKEND_CRUD_LOGIC"),
        ({"code": "const API_KEY = 'sk_test_1234567890abcd';", "technology": "security"}, "SEC_EXPOSED_SECRETS"),
        ({"test_failures": ["Mobile UI test failed: view clipped on 360px screen"], "technology": "mobile"}, "MOBILE_UI_ERROR"),
        ({"test_failures": ["Back navigation failed: route not found"], "technology": "mobile"}, "MOBILE_NAVIGATION_ERROR"),
    ],
)
def test_dom_async_security_backend_mobile_rules(diagnoser, kwargs, expected_code):
    results = diagnoser.diagnose(**kwargs)
    assert any(r.error_code == expected_code for r in results)


# ---------------------------------------------------------
# 5. NON-TRIGGER CASES (VALID CODE MUST NOT FALSE-POSITIVE)
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "code,technology",
    [
        ("<form action='/login' method='post'><label for='email'>Email</label><input id='email' name='email' type='email'><button type='submit'>Sign in</button></form>", "html"),
        ("<img src='hero.png' alt='Student dashboard preview'>", "html"),
        (".grid { display: flex; justify-content: center; align-items: center; padding: 12px; }", "css"),
        ("const total = items.filter((x) => x > 0); if (total.length === 0) { return 0; }", "js"),
        ("const btn = document.getElementById('submit-btn'); btn.addEventListener('click', handleSubmit);", "auto"),
        ("const sql = 'SELECT id, email FROM users WHERE id = ?';", "sql"),
    ],
)
def test_valid_code_non_trigger_cases(diagnoser, code, technology):
    results = diagnoser.diagnose(code=code, technology=technology, is_passed=True)
    assert len(results) == 1
    assert results[0].category == ErrorCategory.POSITIVE_EVIDENCE
    assert results[0].misconception is False


# ---------------------------------------------------------
# 6. ONE-OFF VS RECURRING VS POSSIBLE MISCONCEPTION VS POSITIVE
# ---------------------------------------------------------

def test_single_error_never_labeled_misconception(diagnoser):
    """One incorrect answer or error must never automatically become a misconception."""
    results = diagnoser.diagnose(
        test_failures=["Flexbox main-axis vs cross-axis confusion"],
        technology="css",
        evidence_id="att_1",
    )
    assert len(results) == 1
    assert results[0].misconception is False
    assert results[0].classification_status == DiagnosisClassification.ONE_OFF_ERROR


def test_recurring_error_same_task_vs_possible_misconception_across_tasks(diagnoser):
    same_task_results = diagnoser.diagnose_history(
        [
            {
                "evidence_id": "att_1",
                "task_id": "task_flex_1",
                "test_failures": ["Flexbox main-axis vs cross-axis confusion"],
            },
            {
                "evidence_id": "att_2",
                "task_id": "task_flex_1",
                "test_failures": ["Flexbox main-axis vs cross-axis confusion"],
            },
        ],
        technology="css",
    )
    flex_same = next(r for r in same_task_results if r.error_code == "CSS_FLEXBOX_AXIS")
    assert flex_same.occurrence_count == 2
    assert flex_same.distinct_task_count == 1
    assert flex_same.classification_status == DiagnosisClassification.RECURRING_ERROR
    assert flex_same.misconception is False

    cross_task_results = diagnoser.diagnose_history(
        [
            {
                "evidence_id": "att_1",
                "task_id": "task_flex_1",
                "test_failures": ["Flexbox main-axis vs cross-axis confusion"],
            },
            {
                "evidence_id": "att_2",
                "task_id": "task_flex_2",
                "test_failures": ["Flexbox main-axis vs cross-axis confusion"],
            },
        ],
        technology="css",
    )
    flex_cross = next(r for r in cross_task_results if r.error_code == "CSS_FLEXBOX_AXIS")
    assert flex_cross.occurrence_count == 2
    assert flex_cross.distinct_task_count == 2
    assert flex_cross.classification_status == DiagnosisClassification.POSSIBLE_MISCONCEPTION
    assert flex_cross.misconception is True
    assert flex_cross.supporting_evidence_refs == ["att_1", "att_2"]


def test_positive_evidence_and_reassessment(diagnoser):
    results = diagnoser.diagnose(
        code="btn.addEventListener('click', handleClick);",
        is_passed=True,
        is_reassessment=True,
        evidence_id="reassess_1",
    )
    assert len(results) == 1
    assert results[0].category == ErrorCategory.POSITIVE_EVIDENCE
    assert results[0].classification_status == DiagnosisClassification.POSITIVE_EVIDENCE
    assert results[0].is_reassessment is True
    assert results[0].supporting_evidence_refs == ["reassess_1"]


def test_insufficient_evidence(diagnoser):
    results = diagnoser.diagnose()
    assert len(results) == 1
    assert results[0].category == ErrorCategory.INSUFFICIENT_EVIDENCE
    assert results[0].classification_status == DiagnosisClassification.INSUFFICIENT_EVIDENCE
    assert results[0].confidence == 0.0


def test_logical_error_fallback_and_no_duplicate(diagnoser):
    results = diagnoser.diagnose(
        test_failures=["Expected rendered list count 3 but got 2"]
    )
    assert any(r.category == ErrorCategory.LOGICAL for r in results)

    classified = diagnoser.diagnose(
        test_failures=["Form validation failed: invalid email"]
    )
    categories = [r.category for r in classified]
    assert ErrorCategory.FORM_VALIDATION in categories
    assert ErrorCategory.LOGICAL not in categories


def test_rule_metadata_fields_present(diagnoser):
    results = diagnoser.diagnose(
        runtime_output="UnhandledPromiseRejection: timeout",
        evidence_id="ev_99",
    )
    res = results[0]
    assert res.error_code == "ASYNC_UNHANDLED_PROMISE"
    assert res.concept_id == "async_js_rest_apis"
    assert res.description
    assert res.evidence_conditions
    assert res.priority in ("high", "medium", "low")
    assert res.explanation
    assert 0.0 <= res.confidence <= 1.0
    assert res.supporting_evidence_refs == ["ev_99"]


def test_invalid_inputs_raise_type_or_value_error(diagnoser):
    with pytest.raises(TypeError):
        diagnoser.diagnose(compile_output=123)  # type: ignore[arg-type]

    with pytest.raises(TypeError):
        diagnoser.diagnose(test_failures="not a list")  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        diagnoser.diagnose(technology="cobol")

    with pytest.raises(ValueError):
        diagnoser.diagnose(technology="java")
