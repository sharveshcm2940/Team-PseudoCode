"""
Unit tests for the rule-based Web and Mobile misconception diagnostic engine.
"""

from app.content.web_misconceptions import get_default_web_rules
from app.intelligence.misconception_engine import MisconceptionEngine


def test_diagnose_unsafe_sql_concatenation():
    """Verify that unsafe SQL string concatenation is detected."""
    engine = MisconceptionEngine(rules=get_default_web_rules())
    buggy_code = "const query = 'SELECT * FROM users WHERE id = ' + userId;"
    diagnosed = engine.diagnose(code=buggy_code)
    rule_codes = [d["rule_code"] for d in diagnosed]
    assert "SQL_UNSAFE_CONCATENATION" in rule_codes


def test_diagnose_missing_img_alt():
    """Verify that <img> tags missing alt attributes are detected."""
    engine = MisconceptionEngine(rules=get_default_web_rules())
    diagnosed = engine.diagnose(code="<img src='avatar.png'>")
    rule_codes = [d["rule_code"] for d in diagnosed]
    assert "HTML_MISSING_ALT" in rule_codes


def test_diagnose_unhandled_promise_runtime_error():
    """Verify that UnhandledPromiseRejection runtime output is detected."""
    engine = MisconceptionEngine(rules=get_default_web_rules())
    diagnosed = engine.diagnose(
        code="fetch('/api/items').then(r => r.json());",
        runtime_error="UnhandledPromiseRejection: Network failure",
    )
    rule_codes = [d["rule_code"] for d in diagnosed]
    assert "ASYNC_UNHANDLED_PROMISE" in rule_codes
