"""
Web and Mobile Validation & Execution Service Client.

Provides:
1. Real, deterministic static HTML5 validation via Python's built-in `html.parser`.
2. Real, deterministic static CSS3 syntax & layout-rule validation.
3. Explicit external sandbox runner integration interface (`WEB_RUNNER_URL`) for
   isolated JavaScript, DOM/browser, or backend/SQL execution.

Honesty Guarantee:
- Untrusted student JavaScript is NEVER executed via `eval` or unsandboxed
  subprocesses inside FastAPI.
- When `WEB_RUNNER_URL` is unconfigured, JavaScript/DOM/API runtime execution
  explicitly reports `RUNNER_UNCONFIGURED` rather than simulating or faking
  execution results.
"""

from html.parser import HTMLParser
import re
from typing import Any, Dict, List, Optional, Tuple
import httpx

from app.core.config import settings
from app.core.logging import logger


_VOID_HTML_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}


class _HTMLStructureParser(HTMLParser):
    """Static HTML5 parser detecting unclosed tags, invalid nesting, and form/a11y gaps."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.open_tags: List[str] = []
        self.errors: List[str] = []
        self.tags_seen: List[str] = []
        self.labels_for: set[str] = set()
        self.wrapped_inputs: int = 0
        self.inputs: List[Dict[str, str]] = []
        self.imgs_missing_alt: int = 0

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        tag_l = tag.lower()
        self.tags_seen.append(tag_l)
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if tag_l == "form" and "form" in self.open_tags:
            self.errors.append("Invalid element nesting: <form> cannot be nested inside <form>.")
        if tag_l == "button" and "a" in self.open_tags:
            self.errors.append("Invalid element nesting: <button> should not be nested inside <a>.")
        if tag_l == "a" and "button" in self.open_tags:
            self.errors.append("Invalid element nesting: <a> should not be nested inside <button>.")

        if tag_l == "img" and "alt" not in attr_map:
            self.imgs_missing_alt += 1
            self.errors.append("Missing image alternative text: <img> element must have an alt attribute.")

        if tag_l == "label" and attr_map.get("for"):
            self.labels_for.add(attr_map["for"])

        if tag_l == "input":
            input_type = attr_map.get("type", "text").lower()
            self.inputs.append(attr_map)
            if "label" in self.open_tags:
                self.wrapped_inputs += 1
            if input_type not in ("submit", "button", "reset", "hidden") and not attr_map.get("name"):
                self.errors.append("Incorrect form structure: <input> missing name attribute.")

        if tag_l not in _VOID_HTML_TAGS:
            self.open_tags.append(tag_l)

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        if tag_l in _VOID_HTML_TAGS:
            return
        if not self.open_tags:
            self.errors.append(f"Unexpected end tag </{tag_l}> with no matching opening tag.")
            return
        if self.open_tags[-1] == tag_l:
            self.open_tags.pop()
        elif tag_l in self.open_tags:
            idx = len(self.open_tags) - 1 - self.open_tags[::-1].index(tag_l)
            unclosed = self.open_tags[idx + 1 :]
            self.errors.append(
                f"Tag mismatch: </{tag_l}> closed before unclosed element(s) {unclosed}."
            )
            del self.open_tags[idx:]
        else:
            self.errors.append(f"Unexpected end tag </{tag_l}>.")

    def finalize(self) -> List[str]:
        if self.open_tags:
            self.errors.append(f"Unclosed element(s): {', '.join(f'<{t}>' for t in self.open_tags)}.")
        unlabeled = 0
        for inp in self.inputs:
            input_type = inp.get("type", "text").lower()
            if input_type in ("submit", "button", "reset", "hidden"):
                continue
            inp_id = inp.get("id", "")
            if inp_id and inp_id in self.labels_for:
                continue
            if inp.get("aria-label") or inp.get("aria-labelledby"):
                continue
            unlabeled += 1
        if unlabeled > self.wrapped_inputs:
            self.errors.append("Missing form label: input control has no associated <label for='...'>.")
        return self.errors


class WebExecutionServiceClient:
    """
    Hybrid static validator (HTML/CSS) and external isolated runner client
    (JavaScript/DOM/API/SQL) for Web and Mobile Application Development.
    """

    SUPPORTED_LANGUAGES = {"html", "css", "javascript", "js", "sql", "web"}

    def __init__(
        self,
        runner_url: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
    ):
        self.runner_url = (runner_url if runner_url is not None else settings.WEB_RUNNER_URL).strip().rstrip("/")
        self.api_key = api_key if api_key is not None else settings.WEB_RUNNER_API_KEY
        self.timeout = timeout_seconds or settings.WEB_RUNNER_TIMEOUT_SECONDS

    @property
    def has_external_runner(self) -> bool:
        return bool(self.runner_url)

    def _get_headers(self) -> Dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    async def check_health(self) -> Dict[str, Any]:
        """Reports status of built-in static validators and optional external JS/browser runner."""
        if not self.has_external_runner:
            return {
                "name": "Web Validation & Execution Runner",
                "status": "static_only",
                "is_healthy": True,
                "endpoint": "local://static-html-css-validator",
                "message": (
                    "Built-in static HTML5/CSS3 structural validators active. "
                    "External sandbox runner (WEB_RUNNER_URL) is not configured for live JS/DOM execution."
                ),
            }

        try:
            url = f"{self.runner_url}/health"
            async with httpx.AsyncClient(timeout=3.0) as client:
                res = await client.get(url, headers=self._get_headers())
                if res.status_code == 200:
                    return {
                        "name": "Web Validation & Execution Runner",
                        "status": "online",
                        "is_healthy": True,
                        "endpoint": self.runner_url,
                        "message": "External isolated Web/JS test runner is online.",
                    }
                return {
                    "name": "Web Validation & Execution Runner",
                    "status": "degraded",
                    "is_healthy": False,
                    "endpoint": self.runner_url,
                    "message": f"External Web runner responded with HTTP {res.status_code}.",
                }
        except Exception as exc:
            return {
                "name": "Web Validation & Execution Runner",
                "status": "offline",
                "is_healthy": False,
                "endpoint": self.runner_url,
                "message": f"External Web runner unreachable at {self.runner_url}: {exc}",
            }

    @staticmethod
    def validate_html_static(source_code: str) -> List[str]:
        """Perform deterministic static HTML5 validation using `html.parser`."""
        parser = _HTMLStructureParser()
        parser.feed(source_code or "")
        parser.close()
        return parser.finalize()

    @staticmethod
    def validate_css_static(source_code: str) -> List[str]:
        """Perform deterministic static CSS3 syntax and layout validation."""
        errors: List[str] = []
        text = source_code or ""
        if text.count("{") != text.count("}"):
            errors.append("CSS syntax error: unmatched curly braces '{' or '}'.")
        if re.search(r"padding(?:-(?:top|right|bottom|left))?\s*:\s*-\d+", text, re.IGNORECASE):
            errors.append("Negative padding detected: padding values cannot be negative (margin vs padding confusion).")
        if re.search(r"display\s*:\s*flex\s*;[^}]*grid-template-", text, re.IGNORECASE | re.DOTALL):
            errors.append("CSS Grid vs Flexbox confusion: grid-template-* used inside display: flex container.")
        return errors

    @staticmethod
    def _evaluate_static_expectation(source_code: str, expected_output: Optional[str]) -> Tuple[bool, str]:
        """Evaluate explicit static assertion tokens (`contains:...`) against submitted code."""
        if not expected_output:
            return True, "Validated structurally"
        exp = expected_output.strip()
        if exp.startswith("contains:"):
            needle = exp[len("contains:") :]
            passed = needle in source_code
            actual = f"Found '{needle}'" if passed else f"Missing '{needle}'"
            return passed, actual
        return False, "Requires runtime execution"

    async def execute_web_code(
        self,
        source_code: str,
        language: str = "html",
        stdin_input: str = "",
        expected_output: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Validate or execute Web/Mobile code.
        - `html` / `css`: runs real built-in static structural validation + static assertions.
        - `javascript` / `js` / `sql` / `web`: dispatches to external `WEB_RUNNER_URL` if configured;
          otherwise returns `RUNNER_UNCONFIGURED` transparently without faking runtime execution.
        - `java`: rejected cleanly as retired.
        """
        lang = (language or "html").strip().lower()
        if lang == "java":
            return {
                "status": "Unsupported Language",
                "is_passed": False,
                "stdout": "",
                "stderr": "Java execution has been retired. Submit HTML, CSS, JavaScript, or SQL for Web & Mobile.",
                "compile_output": "Unsupported language 'java' for Web and Mobile Application Development.",
                "execution_time_ms": 0.0,
                "memory_kb": 0.0,
                "is_service_available": True,
                "error_type": "UNSUPPORTED_LANGUAGE",
            }

        if lang not in self.SUPPORTED_LANGUAGES:
            return {
                "status": "Unsupported Language",
                "is_passed": False,
                "stdout": "",
                "stderr": f"Unsupported language '{language}'.",
                "compile_output": f"Supported languages: {sorted(self.SUPPORTED_LANGUAGES)}",
                "execution_time_ms": 0.0,
                "memory_kb": 0.0,
                "is_service_available": True,
                "error_type": "UNSUPPORTED_LANGUAGE",
            }

        if lang in ("html", "css"):
            static_errors = (
                self.validate_html_static(source_code)
                if lang == "html"
                else self.validate_css_static(source_code)
            )
            if static_errors:
                return {
                    "status": "Validation Error",
                    "is_passed": False,
                    "stdout": "",
                    "stderr": "\n".join(static_errors),
                    "compile_output": "\n".join(static_errors),
                    "execution_time_ms": 1.0,
                    "memory_kb": 0.0,
                    "is_service_available": True,
                    "error_type": "VALIDATION_ERROR",
                }

            passed, actual = self._evaluate_static_expectation(source_code, expected_output)
            if expected_output and not expected_output.strip().startswith("contains:") and not self.has_external_runner:
                return {
                    "status": "Runner Unconfigured",
                    "is_passed": False,
                    "stdout": actual,
                    "stderr": "Interactive test expectation requires an external Web runner (WEB_RUNNER_URL).",
                    "compile_output": "",
                    "execution_time_ms": 1.0,
                    "memory_kb": 0.0,
                    "is_service_available": False,
                    "error_type": "RUNNER_UNCONFIGURED",
                }

            return {
                "status": "Accepted" if passed else "Wrong Answer",
                "is_passed": passed,
                "stdout": actual,
                "stderr": "",
                "compile_output": "",
                "execution_time_ms": 1.0,
                "memory_kb": 0.0,
                "is_service_available": True,
                "error_type": None if passed else "WRONG_ANSWER",
            }

        # JavaScript / SQL / Web runtime execution requires isolated external runner
        if not self.has_external_runner:
            return {
                "status": "Runner Unconfigured",
                "is_passed": False,
                "stdout": None,
                "stderr": (
                    f"External isolated runner (WEB_RUNNER_URL) is not configured for '{lang}' runtime execution. "
                    "Static diagnostics remain available, but live runtime execution is not simulated."
                ),
                "compile_output": None,
                "execution_time_ms": 0.0,
                "memory_kb": 0.0,
                "is_service_available": False,
                "error_type": "RUNNER_UNCONFIGURED",
            }

        url = f"{self.runner_url}/execute"
        payload = {
            "source_code": source_code,
            "language": lang,
            "input": stdin_input,
            "expected_output": expected_output,
            "timeout_seconds": self.timeout,
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, json=payload, headers=self._get_headers())
                if response.status_code in (200, 201):
                    data = response.json()
                    return {
                        "status": data.get("status", "Accepted" if data.get("is_passed") else "Wrong Answer"),
                        "is_passed": bool(data.get("is_passed", False)),
                        "stdout": data.get("stdout", ""),
                        "stderr": data.get("stderr", ""),
                        "compile_output": data.get("compile_output", ""),
                        "execution_time_ms": float(data.get("execution_time_ms", 0.0)),
                        "memory_kb": float(data.get("memory_kb", 0.0)),
                        "is_service_available": True,
                        "error_type": data.get("error_type"),
                    }
                return {
                    "status": "Submission Rejected",
                    "is_passed": False,
                    "stdout": None,
                    "stderr": response.text,
                    "compile_output": f"HTTP {response.status_code} from Web runner.",
                    "execution_time_ms": 0.0,
                    "memory_kb": 0.0,
                    "is_service_available": False,
                    "error_type": "SUBMISSION_REJECTED",
                }
        except httpx.TimeoutException:
            return {
                "status": "Time Limit Exceeded",
                "is_passed": False,
                "stdout": None,
                "stderr": f"Execution exceeded timeout of {self.timeout}s.",
                "compile_output": None,
                "execution_time_ms": float(self.timeout * 1000.0),
                "memory_kb": 0.0,
                "is_service_available": True,
                "error_type": "TIME_LIMIT_EXCEEDED",
            }
        except Exception as exc:
            logger.error(f"Error querying external Web runner: {exc}")
            return {
                "status": "Execution Transport Error",
                "is_passed": False,
                "stdout": None,
                "stderr": str(exc),
                "compile_output": f"Network transport failure: {exc}",
                "execution_time_ms": 0.0,
                "memory_kb": 0.0,
                "is_service_available": False,
                "error_type": "TRANSPORT_ERROR",
            }


web_execution_service = WebExecutionServiceClient()
