"""
Web and Mobile Application Development Error Diagnosis Engine.

Supports rule-based diagnostic evaluation across:
- HTML5 (semantics, nesting, labels, alt text, forms, attributes)
- CSS3 (margin/padding, specificity, box model, flexbox, grid vs flex, overflow, breakpoints)
- JavaScript (var/let/const scope, equality/coercion, return values, array methods, variables/functions, conditionals/loops)
- DOM and Events (selectors, textContent vs innerHTML, listeners, bubbling, preventDefault, DOM updates)
- Asynchronous JavaScript and REST APIs (unhandled rejections, async/await, JSON parsing, HTTP status checks, fetch)
- Forms and Security (validation vs sanitization, client-only validation, unsafe HTML insertion, XSS/CSRF/SQLi, unsafe input)
- Backend and SQL (HTTP methods, route vs query params, req/res handling, unsafe SQL concatenation, CRUD/SQL, exposed secrets)
- Responsive / Mobile Web UI and Navigation

Important Principles:
1. This module does NOT compile, execute, or authoritatively grade student code.
   It analyzes evidence supplied by external validators, linters, tests, and code inspection.
2. One incorrect answer or single failed test NEVER automatically becomes a misconception label.
3. Supports positive evidence and reassessment context, not only failure detection.
"""

from dataclasses import dataclass, field
from enum import Enum
import re
from typing import Any, Dict, List, Optional, Sequence


class ErrorCategory(str, Enum):
    # General
    LOGICAL = "logical_error"
    UNKNOWN = "unknown_error"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    POSITIVE_EVIDENCE = "positive_evidence"

    # HTML
    HTML_SYNTAX = "html_syntax_error"
    HTML_STRUCTURE = "html_structure_error"
    HTML_ATTRIBUTE = "html_attribute_error"
    HTML_SEMANTICS = "html_semantic_error"
    HTML_ACCESSIBILITY = "html_accessibility_error"

    # CSS
    CSS_SELECTOR = "css_selector_error"
    CSS_PROPERTY = "css_property_error"
    CSS_LAYOUT = "css_layout_error"
    CSS_FLEXBOX = "css_flexbox_error"
    CSS_RESPONSIVE = "css_responsive_error"

    # JavaScript
    JS_SYNTAX = "javascript_syntax_error"
    JS_RUNTIME = "javascript_runtime_error"
    JS_TYPE = "javascript_type_error"
    JS_UNDEFINED = "javascript_undefined_reference"
    JS_SCOPE = "javascript_scope_error"
    JS_LOGIC = "javascript_logic_error"

    # DOM & Events
    DOM_SELECTOR = "dom_selector_error"
    DOM_MANIPULATION = "dom_manipulation_error"
    EVENT_HANDLING = "event_handling_error"

    # Async JS & APIs
    ASYNC_JS = "async_javascript_error"
    API_FETCH = "api_fetch_error"

    # Forms & Security
    FORM_VALIDATION = "form_validation_error"
    INPUT_SANITIZATION = "input_sanitization_issue"
    WEB_SECURITY = "web_security_issue"

    # Backend & SQL
    BACKEND_HTTP = "backend_http_error"
    SQL_SYNTAX = "sql_syntax_error"
    SQL_CONSTRAINT = "sql_constraint_error"
    DATABASE_CONNECTION = "database_connection_error"
    DATABASE_OPERATION = "database_operation_error"

    # Mobile Web / PWA
    MOBILE_UI = "mobile_ui_error"
    MOBILE_NAVIGATION = "mobile_navigation_error"


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class DiagnosisClassification(str, Enum):
    """Distinguishes one-off mistakes from recurring errors and candidate misconceptions."""

    ONE_OFF_ERROR = "one_off_error"
    RECURRING_ERROR = "recurring_error"
    KNOWLEDGE_GAP = "knowledge_gap"
    POSSIBLE_MISCONCEPTION = "possible_misconception"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    POSITIVE_EVIDENCE = "positive_evidence"


@dataclass(frozen=True)
class DiagnosticRule:
    """Declarative metadata and matching patterns for a Web/Mobile diagnostic rule."""

    error_code: str
    concept_id: str
    category: ErrorCategory
    technology_groups: tuple[str, ...]
    title: str
    description: str
    evidence_conditions: str
    severity: Severity
    priority: str
    explanation: str
    suggested_action: str
    base_confidence: float
    output_patterns: tuple[str, ...] = ()
    code_patterns: tuple[str, ...] = ()
    misconception_eligible: bool = True


@dataclass
class DiagnosticResult:
    category: ErrorCategory
    severity: Severity
    title: str
    explanation: str
    evidence: str
    suggested_action: str
    confidence: float
    misconception: bool = False
    error_code: str = "UNKNOWN"
    concept_id: str = "general"
    description: str = ""
    evidence_conditions: str = ""
    priority: str = "medium"
    classification_status: DiagnosisClassification = DiagnosisClassification.ONE_OFF_ERROR
    supporting_evidence_refs: List[str] = field(default_factory=list)
    occurrence_count: int = 1
    distinct_task_count: int = 1
    is_reassessment: bool = False


WEB_DIAGNOSTIC_RULES: List[DiagnosticRule] = [
    # =====================================================
    # HTML RULES
    # =====================================================
    DiagnosticRule(
        error_code="HTML_SEMANTIC_MISUSE",
        concept_id="html_semantics",
        category=ErrorCategory.HTML_SEMANTICS,
        technology_groups=("html", "web", "auto"),
        title="Semantic HTML element misuse",
        description="Non-semantic containers or incorrect semantic elements used where meaningful HTML5 landmarks or interactive elements are required.",
        evidence_conditions="Validator/test mentions div-soup, clickable div/span instead of button, or misused semantic landmarks; or clickable non-interactive element in HTML.",
        severity=Severity.MEDIUM,
        priority="medium",
        explanation="Using generic elements like <div> or <span> for interactive controls or structural landmarks reduces accessibility and semantic clarity.",
        suggested_action="Replace generic clickable containers with <button>, <a>, and semantic landmarks (<header>, <nav>, <main>, <section>, <footer>).",
        base_confidence=0.88,
        output_patterns=(
            r"semantic element misuse",
            r"non-semantic.*instead of.*(?:button|nav|main|header|footer|article|section)",
            r"clickable\s+div",
            r"use\s+<(?:button|nav|main|header|footer|h[1-6])>",
            r"missing semantic landmark",
        ),
        code_patterns=(
            r"<div\b[^>]*\bonclick\s*=",
            r"<span\b[^>]*\bonclick\s*=",
        ),
    ),
    DiagnosticRule(
        error_code="HTML_INVALID_NESTING",
        concept_id="html_semantics",
        category=ErrorCategory.HTML_SYNTAX,
        technology_groups=("html", "forms", "web", "auto"),
        title="Invalid HTML element nesting or unclosed tags",
        description="HTML elements are nested illegally or tags are mismatched/unclosed.",
        evidence_conditions="HTML validator reports nesting/unclosed/mismatched tags or code nests <form> inside <form> or <button> inside <a>.",
        severity=Severity.HIGH,
        priority="high",
        explanation="Invalid nesting (such as <form> inside <form> or interactive elements inside <a>) and unclosed tags cause unpredictable DOM parsing.",
        suggested_action="Ensure every opening tag is properly closed in matching nesting order and avoid nesting interactive or block elements improperly.",
        base_confidence=0.94,
        output_patterns=(
            r"unexpected end tag",
            r"end tag .* seen, but there were open elements",
            r"unclosed element",
            r"malformed html",
            r"invalid html syntax",
            r"tag mismatch",
            r"invalid element nesting",
            r"not allowed as child of element",
        ),
        code_patterns=(
            r"<form\b[^>]*>[\s\S]*?<form\b",
            r"<a\b[^>]*>[\s\S]*?<button\b",
            r"<button\b[^>]*>[\s\S]*?<a\b",
        ),
    ),
    DiagnosticRule(
        error_code="HTML_MISSING_LABEL",
        concept_id="html_forms",
        category=ErrorCategory.HTML_ACCESSIBILITY,
        technology_groups=("html", "forms", "web", "auto"),
        title="Missing or unassociated form label",
        description="Form controls lack an accessible <label> or matching for/id association.",
        evidence_conditions="Test/linter reports missing form label or for/id mismatch.",
        severity=Severity.MEDIUM,
        priority="high",
        explanation="Screen readers and click-to-focus rely on <label for='...'> matching the input's id attribute (or wrapping the input).",
        suggested_action="Add a <label> element whose `for` attribute matches the corresponding form input's `id`.",
        base_confidence=0.92,
        output_patterns=(
            r"missing\s+(?:form\s+)?label",
            r"label\s+(?:for|association)\s+(?:missing|mismatch)",
            r"input\s+without\s+label",
            r"unlabeled\s+(?:form\s+)?(?:input|control|field)",
        ),
    ),
    DiagnosticRule(
        error_code="HTML_MISSING_ALT",
        concept_id="html_semantics",
        category=ErrorCategory.HTML_ACCESSIBILITY,
        technology_groups=("html", "web", "auto"),
        title="Missing image alternative text",
        description="An <img> element is missing the required `alt` attribute.",
        evidence_conditions="Validator reports missing alt attribute or code contains <img ...> without alt=.",
        severity=Severity.MEDIUM,
        priority="medium",
        explanation="Images require an `alt` attribute so assistive technologies and fallback views can convey image meaning (or `alt=\"\"` if decorative).",
        suggested_action="Add a descriptive `alt` attribute to every <img> element.",
        base_confidence=0.93,
        output_patterns=(
            r"missing\s+alt\s+attribute",
            r"img\s+element\s+must\s+have\s+an\s+alt",
            r"missing\s+image\s+alternative\s+text",
        ),
        code_patterns=(
            r"<img\b(?![^>]*\balt\s*=)[^>]*>",
        ),
    ),
    DiagnosticRule(
        error_code="HTML_FORM_STRUCTURE",
        concept_id="html_forms",
        category=ErrorCategory.HTML_STRUCTURE,
        technology_groups=("html", "forms", "web", "auto"),
        title="Incorrect HTML form structure",
        description="Form structure is incomplete or misconfigured (missing <form>, name attribute, action/method, or submit control).",
        evidence_conditions="Validator/test reports missing <form>, missing input name, missing submit button, or missing doctype/document structure.",
        severity=Severity.MEDIUM,
        priority="high",
        explanation="Forms require proper <form> wrappers, named inputs for payload submission, and clear action/method or submit handling.",
        suggested_action="Wrap form controls inside <form>, assign `name` attributes to submitted inputs, and include a submit control.",
        base_confidence=0.90,
        output_patterns=(
            r"incorrect form structure",
            r"missing <form",
            r"input missing name attribute",
            r"form missing (?:action|method|submit)",
            r"missing doctype",
            r"missing <!doctype",
            r"missing <html",
            r"missing <head",
            r"missing <body",
            r"document structure error",
        ),
    ),
    DiagnosticRule(
        error_code="HTML_ATTRIBUTE_USAGE",
        concept_id="html_forms",
        category=ErrorCategory.HTML_ATTRIBUTE,
        technology_groups=("html", "forms", "web", "auto"),
        title="Incorrect HTML element or attribute usage",
        description="An HTML attribute is invalid, duplicated, deprecated, or given an inappropriate value/type.",
        evidence_conditions="Validator reports invalid, unknown, duplicate, or missing required attribute.",
        severity=Severity.MEDIUM,
        priority="medium",
        explanation="Using invalid or duplicate HTML attributes can prevent browsers and form validators from interpreting the element correctly.",
        suggested_action="Verify attribute spelling, allowed values (e.g., input `type`), and remove duplicate attributes.",
        base_confidence=0.91,
        output_patterns=(
            r"invalid attribute",
            r"unknown attribute",
            r"missing required attribute",
            r"attribute .* not allowed",
            r"duplicate attribute",
            r"incorrect element or attribute",
        ),
    ),

    # =====================================================
    # CSS RULES
    # =====================================================
    DiagnosticRule(
        error_code="CSS_MARGIN_PADDING_CONFUSION",
        concept_id="css_box_model_selectors",
        category=ErrorCategory.CSS_PROPERTY,
        technology_groups=("css", "web", "auto"),
        title="Margin versus padding confusion",
        description="Outer spacing (margin) and inner spacing (padding) are conflated or invalid negative padding is used.",
        evidence_conditions="Test/linter mentions margin vs padding confusion or CSS uses negative padding.",
        severity=Severity.MEDIUM,
        priority="medium",
        explanation="Padding adds space inside an element's border (and takes its background), whereas margin creates space outside the border between elements.",
        suggested_action="Use `padding` for internal spacing inside borders/backgrounds and `margin` for spacing between separate elements; padding cannot be negative.",
        base_confidence=0.89,
        output_patterns=(
            r"margin.*padding.*confusion",
            r"padding.*instead of.*margin",
            r"margin.*instead of.*padding",
            r"negative padding",
        ),
        code_patterns=(
            r"padding(?:-(?:top|right|bottom|left))?\s*:\s*-\d+",
        ),
    ),
    DiagnosticRule(
        error_code="CSS_SELECTOR_SPECIFICITY",
        concept_id="css_box_model_selectors",
        category=ErrorCategory.CSS_SELECTOR,
        technology_groups=("css", "web", "auto"),
        title="CSS selector syntax or specificity conflict",
        description="Invalid CSS selector syntax or specificity override causing expected styles not to apply.",
        evidence_conditions="Linter/test reports invalid selector, unknown pseudo-class, or specificity conflict.",
        severity=Severity.MEDIUM,
        priority="medium",
        explanation="CSS rules apply based on selector validity and specificity (inline > ID > class/attribute/pseudo-class > element).",
        suggested_action="Check selector syntax (e.g., `.class` vs `#id`) and avoid over-specific ID chains or `!important` overrides.",
        base_confidence=0.90,
        output_patterns=(
            r"invalid selector",
            r"invalid css selector",
            r"selector parsing error",
            r"failed to parse selector",
            r"unknown pseudo.class",
            r"specificity conflict",
            r"overridden by higher specificity",
        ),
    ),
    DiagnosticRule(
        error_code="CSS_BOX_MODEL",
        concept_id="css_box_model_selectors",
        category=ErrorCategory.CSS_LAYOUT,
        technology_groups=("css", "web", "auto"),
        title="CSS box-model sizing misunderstanding",
        description="Element total width/height exceeds container due to content-box sizing combined with padding or border.",
        evidence_conditions="Test/linter mentions box-model or content-box width overflow.",
        severity=Severity.MEDIUM,
        priority="medium",
        explanation="By default (`content-box`), `width` applies only to content, so padding and borders add to total rendered width.",
        suggested_action="Apply `box-sizing: border-box;` when width should include padding and border.",
        base_confidence=0.87,
        output_patterns=(
            r"box.model",
            r"content-box.*overflow",
            r"width.*exceeds.*padding.*border",
            r"unknown property",
            r"invalid property",
            r"unknown css property",
            r"invalid property value",
        ),
    ),
    DiagnosticRule(
        error_code="CSS_FLEXBOX_AXIS",
        concept_id="css_flexbox",
        category=ErrorCategory.CSS_FLEXBOX,
        technology_groups=("css", "mobile", "web", "auto"),
        title="Flexbox main-axis versus cross-axis confusion",
        description="Misuse of `justify-content` and `align-items` relative to `flex-direction`, or using flex alignment without `display: flex`.",
        evidence_conditions="Test/linter reports main-axis vs cross-axis confusion or flex property applied without flex container.",
        severity=Severity.MEDIUM,
        priority="high",
        explanation="`justify-content` always aligns along the main axis (horizontal in `row`, vertical in `column`), while `align-items` aligns along the cross axis.",
        suggested_action="Confirm `display: flex` is set on the parent container and match `justify-content` (main axis) and `align-items` (cross axis) to `flex-direction`.",
        base_confidence=0.91,
        output_patterns=(
            r"main.axis.*cross.axis",
            r"justify-content.*align-items",
            r"flexbox.*axis",
            r"flex alignment failed",
            r"display:\s*flex\s+missing",
        ),
    ),
    DiagnosticRule(
        error_code="CSS_GRID_VS_FLEXBOX",
        concept_id="css_grid_responsive",
        category=ErrorCategory.CSS_LAYOUT,
        technology_groups=("css", "web", "auto"),
        title="CSS Grid versus Flexbox confusion",
        description="Grid-only properties applied to a flex container, flex-only properties applied to a grid container, or 1D/2D layout mismatch.",
        evidence_conditions="Validator/test reports grid vs flexbox property mismatch.",
        severity=Severity.MEDIUM,
        priority="medium",
        explanation="Flexbox (`display: flex`) controls 1D row/column alignment, while CSS Grid (`display: grid`) controls 2D tracks via `grid-template-*`.",
        suggested_action="Keep Flexbox properties on `display: flex` containers and Grid track properties on `display: grid` containers.",
        base_confidence=0.88,
        output_patterns=(
            r"grid.*flexbox.*confusion",
            r"grid-template.*without.*display:\s*grid",
            r"flex-direction.*on.*grid",
        ),
        code_patterns=(
            r"display\s*:\s*flex\s*;[^}]*grid-template-",
        ),
    ),
    DiagnosticRule(
        error_code="CSS_FIXED_WIDTH_OVERFLOW",
        concept_id="responsive_design",
        category=ErrorCategory.CSS_RESPONSIVE,
        technology_groups=("css", "mobile", "web", "auto"),
        title="Fixed-width layout overflow",
        description="Hardcoded pixel width or non-wrapping layout causes horizontal overflow on smaller/mobile viewports.",
        evidence_conditions="Layout test reports horizontal/content overflow or overlapping elements.",
        severity=Severity.MEDIUM,
        priority="high",
        explanation="Fixed pixel widths (e.g., `width: 1200px`) prevent containers from shrinking on narrow mobile screens, causing horizontal scrolling.",
        suggested_action="Use fluid widths (`max-width: 100%`, percentages, `rem`), `flex-wrap: wrap`, and responsive grid tracks.",
        base_confidence=0.88,
        output_patterns=(
            r"layout overflow",
            r"horizontal overflow",
            r"content overflow",
            r"fixed.width.*overflow",
            r"element overlaps",
            r"layout constraint violation",
        ),
    ),
    DiagnosticRule(
        error_code="CSS_RESPONSIVE_BREAKPOINT",
        concept_id="responsive_design",
        category=ErrorCategory.CSS_RESPONSIVE,
        technology_groups=("css", "mobile", "web", "auto"),
        title="Responsive breakpoint or media query mistake",
        description="Missing viewport meta tag, inverted min-width/max-width media query logic, or failing responsive breakpoint test.",
        evidence_conditions="Responsive test fails, media query logic inverted, or viewport meta missing.",
        severity=Severity.MEDIUM,
        priority="high",
        explanation="Responsive CSS requires `<meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">` and consistent `min-width`/`max-width` breakpoints.",
        suggested_action="Include the viewport meta tag in `<head>` and verify media query conditions (`min-width` for mobile-first breakpoints).",
        base_confidence=0.89,
        output_patterns=(
            r"responsive layout failure",
            r"responsive ui failed",
            r"breakpoint.*(?:error|mistake|failed|overlap)",
            r"missing viewport meta",
            r"media query.*(?:invalid|failed|inverted)",
        ),
    ),

    # =====================================================
    # JAVASCRIPT RULES
    # =====================================================
    DiagnosticRule(
        error_code="JS_SCOPE_CONFUSION",
        concept_id="js_variables_functions",
        category=ErrorCategory.JS_SCOPE,
        technology_groups=("javascript", "js", "web", "auto"),
        title="JavaScript var, let, and const scope or reassignment confusion",
        description="Reassigning a `const` variable, accessing `let`/`const` before initialization (TDZ), or leaking `var` across block scope.",
        evidence_conditions="Runtime reports Assignment to constant variable / TDZ error or test reports var/let/const scope confusion.",
        severity=Severity.HIGH,
        priority="high",
        explanation="`const` bindings cannot be reassigned, `let`/`const` are block-scoped (with a temporal dead zone), and `var` is function-scoped and hoisted.",
        suggested_action="Use `const` by default, `let` only when reassignment is needed within a block, and avoid `var`.",
        base_confidence=0.95,
        output_patterns=(
            r"Assignment to constant variable",
            r"Cannot access .* before initialization",
            r"var.*let.*const.*scope",
            r"block scope.*var",
            r"identifier .* has already been declared",
        ),
    ),
    DiagnosticRule(
        error_code="JS_EQUALITY_COERCION",
        concept_id="js_variables_functions",
        category=ErrorCategory.JS_TYPE,
        technology_groups=("javascript", "js", "web", "auto"),
        title="JavaScript equality and type coercion error",
        description="Loose equality (`==`/`!=`) or implicit string/number coercion produces unexpected comparisons or arithmetic.",
        evidence_conditions="Test/linter mentions `==` vs `===` or type coercion failure, or code uses `== null`/`==` ambiguously where `==` is flagged.",
        severity=Severity.MEDIUM,
        priority="medium",
        explanation="Loose equality (`==`) performs implicit type coercion (e.g., `'5' == 5` is true, `'' == 0` is true), whereas `===` checks both value and type.",
        suggested_action="Use strict equality (`===` / `!==`) and explicitly convert types with `Number()`, `String()`, or `Boolean()`.",
        base_confidence=0.89,
        output_patterns=(
            r"type coercion",
            r"strict equality",
            r"use === instead of ==",
            r"unexpected string concatenation",
            r"NaN comparison",
        ),
        code_patterns=(
            r"[a-zA-Z0-9_)\]'\"`]\s*==\s*[a-zA-Z0-9_(\['\"`+-]",
            r"[a-zA-Z0-9_)\]'\"`]\s*!=\s*[a-zA-Z0-9_(\['\"`+-]",
        ),
    ),
    DiagnosticRule(
        error_code="JS_RETURN_VALUE",
        concept_id="js_variables_functions",
        category=ErrorCategory.JS_LOGIC,
        technology_groups=("javascript", "js", "web", "auto"),
        title="Incorrect function return-value assumption",
        description="Function omits `return`, returns `undefined`, or caller assumes an in-place mutation returns a new value (or vice versa).",
        evidence_conditions="Test reports function returned undefined / unexpected return value.",
        severity=Severity.MEDIUM,
        priority="high",
        explanation="A JavaScript function without an explicit `return` statement returns `undefined`.",
        suggested_action="Verify that every code path returns the expected value and check whether methods mutate in place or return a new value.",
        base_confidence=0.87,
        output_patterns=(
            r"returned undefined",
            r"missing return",
            r"expected .* but (?:got|received) undefined",
            r"return value",
            r"unreachable code after return",
        ),
    ),
    DiagnosticRule(
        error_code="JS_ARRAY_METHOD_MISUSE",
        concept_id="js_control_flow_arrays",
        category=ErrorCategory.JS_LOGIC,
        technology_groups=("javascript", "js", "web", "auto"),
        title="JavaScript array-method misuse",
        description="Misuse of `map`, `filter`, `forEach`, `reduce`, or `sort` (e.g., expecting `forEach` to return an array, missing return in `map`/`filter`, or numeric `sort()` without comparator).",
        evidence_conditions="Test/linter flags array method return or comparator misuse.",
        severity=Severity.MEDIUM,
        priority="medium",
        explanation="`forEach()` always returns `undefined`, `map()`/`filter()` callbacks must return a value, and `.sort()` sorts strings unless given `(a, b) => a - b`.",
        suggested_action="Choose the right array method (`map` to transform, `filter` to select, `forEach` for side effects) and return values from callbacks.",
        base_confidence=0.89,
        output_patterns=(
            r"forEach.*returns?\s+undefined",
            r"array\.prototype\.map.*expected.*return",
            r"array method misuse",
            r"sort\(\).*without comparator",
            r"not iterable",
        ),
    ),
    DiagnosticRule(
        error_code="JS_SYNTAX_ERROR",
        concept_id="js_variables_functions",
        category=ErrorCategory.JS_SYNTAX,
        technology_groups=("javascript", "js", "dom", "events", "async", "web", "auto"),
        title="JavaScript syntax error",
        description="Parser reported invalid or incomplete JavaScript syntax.",
        evidence_conditions="Runtime/linter reports SyntaxError or unexpected token.",
        severity=Severity.HIGH,
        priority="high",
        explanation="The JavaScript parser encountered invalid or incomplete syntax such as missing braces, parentheses, or quotes.",
        suggested_action="Inspect the reported line and verify balanced brackets, quotes, and statement syntax.",
        base_confidence=0.97,
        output_patterns=(
            r"SyntaxError",
            r"Unexpected token",
            r"Unexpected end of input",
            r"missing \) after argument list",
            r"missing \} after function body",
            r"Invalid or unexpected token",
        ),
    ),
    DiagnosticRule(
        error_code="JS_VARIABLE_FUNCTION_ERROR",
        concept_id="js_variables_functions",
        category=ErrorCategory.JS_UNDEFINED,
        technology_groups=("javascript", "js", "dom", "events", "async", "web", "auto"),
        title="JavaScript variable, reference, or function invocation error",
        description="Undefined variable reference, `TypeError: ... is not a function`, or invalid property access on null/undefined.",
        evidence_conditions="Runtime reports ReferenceError, TypeError, or undefined reference.",
        severity=Severity.HIGH,
        priority="high",
        explanation="A variable or function was referenced before declaration, misspelled, out of scope, or invoked with an incompatible type.",
        suggested_action="Check variable declarations, spelling, scope, and ensure values are defined and of the expected type before calling methods.",
        base_confidence=0.94,
        output_patterns=(
            r"ReferenceError",
            r"TypeError",
            r"is not a function",
            r"is not defined",
            r"undefined reference",
            r"Cannot read properties of",
            r"Cannot set properties of",
            r"cannot convert .* to",
            r"invalid type",
        ),
    ),
    DiagnosticRule(
        error_code="JS_CONDITIONAL_LOOP_LOGIC",
        concept_id="js_control_flow_arrays",
        category=ErrorCategory.JS_LOGIC,
        technology_groups=("javascript", "js", "web", "auto"),
        title="Incorrect conditional or loop logic",
        description="Assignment inside condition, off-by-one loop boundary, or unbounded recursion/loop.",
        evidence_conditions="Runtime reports RangeError / stack overflow or test flags loop/conditional logic error.",
        severity=Severity.HIGH,
        priority="medium",
        explanation="Incorrect loop termination, boundary conditions, or conditional expressions cause wrong outputs or infinite execution.",
        suggested_action="Verify loop start/end bounds (`< length` vs `<= length`), base cases, and boolean conditions (`===` instead of `=`).",
        base_confidence=0.88,
        output_patterns=(
            r"RangeError",
            r"Maximum call stack size exceeded",
            r"off.by.one",
            r"infinite loop",
            r"assignment in conditional",
        ),
        code_patterns=(
            r"\bif\s*\(\s*[a-zA-Z_$][\w$]*\s*=\s*[^=]",
        ),
    ),

    # =====================================================
    # DOM AND EVENTS RULES
    # =====================================================
    DiagnosticRule(
        error_code="DOM_SELECTOR_ERROR",
        concept_id="dom_manipulation",
        category=ErrorCategory.DOM_SELECTOR,
        technology_groups=("javascript", "js", "dom", "events", "web", "auto"),
        title="Incorrect DOM element selector",
        description="Selector syntax mismatch (e.g. passing `#id` to `getElementById`, omitting `.`/`#` in `querySelector`, or treating NodeList as a single element).",
        evidence_conditions="DOM test/runtime reports null selector match or code passes `#` to `getElementById`.",
        severity=Severity.MEDIUM,
        priority="high",
        explanation="`getElementById('id')` takes a bare ID without `#`, `querySelector` requires CSS selector prefixes (`#id`, `.class`), and `querySelectorAll` returns a collection.",
        suggested_action="Verify selector prefixes (`#` for IDs, `.` for classes), check element existence before access, and index or iterate `querySelectorAll` results.",
        base_confidence=0.92,
        output_patterns=(
            r"querySelector.*returned null",
            r"getElementById.*returned null",
            r"incorrect element selector",
            r"invalid dom selector",
            r"querySelectorAll.*not a function",
            r"cannot read properties of null.*(?:textContent|innerHTML|value|addEventListener|classList)",
        ),
        code_patterns=(
            r"getElementById\s*\(\s*['\"]#",
        ),
    ),
    DiagnosticRule(
        error_code="DOM_TEXT_VS_HTML",
        concept_id="dom_manipulation",
        category=ErrorCategory.DOM_MANIPULATION,
        technology_groups=("javascript", "js", "dom", "web", "auto"),
        title="textContent versus innerHTML confusion",
        description="Confusing plain-text `textContent` with HTML-parsing `innerHTML` (or using `textContent` on `<input>` instead of `.value`).",
        evidence_conditions="Test flags literal HTML tags rendered as text or textContent/innerHTML/value confusion.",
        severity=Severity.MEDIUM,
        priority="medium",
        explanation="`textContent` inserts/reads raw text safely without parsing HTML, `innerHTML` parses HTML markup, and form inputs store user input in `.value`.",
        suggested_action="Use `textContent` for plain text, `.value` for form fields, and avoid `innerHTML` with untrusted input.",
        base_confidence=0.88,
        output_patterns=(
            r"textContent.*innerHTML",
            r"innerHTML.*textContent",
            r"raw html tags rendered as text",
            r"used textContent on input instead of value",
        ),
    ),
    DiagnosticRule(
        error_code="EVENT_LISTENER_ATTACHMENT",
        concept_id="event_handling",
        category=ErrorCategory.EVENT_HANDLING,
        technology_groups=("javascript", "js", "dom", "events", "web", "auto"),
        title="Incorrect event listener attachment",
        description="Passing an invoked function call `fn()` instead of function reference `fn` to `addEventListener`, or misnaming the event type.",
        evidence_conditions="Test reports handler invoked immediately / listener not attached, or code passes `fn()` to `addEventListener`.",
        severity=Severity.MEDIUM,
        priority="high",
        explanation="`addEventListener('click', handler)` expects a function reference; writing `handler()` runs it immediately during setup and passes its return value.",
        suggested_action="Pass a function reference or arrow wrapper (`() => handler(arg)`) to `addEventListener`, and check the event name (e.g., `'click'`, not `'onclick'`).",
        base_confidence=0.90,
        output_patterns=(
            r"addEventListener",
            r"event listener.*(?:not attached|invalid|called immediately)",
            r"handler invoked immediately",
            r"incorrect event listener",
        ),
        code_patterns=(
            r"addEventListener\s*\(\s*['\"]on\w+['\"]",
            r"addEventListener\s*\(\s*['\"][^'\"]+['\"]\s*,\s*[a-zA-Z_$][\w$]*\s*\([^)]*\)\s*\)",
        ),
    ),
    DiagnosticRule(
        error_code="EVENT_BUBBLING_MISUNDERSTANDING",
        concept_id="event_handling",
        category=ErrorCategory.EVENT_HANDLING,
        technology_groups=("javascript", "js", "dom", "events", "web", "auto"),
        title="Event bubbling or target misunderstanding",
        description="Confusing `event.target` (originating child) with `event.currentTarget` (listener host), or unintended event bubbling to parent handlers.",
        evidence_conditions="Test reports event bubbling / propagation or target vs currentTarget failure.",
        severity=Severity.MEDIUM,
        priority="medium",
        explanation="Browser events bubble up from `event.target` through ancestor elements (`event.currentTarget`).",
        suggested_action="Use `event.target.closest(...)` for delegation, distinguish `target` vs `currentTarget`, and call `event.stopPropagation()` only when intentionally halting bubbling.",
        base_confidence=0.88,
        output_patterns=(
            r"event bubbling",
            r"stopPropagation",
            r"event\.target.*currentTarget",
            r"event delegation failed",
            r"parent click handler triggered unexpectedly",
        ),
    ),
    DiagnosticRule(
        error_code="EVENT_PREVENT_DEFAULT",
        concept_id="event_handling",
        category=ErrorCategory.EVENT_HANDLING,
        technology_groups=("javascript", "js", "dom", "events", "forms", "web", "auto"),
        title="Incorrect or missing event.preventDefault()",
        description="Form submission or anchor navigation triggers a full page reload because `event.preventDefault()` was omitted or called incorrectly.",
        evidence_conditions="Test reports missing/incorrect preventDefault or page reload during form/link JS handling.",
        severity=Severity.MEDIUM,
        priority="high",
        explanation="Submit events reload the page by default unless `event.preventDefault()` is invoked inside the submit listener.",
        suggested_action="Accept the `event` parameter in your handler and call `event.preventDefault()` before custom validation or async submission.",
        base_confidence=0.91,
        output_patterns=(
            r"preventDefault",
            r"page reloaded on form submit",
            r"default form submission not prevented",
        ),
    ),
    DiagnosticRule(
        error_code="DOM_UPDATE_ERROR",
        concept_id="dom_manipulation",
        category=ErrorCategory.DOM_MANIPULATION,
        technology_groups=("javascript", "js", "dom", "web", "auto"),
        title="Incorrect DOM update or node insertion",
        description="DOM elements were not updated, appended, or removed as expected.",
        evidence_conditions="Test reports DOM update failure, wrong node appended, or stale DOM state.",
        severity=Severity.MEDIUM,
        priority="medium",
        explanation="DOM mutations require creating/selecting valid `Node` objects and updating attributes, classes, or child lists cleanly.",
        suggested_action="Verify `document.createElement(...)`, `appendChild`/`append`, `classList`, and confirm updates target the mounted element.",
        base_confidence=0.86,
        output_patterns=(
            r"dom update failed",
            r"failed to append.*element",
            r"appendChild.*not a.*Node",
            r"expected dom element.*to update",
        ),
    ),

    # =====================================================
    # ASYNCHRONOUS JAVASCRIPT AND REST APIS
    # =====================================================
    DiagnosticRule(
        error_code="ASYNC_UNHANDLED_PROMISE",
        concept_id="async_js_rest_apis",
        category=ErrorCategory.ASYNC_JS,
        technology_groups=("javascript", "js", "async", "api", "web", "auto"),
        title="Unhandled promise rejection",
        description="Rejected Promise lacks a `.catch()` handler or `try/catch` around `await`.",
        evidence_conditions="Runtime reports UnhandledPromiseRejection or missing error handling for async operation.",
        severity=Severity.HIGH,
        priority="high",
        explanation="Network requests and async functions can reject on failure; unhandled rejections crash or leave UI states broken.",
        suggested_action="Wrap `await` calls in `try { ... } catch (err) { ... }` or attach `.catch(...)` to Promise chains.",
        base_confidence=0.94,
        output_patterns=(
            r"UnhandledPromiseRejection",
            r"unhandled promise rejection",
            r"uncaught \(in promise\)",
            r"missing error handling.*(?:promise|fetch|async)",
        ),
    ),
    DiagnosticRule(
        error_code="ASYNC_AWAIT_MISUSE",
        concept_id="async_js_rest_apis",
        category=ErrorCategory.ASYNC_JS,
        technology_groups=("javascript", "js", "async", "api", "web", "auto"),
        title="Incorrect async/await usage",
        description="Using `await` inside a non-async function or forgetting `await` and receiving a pending Promise.",
        evidence_conditions="Parser/test reports await outside async function or pending Promise (`[object Promise]`).",
        severity=Severity.HIGH,
        priority="high",
        explanation="`await` is only valid inside `async` functions; omitting `await` yields a `Promise` object instead of the resolved value.",
        suggested_action="Mark the enclosing function `async` and `await` the Promise before reading its resolved data.",
        base_confidence=0.93,
        output_patterns=(
            r"await is only valid in async functions",
            r"\[object Promise\]",
            r"received a Promise instead of",
            r"missing await",
        ),
    ),
    DiagnosticRule(
        error_code="API_MISSING_JSON_PARSE",
        concept_id="async_js_rest_apis",
        category=ErrorCategory.API_FETCH,
        technology_groups=("javascript", "js", "async", "api", "web", "auto"),
        title="Missing JSON parsing on API response or payload",
        description="Forgot to call/await `response.json()` or `JSON.parse()`, or passed raw Response object as data.",
        evidence_conditions="Test/runtime reports missing response.json(), SyntaxError in JSON.parse, or unparsed Response body.",
        severity=Severity.MEDIUM,
        priority="high",
        explanation="`fetch()` resolves to a `Response` stream; you must `await response.json()` to parse a JSON body.",
        suggested_action="Call `const data = await response.json();` (or `JSON.parse(...)` for JSON strings) before accessing fields.",
        base_confidence=0.90,
        output_patterns=(
            r"missing response\.json",
            r"forgot to parse json",
            r"response\.json\(\) not awaited",
            r"Unexpected token .* in JSON",
            r"JSON\.parse",
        ),
    ),
    DiagnosticRule(
        error_code="API_IGNORED_HTTP_STATUS",
        concept_id="async_js_rest_apis",
        category=ErrorCategory.API_FETCH,
        technology_groups=("javascript", "js", "async", "api", "web", "auto"),
        title="Ignoring unsuccessful HTTP response status",
        description="`fetch()` code assumes HTTP 4xx/5xx responses reject automatically instead of checking `response.ok` or `response.status`.",
        evidence_conditions="Test reports ignored HTTP error status (404/500) or missing `response.ok` check.",
        severity=Severity.MEDIUM,
        priority="high",
        explanation="`fetch()` only rejects on network failures; HTTP 404 or 500 responses still resolve with `response.ok === false`.",
        suggested_action="Check `if (!response.ok) { throw new Error(...); }` before parsing and using the response body.",
        base_confidence=0.90,
        output_patterns=(
            r"response\.ok",
            r"ignored.*http.*status",
            r"did not handle.*(?:404|500|4xx|5xx|error status)",
            r"http error status not checked",
        ),
    ),
    DiagnosticRule(
        error_code="API_FETCH_HANDLING",
        concept_id="async_js_rest_apis",
        category=ErrorCategory.API_FETCH,
        technology_groups=("javascript", "js", "async", "api", "web", "auto"),
        title="Incorrect Fetch API request configuration",
        description="Incorrect `fetch()` options such as unstringified JSON body, missing `Content-Type` header, or malformed URL/method.",
        evidence_conditions="Test/runtime reports fetch configuration error, unstringified body, or network request mismatch.",
        severity=Severity.MEDIUM,
        priority="medium",
        explanation="POST/PUT/PATCH requests sending JSON via `fetch()` need `method`, `headers: { 'Content-Type': 'application/json' }`, and `body: JSON.stringify(data)`.",
        suggested_action="Verify the `fetch(url, options)` method, headers, and `JSON.stringify(payload)` body.",
        base_confidence=0.88,
        output_patterns=(
            r"fetch.*(?:failed|misconfigured|missing headers|missing method)",
            r"JSON\.stringify",
            r"Content-Type.*application/json",
            r"Failed to fetch",
        ),
    ),

    # =====================================================
    # FORMS AND SECURITY RULES
    # =====================================================
    DiagnosticRule(
        error_code="FORM_VALIDATION_ERROR",
        concept_id="form_validation",
        category=ErrorCategory.FORM_VALIDATION,
        technology_groups=("html", "forms", "javascript", "js", "web", "auto"),
        title="Form validation error",
        description="Form input validation constraints or custom error reporting did not satisfy requirements.",
        evidence_conditions="Test reports form validation failure, missing required field check, or invalid email/input check.",
        severity=Severity.MEDIUM,
        priority="high",
        explanation="Form validation ensures required fields, formats, and ranges are checked and clear feedback is shown before submission.",
        suggested_action="Verify required attributes, regex/format checks, boundary conditions, and user-facing validation messages.",
        base_confidence=0.92,
        output_patterns=(
            r"form validation failed",
            r"required field missing",
            r"required field is empty",
            r"invalid email",
            r"email validation failed",
            r"input validation failed",
            r"invalid form input",
        ),
    ),
    DiagnosticRule(
        error_code="SEC_VALIDATION_VS_SANITIZATION",
        concept_id="form_validation",
        category=ErrorCategory.INPUT_SANITIZATION,
        technology_groups=("forms", "security", "javascript", "js", "backend", "web", "auto"),
        title="Validation versus sanitization confusion",
        description="Conflating input validation (rejecting invalid structure/type) with sanitization/encoding (making data safe for a sink).",
        evidence_conditions="Test/review flags validation vs sanitization confusion.",
        severity=Severity.MEDIUM,
        priority="medium",
        explanation="Validation checks whether input conforms to expected rules, while sanitization/encoding neutralizes dangerous characters for HTML, SQL, or shell contexts.",
        suggested_action="Perform strict server-side input validation AND use context-appropriate encoding or parameterized queries at output/DB sinks.",
        base_confidence=0.87,
        output_patterns=(
            r"validation.*sanitization.*confusion",
            r"sanitization.*instead of.*validation",
            r"validation.*instead of.*sanitization",
        ),
    ),
    DiagnosticRule(
        error_code="SEC_CLIENT_ONLY_VALIDATION",
        concept_id="form_validation",
        category=ErrorCategory.WEB_SECURITY,
        technology_groups=("forms", "security", "backend", "web", "auto"),
        title="Client-side validation treated as sufficient security",
        description="Relying solely on HTML/JS client-side validation without enforcing validation on the server.",
        evidence_conditions="Test/audit reports missing server-side validation or bypassable client-only check.",
        severity=Severity.HIGH,
        priority="high",
        explanation="Client-side validation improves UX, but attackers can bypass browser JS/HTML constraints directly via HTTP requests.",
        suggested_action="Always re-validate and enforce authorization/constraints on the backend server.",
        base_confidence=0.91,
        output_patterns=(
            r"client.side validation.*(?:only|sufficient|bypassed)",
            r"missing server.side validation",
            r"relies only on html5 validation",
        ),
    ),
    DiagnosticRule(
        error_code="SEC_UNSAFE_HTML_INSERTION",
        concept_id="web_security_basics",
        category=ErrorCategory.WEB_SECURITY,
        technology_groups=("javascript", "js", "dom", "security", "web", "auto"),
        title="Unsafe HTML insertion (XSS risk)",
        description="Inserting untrusted or raw input directly into `innerHTML`, `outerHTML`, or `document.write()`.",
        evidence_conditions="Security check flags unsafe innerHTML/document.write or code assigns user/input values to innerHTML.",
        severity=Severity.HIGH,
        priority="high",
        explanation="Assigning untrusted text to `innerHTML` or `document.write()` allows injected `<script>` or event-handler payloads to execute (XSS).",
        suggested_action="Use `textContent` / `innerText` for untrusted text, or sanitize HTML with a vetted sanitizer before rendering.",
        base_confidence=0.92,
        output_patterns=(
            r"unsafe html insertion",
            r"dom.based xss",
            r"cross.site scripting",
            r"\bxss\b.*(?:vulnerability|detected|risk)",
            r"unsafe innerHTML",
        ),
        code_patterns=(
            r"\.innerHTML\s*=\s*(?!['\"][^'\"]*['\"]\s*;).*(?:req\.|input|user|param|query|value|data)",
            r"document\.write\s*\(",
        ),
    ),
    DiagnosticRule(
        error_code="SEC_XSS_CSRF_SQLI_MISCONCEPTION",
        concept_id="web_security_basics",
        category=ErrorCategory.WEB_SECURITY,
        technology_groups=("security", "forms", "backend", "web", "auto"),
        title="Web security vulnerability or misconception (XSS / CSRF / SQLi)",
        description="Evidence indicates an XSS, CSRF, or SQL injection vulnerability or unsafe input handling pattern.",
        evidence_conditions="Security test/linter reports XSS, CSRF, SQLi, or tainted input.",
        severity=Severity.HIGH,
        priority="high",
        explanation="Untrusted input must never be trusted directly in HTML sinks, state-changing requests without CSRF protection, or dynamic SQL strings.",
        suggested_action="Apply context-aware output encoding (XSS), CSRF tokens/SameSite cookies (CSRF), and parameterized queries (SQLi).",
        base_confidence=0.90,
        output_patterns=(
            r"sql injection vulnerability detected",
            r"csrf.*(?:missing|vulnerability|failed)",
            r"unsanitized user input",
            r"input sanitization failed",
            r"unsafe user input detected",
            r"tainted input",
        ),
    ),

    # =====================================================
    # BACKEND AND SQL RULES
    # =====================================================
    DiagnosticRule(
        error_code="BACKEND_HTTP_METHOD",
        concept_id="backend_http_routing",
        category=ErrorCategory.BACKEND_HTTP,
        technology_groups=("backend", "api", "web", "auto"),
        title="HTTP method confusion",
        description="Using GET for state-changing mutations, expecting a request body on GET, or mismatching POST/PUT/PATCH/DELETE semantics.",
        evidence_conditions="Test/linter reports wrong HTTP method or GET used for state mutation.",
        severity=Severity.MEDIUM,
        priority="high",
        explanation="GET requests should be safe and idempotent without relying on request bodies; POST/PUT/PATCH/DELETE represent resource mutations.",
        suggested_action="Match the HTTP method to the operation (GET=read, POST=create, PUT/PATCH=update, DELETE=remove).",
        base_confidence=0.89,
        output_patterns=(
            r"http method (?:confusion|mismatch|not allowed)",
            r"405 method not allowed",
            r"get request.*(?:mutation|body|create|delete)",
            r"used get instead of post",
        ),
    ),
    DiagnosticRule(
        error_code="BACKEND_ROUTE_VS_QUERY",
        concept_id="backend_http_routing",
        category=ErrorCategory.BACKEND_HTTP,
        technology_groups=("backend", "api", "web", "auto"),
        title="Route parameter versus query parameter confusion",
        description="Reading `req.query` for a path parameter (`/users/:id`) or `req.params` for a query string (`?id=`).",
        evidence_conditions="Test reports route param vs query param confusion.",
        severity=Severity.MEDIUM,
        priority="medium",
        explanation="Path segments like `/items/:id` populate route params, while `?key=value` populates query params.",
        suggested_action="Inspect the endpoint URL structure and read from route params vs query params accordingly.",
        base_confidence=0.88,
        output_patterns=(
            r"route param.*query param",
            r"query param.*route param",
            r"req\.params.*req\.query",
            r"req\.query.*req\.params",
            r"path parameter.*query parameter",
        ),
    ),
    DiagnosticRule(
        error_code="BACKEND_REQ_RES_HANDLING",
        concept_id="backend_http_routing",
        category=ErrorCategory.BACKEND_HTTP,
        technology_groups=("backend", "api", "web", "auto"),
        title="Incorrect backend request or response handling",
        description="Missing body parsing middleware, missing HTTP status code, or sending multiple/empty responses.",
        evidence_conditions="Backend test/runtime reports ERR_HTTP_HEADERS_SENT, unparsed req.body, or wrong status code.",
        severity=Severity.HIGH,
        priority="high",
        explanation="Route handlers must validate incoming request payloads and send exactly one response with an appropriate HTTP status code.",
        suggested_action="Ensure JSON/form body parsing is enabled, return after sending a response, and set appropriate status codes (200/201/400/404).",
        base_confidence=0.91,
        output_patterns=(
            r"ERR_HTTP_HEADERS_SENT",
            r"Cannot set headers after they are sent",
            r"req\.body is undefined",
            r"expected status (?:200|201|400|404).*got",
            r"request/response handling error",
        ),
    ),
    DiagnosticRule(
        error_code="SQL_UNSAFE_CONCATENATION",
        concept_id="databases_sql",
        category=ErrorCategory.INPUT_SANITIZATION,
        technology_groups=("sql", "database", "backend", "security", "web", "auto"),
        title="Unsafe SQL string concatenation",
        description="Building SQL queries via string concatenation or template interpolation with user input instead of parameterized queries.",
        evidence_conditions="Security/test output flags SQL concatenation or code interpolates variables directly into SELECT/INSERT/UPDATE/DELETE.",
        severity=Severity.HIGH,
        priority="high",
        explanation="Concatenating variables directly into SQL strings enables SQL injection and breaks quoting on special characters.",
        suggested_action="Use parameterized queries / prepared statements (`?`, `$1`, `:param`) with bound parameters.",
        base_confidence=0.93,
        output_patterns=(
            r"unsafe sql (?:query|concatenation)",
            r"sql string concatenation",
            r"use parameterized queries",
        ),
        code_patterns=(
            r"(?:SELECT|INSERT|UPDATE|DELETE)\b[^;\n]*(?:\+\s*[a-zA-Z_]|`[^`]*\$\{)",
            r"f[\"']\s*(?:SELECT|INSERT|UPDATE|DELETE)\b[^\"']*\{",
        ),
    ),
    DiagnosticRule(
        error_code="SQL_SYNTAX_ERROR",
        concept_id="databases_sql",
        category=ErrorCategory.SQL_SYNTAX,
        technology_groups=("sql", "database", "backend", "web", "auto"),
        title="SQL syntax or schema reference error",
        description="Database reported invalid SQL syntax or unknown table/column.",
        evidence_conditions="Database engine reports SQL syntax error, OperationalError, or missing table/column.",
        severity=Severity.HIGH,
        priority="high",
        explanation="The SQL statement contains a syntax error or references a table or column that does not exist in the schema.",
        suggested_action="Review SQL keywords, clause order, table/column names, and quotation marks.",
        base_confidence=0.96,
        output_patterns=(
            r"SQL syntax.*error",
            r"syntax error.*SQL",
            r"sqlite3\.OperationalError",
            r"ORA-\d+",
            r"unterminated quoted string",
            r"no such column",
            r"no such table",
            r"unknown column",
        ),
    ),
    DiagnosticRule(
        error_code="SQL_CONSTRAINT_ERROR",
        concept_id="databases_sql",
        category=ErrorCategory.SQL_CONSTRAINT,
        technology_groups=("sql", "database", "backend", "web", "auto"),
        title="SQL integrity constraint violation",
        description="Database operation violated a UNIQUE, FOREIGN KEY, NOT NULL, or CHECK constraint.",
        evidence_conditions="Database reports constraint failure or duplicate key.",
        severity=Severity.HIGH,
        priority="high",
        explanation="The write operation attempted to insert or update data that conflicts with table integrity rules.",
        suggested_action="Check primary/unique keys, foreign key parent existence, and required NOT NULL columns before writing.",
        base_confidence=0.97,
        output_patterns=(
            r"unique constraint failed",
            r"foreign key constraint failed",
            r"not null constraint failed",
            r"check constraint failed",
            r"duplicate entry",
            r"duplicate key",
        ),
    ),
    DiagnosticRule(
        error_code="DATABASE_CONNECTION_ERROR",
        concept_id="databases_sql",
        category=ErrorCategory.DATABASE_CONNECTION,
        technology_groups=("database", "backend", "sql", "web", "auto"),
        title="Database connection or authentication failure",
        description="Application could not connect to or authenticate with the database server.",
        evidence_conditions="Logs report connection refused, timed out, or authentication failed.",
        severity=Severity.HIGH,
        priority="high",
        explanation="The backend cannot reach the database instance or credentials/configuration are invalid.",
        suggested_action="Verify database server status, host/port, database name, and environment credentials.",
        base_confidence=0.96,
        output_patterns=(
            r"connection refused",
            r"could not connect to server",
            r"unable to connect to database",
            r"database connection failed",
            r"connection timed out",
            r"access denied for user",
            r"authentication failed",
        ),
    ),
    DiagnosticRule(
        error_code="BACKEND_CRUD_LOGIC",
        concept_id="databases_sql",
        category=ErrorCategory.DATABASE_OPERATION,
        technology_groups=("database", "backend", "sql", "web", "auto"),
        title="Incorrect CRUD or database operation logic",
        description="A create, read, update, or delete operation failed or omitted a required clause (such as WHERE).",
        evidence_conditions="Test/DB reports failed CRUD operation, transaction failure, or missing WHERE clause.",
        severity=Severity.HIGH,
        priority="medium",
        explanation="CRUD operations must target the intended rows (`WHERE`), handle missing records (404), and manage transactions safely.",
        suggested_action="Check SQL `WHERE` conditions, affected row counts, and transaction commit/rollback handling.",
        base_confidence=0.90,
        output_patterns=(
            r"database operation failed",
            r"failed to insert",
            r"failed to update",
            r"failed to retrieve",
            r"transaction failed",
            r"database is locked",
            r"crud.*(?:error|failed|missing where)",
        ),
    ),
    DiagnosticRule(
        error_code="SEC_EXPOSED_SECRETS",
        concept_id="web_security_basics",
        category=ErrorCategory.WEB_SECURITY,
        technology_groups=("security", "backend", "javascript", "js", "web", "auto"),
        title="Exposed secret or hardcoded credential",
        description="API keys, database passwords, or JWT secrets appear hardcoded in source code.",
        evidence_conditions="Scanner reports exposed secret or code assigns hardcoded secret/API key string.",
        severity=Severity.HIGH,
        priority="high",
        explanation="Hardcoded credentials in frontend or version-controlled backend code can be leaked to anyone inspecting the bundle or repository.",
        suggested_action="Move secrets to environment variables loaded server-side (`process.env` / `os.getenv`) and never ship private secrets to client code.",
        base_confidence=0.91,
        output_patterns=(
            r"exposed secret",
            r"hardcoded (?:api.?key|password|secret|token)",
        ),
        code_patterns=(
            r"(?:API_KEY|SECRET_KEY|JWT_SECRET|DB_PASSWORD)\s*[:=]\s*['\"][A-Za-z0-9_\-]{8,}['\"]",
        ),
    ),

    # =====================================================
    # MOBILE WEB / PWA RULES
    # =====================================================
    DiagnosticRule(
        error_code="MOBILE_UI_ERROR",
        concept_id="responsive_design",
        category=ErrorCategory.MOBILE_UI,
        technology_groups=("mobile", "css", "web", "auto"),
        title="Mobile UI layout or touch-target problem",
        description="UI elements are clipped, overflow, or fail mobile viewport visibility checks.",
        evidence_conditions="Mobile UI test reports view clipped, screen overflow, or element not visible.",
        severity=Severity.MEDIUM,
        priority="medium",
        explanation="Mobile viewports require responsive sizing, readable typography, and adequately sized interactive touch targets.",
        suggested_action="Test at narrow mobile widths (e.g., 360px-390px), remove fixed widths, and verify viewport clipping.",
        base_confidence=0.88,
        output_patterns=(
            r"mobile ui test failed",
            r"view clipped",
            r"screen content overflow",
            r"element not visible on screen",
        ),
    ),
    DiagnosticRule(
        error_code="MOBILE_NAVIGATION_ERROR",
        concept_id="responsive_design",
        category=ErrorCategory.MOBILE_NAVIGATION,
        technology_groups=("mobile", "web", "auto"),
        title="Mobile or responsive navigation error",
        description="Navigation route missing, back navigation broken, or responsive menu transition failed.",
        evidence_conditions="Navigation test reports route not found or navigation transition failure.",
        severity=Severity.MEDIUM,
        priority="medium",
        explanation="Responsive web and PWA interfaces must register valid routes and handle menu/back-navigation state consistently.",
        suggested_action="Verify route definitions, navigation links, and mobile menu toggle/back-navigation handlers.",
        base_confidence=0.89,
        output_patterns=(
            r"navigation failed",
            r"route not found",
            r"invalid navigation route",
            r"screen transition failed",
            r"back navigation failed",
            r"navigation destination missing",
        ),
    ),
]


class ProgrammingErrorDiagnoser:
    """
    Rule-based diagnostic engine for Web and Mobile Application Development.

    Analyzes supplied code, validator/linter output, runtime errors, and test
    failures. It does NOT execute or authoritatively grade student code.
    """

    SUPPORTED_TECHNOLOGIES = {
        "auto",
        "web",
        "html",
        "css",
        "javascript",
        "js",
        "dom",
        "events",
        "async",
        "api",
        "forms",
        "security",
        "backend",
        "sql",
        "database",
        "mobile",
        "general",
    }

    def __init__(self, rules: Optional[Sequence[DiagnosticRule]] = None):
        self.rules: List[DiagnosticRule] = list(rules) if rules is not None else list(WEB_DIAGNOSTIC_RULES)

    def diagnose(
        self,
        code: str = "",
        compile_output: str = "",
        runtime_output: str = "",
        test_failures: Optional[List[str]] = None,
        technology: str = "auto",
        *,
        is_passed: Optional[bool] = None,
        prior_error_history: Optional[Dict[str, Dict[str, Any]]] = None,
        distinct_task_count: int = 1,
        evidence_id: Optional[str] = None,
        is_reassessment: bool = False,
    ) -> List[DiagnosticResult]:
        self._validate_inputs(code, compile_output, runtime_output, test_failures, technology)

        tech = technology.strip().lower()
        failures = test_failures or []
        combined_output = "\n".join(
            part for part in ([compile_output, runtime_output] + failures) if part
        )
        prior_history = prior_error_history or {}

        # Explicit positive evidence path (e.g., reassessment or clean pass)
        if is_passed is True and not compile_output.strip() and not runtime_output.strip() and not failures:
            refs = [evidence_id] if evidence_id else []
            return [
                DiagnosticResult(
                    category=ErrorCategory.POSITIVE_EVIDENCE,
                    severity=Severity.LOW,
                    title="Positive assessment evidence observed",
                    explanation=(
                        "Submitted reassessment passed with no error signatures."
                        if is_reassessment
                        else "Submitted attempt passed with no error signatures."
                    ),
                    evidence="All supplied checks passed without error output.",
                    suggested_action="Record positive evidence and verify independent performance across tasks before concluding mastery.",
                    confidence=0.80 if not is_reassessment else 0.85,
                    misconception=False,
                    error_code="POSITIVE_PASS",
                    concept_id="general",
                    description="Positive evidence without error output.",
                    evidence_conditions="is_passed=True and no error/test failure outputs.",
                    priority="low",
                    classification_status=DiagnosisClassification.POSITIVE_EVIDENCE,
                    supporting_evidence_refs=refs,
                    occurrence_count=1,
                    distinct_task_count=max(1, distinct_task_count),
                    is_reassessment=is_reassessment,
                )
            ]

        # Insufficient evidence if nothing meaningful was supplied
        if not code.strip() and not combined_output.strip():
            return [
                DiagnosticResult(
                    category=ErrorCategory.INSUFFICIENT_EVIDENCE,
                    severity=Severity.LOW,
                    title="Insufficient diagnostic evidence",
                    explanation="No source code, validator output, runtime error, or test failure was supplied.",
                    evidence="No diagnostic evidence supplied.",
                    suggested_action="Collect validator output, test results, or code artifacts before diagnosing.",
                    confidence=0.0,
                    misconception=False,
                    error_code="INSUFFICIENT_EVIDENCE",
                    concept_id="general",
                    description="No diagnostic inputs provided.",
                    evidence_conditions="Empty code, outputs, and test_failures.",
                    priority="low",
                    classification_status=DiagnosisClassification.INSUFFICIENT_EVIDENCE,
                    supporting_evidence_refs=[evidence_id] if evidence_id else [],
                    occurrence_count=0,
                    distinct_task_count=0,
                    is_reassessment=is_reassessment,
                )
            ]

        results: List[DiagnosticResult] = []
        matched_failure_lines: set[str] = set()

        for rule in self.rules:
            if tech != "general" and tech not in rule.technology_groups:
                continue
            matched_evidence = self._match_rule(rule, code, combined_output)
            if matched_evidence is None:
                continue

            # Track which failure strings were explained by specific rules
            for failure in failures:
                if rule.output_patterns and self._matches(rule.output_patterns, failure):
                    matched_failure_lines.add(failure)

            result = self._build_result_from_rule(
                rule=rule,
                matched_evidence=matched_evidence,
                prior_history=prior_history,
                default_distinct_tasks=distinct_task_count,
                evidence_id=evidence_id,
                is_reassessment=is_reassessment,
            )
            results.append(result)

        # Unexplained test failures -> logical error (one-off unless repeated)
        unclassified_failures = [
            f for f in failures if f not in matched_failure_lines
        ]
        if unclassified_failures:
            results.append(
                self._build_logical_result(
                    unclassified_failures=unclassified_failures,
                    prior_history=prior_history,
                    default_distinct_tasks=distinct_task_count,
                    evidence_id=evidence_id,
                    is_reassessment=is_reassessment,
                )
            )

        if not results:
            results.append(
                DiagnosticResult(
                    category=ErrorCategory.UNKNOWN,
                    severity=Severity.LOW,
                    title="No known error pattern identified",
                    explanation="The supplied evidence does not match a known Web/Mobile diagnostic rule.",
                    evidence="No matching diagnostic pattern found in supplied evidence.",
                    suggested_action="Review the code, browser console, validator output, and failing test expectations.",
                    confidence=0.15,
                    misconception=False,
                    error_code="UNKNOWN_PATTERN",
                    concept_id="general",
                    description="No diagnostic rule matched.",
                    evidence_conditions="No output or code rule matched.",
                    priority="low",
                    classification_status=DiagnosisClassification.INSUFFICIENT_EVIDENCE,
                    supporting_evidence_refs=[evidence_id] if evidence_id else [],
                    occurrence_count=1,
                    distinct_task_count=max(1, distinct_task_count),
                    is_reassessment=is_reassessment,
                )
            )

        return results

    def diagnose_history(
        self,
        attempts: Sequence[Dict[str, Any]],
        technology: str = "auto",
    ) -> List[DiagnosticResult]:
        """
        Evaluate a sequence of attempts across tasks to distinguish one-off errors,
        recurring errors, possible misconceptions, and resolved/positive reassessment.

        Each attempt dict may contain:
            evidence_id, task_id, code, compile_output, runtime_output,
            test_failures, technology, is_passed, is_reassessment.
        """
        if not attempts:
            return self.diagnose(technology=technology)

        history: Dict[str, Dict[str, Any]] = {}
        latest_results: List[DiagnosticResult] = []
        all_results_by_code: Dict[str, DiagnosticResult] = {}

        for idx, attempt in enumerate(attempts, start=1):
            ev_id = str(attempt.get("evidence_id", f"attempt_{idx}"))
            task_id = str(attempt.get("task_id", f"task_{idx}"))
            att_tech = str(attempt.get("technology", technology))
            step_results = self.diagnose(
                code=attempt.get("code", "") or "",
                compile_output=attempt.get("compile_output", "") or "",
                runtime_output=attempt.get("runtime_output", "") or "",
                test_failures=attempt.get("test_failures"),
                technology=att_tech,
                is_passed=attempt.get("is_passed"),
                prior_error_history=history,
                distinct_task_count=1,
                evidence_id=ev_id,
                is_reassessment=bool(attempt.get("is_reassessment", False)),
            )

            for res in step_results:
                if res.error_code in ("POSITIVE_PASS", "INSUFFICIENT_EVIDENCE", "UNKNOWN_PATTERN"):
                    continue
                entry = history.setdefault(
                    res.error_code,
                    {"count": 0, "tasks": set(), "evidence_refs": []},
                )
                entry["count"] += 1
                entry["tasks"].add(task_id)
                if ev_id not in entry["evidence_refs"]:
                    entry["evidence_refs"].append(ev_id)

                res.occurrence_count = entry["count"]
                res.distinct_task_count = len(entry["tasks"])
                res.supporting_evidence_refs = list(entry["evidence_refs"])
                self._apply_recurrence_classification(res, entry["count"], len(entry["tasks"]))
                all_results_by_code[res.error_code] = res

            latest_results = step_results

        if latest_results and latest_results[0].error_code == "POSITIVE_PASS":
            return latest_results
        if all_results_by_code:
            return list(all_results_by_code.values())
        return latest_results

    @staticmethod
    def _validate_inputs(
        code: str,
        compile_output: str,
        runtime_output: str,
        test_failures: Optional[List[str]],
        technology: str,
    ) -> None:
        if not all(isinstance(v, str) for v in (code, compile_output, runtime_output)):
            raise TypeError("Code and output values must be strings")

        if test_failures is not None:
            if not isinstance(test_failures, list) or not all(
                isinstance(item, str) for item in test_failures
            ):
                raise TypeError("test_failures must be a list of strings")

        if not isinstance(technology, str):
            raise TypeError("technology must be a string")

        normalized = technology.strip().lower()
        if normalized not in ProgrammingErrorDiagnoser.SUPPORTED_TECHNOLOGIES:
            raise ValueError(f"Unsupported technology: {technology}")

    def _match_rule(
        self,
        rule: DiagnosticRule,
        code: str,
        combined_output: str,
    ) -> Optional[str]:
        if rule.output_patterns and combined_output and self._matches(rule.output_patterns, combined_output):
            return self._find_evidence(rule.output_patterns, combined_output)
        if rule.code_patterns and code and self._matches(rule.code_patterns, code):
            return self._find_evidence(rule.code_patterns, code)
        return None

    def _build_result_from_rule(
        self,
        rule: DiagnosticRule,
        matched_evidence: str,
        prior_history: Dict[str, Dict[str, Any]],
        default_distinct_tasks: int,
        evidence_id: Optional[str],
        is_reassessment: bool,
    ) -> DiagnosticResult:
        prior = prior_history.get(rule.error_code, {})
        prior_count = int(prior.get("count", 0))
        occurrence_count = prior_count + 1
        prior_tasks = prior.get("tasks", set())
        task_count = max(default_distinct_tasks, len(prior_tasks) if prior_tasks else 1)

        refs = list(prior.get("evidence_refs", []))
        if evidence_id and evidence_id not in refs:
            refs.append(evidence_id)

        result = DiagnosticResult(
            category=rule.category,
            severity=rule.severity,
            title=rule.title,
            explanation=rule.explanation,
            evidence=matched_evidence,
            suggested_action=rule.suggested_action,
            confidence=rule.base_confidence,
            misconception=False,
            error_code=rule.error_code,
            concept_id=rule.concept_id,
            description=rule.description,
            evidence_conditions=rule.evidence_conditions,
            priority=rule.priority,
            classification_status=DiagnosisClassification.ONE_OFF_ERROR,
            supporting_evidence_refs=refs,
            occurrence_count=occurrence_count,
            distinct_task_count=task_count,
            is_reassessment=is_reassessment,
        )
        if rule.misconception_eligible:
            self._apply_recurrence_classification(result, occurrence_count, task_count)
        elif occurrence_count >= 2:
            result.classification_status = DiagnosisClassification.RECURRING_ERROR
        return result

    @staticmethod
    def _apply_recurrence_classification(
        result: DiagnosticResult,
        occurrence_count: int,
        distinct_task_count: int,
    ) -> None:
        """
        Never assign a misconception label from a single incorrect occurrence.
        Promote to POSSIBLE_MISCONCEPTION only when repeated evidence exists,
        especially across distinct tasks.
        """
        if occurrence_count <= 1:
            result.misconception = False
            result.classification_status = DiagnosisClassification.ONE_OFF_ERROR
        elif occurrence_count >= 2 and distinct_task_count >= 2:
            result.misconception = True
            result.classification_status = DiagnosisClassification.POSSIBLE_MISCONCEPTION
        else:
            result.misconception = False
            result.classification_status = DiagnosisClassification.RECURRING_ERROR

    def _build_logical_result(
        self,
        unclassified_failures: List[str],
        prior_history: Dict[str, Dict[str, Any]],
        default_distinct_tasks: int,
        evidence_id: Optional[str],
        is_reassessment: bool,
    ) -> DiagnosticResult:
        prior = prior_history.get("LOGICAL_ERROR", {})
        occurrence_count = int(prior.get("count", 0)) + 1
        task_count = max(default_distinct_tasks, len(prior.get("tasks", ())) or 1)
        refs = list(prior.get("evidence_refs", []))
        if evidence_id and evidence_id not in refs:
            refs.append(evidence_id)

        status = (
            DiagnosisClassification.RECURRING_ERROR
            if occurrence_count >= 2
            else DiagnosisClassification.ONE_OFF_ERROR
        )
        return DiagnosticResult(
            category=ErrorCategory.LOGICAL,
            severity=Severity.MEDIUM,
            title="Possible logical error",
            explanation="One or more test cases failed without matching a specific syntax or API rule.",
            evidence="; ".join(unclassified_failures),
            suggested_action="Compare expected and actual outputs and trace conditions, state updates, and edge cases.",
            confidence=0.65,
            misconception=False,
            error_code="LOGICAL_ERROR",
            concept_id="testing_debugging",
            description="Unclassified failing test assertions.",
            evidence_conditions="Failed test cases not covered by specialized rules.",
            priority="medium",
            classification_status=status,
            supporting_evidence_refs=refs,
            occurrence_count=occurrence_count,
            distinct_task_count=task_count,
            is_reassessment=is_reassessment,
        )

    @staticmethod
    def _matches(patterns: Sequence[str], text: str) -> bool:
        return any(
            re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            for pattern in patterns
        )

    @staticmethod
    def _find_evidence(patterns: Sequence[str], text: str) -> str:
        for line in text.splitlines():
            if any(re.search(pattern, line, re.IGNORECASE) for pattern in patterns):
                return line.strip()
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
            if match:
                return match.group(0).strip()[:200]
        return text.strip()[:200]


error_diagnoser = ProgrammingErrorDiagnoser()

__all__ = [
    "DiagnosisClassification",
    "DiagnosticResult",
    "DiagnosticRule",
    "ErrorCategory",
    "ProgrammingErrorDiagnoser",
    "Severity",
    "WEB_DIAGNOSTIC_RULES",
    "error_diagnoser",
]
