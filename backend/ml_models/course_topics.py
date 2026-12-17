"""
Proposed Course and Concept Taxonomy for Web and Mobile Application Development.

IMPORTANT:
This module represents a proposed project taxonomy for the revised
"Web and Mobile Application Development" subject, not an officially
approved institutional syllabus. Concept IDs are designed to be stable,
extensible, and mappable to Team 1's syllabus knowledge base.

Initial MVP concepts:
1. html_forms
2. css_flexbox
3. js_variables_functions
4. dom_manipulation
5. event_handling
6. form_validation
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


PROPOSED_COURSE_ID = "web_mobile_app_dev"
PROPOSED_COURSE_NAME = "Web and Mobile Application Development"

MVP_CONCEPT_IDS: tuple[str, ...] = (
    "html_forms",
    "css_flexbox",
    "js_variables_functions",
    "dom_manipulation",
    "event_handling",
    "form_validation",
)


@dataclass(frozen=True)
class CourseConcept:
    """Metadata and default prior configuration for a course concept."""

    concept_id: str
    display_name: str
    module_number: int
    module_name: str
    sub_concepts: List[str] = field(default_factory=list)
    prerequisites: List[str] = field(default_factory=list)
    common_errors: List[str] = field(default_factory=list)
    evidence_types: List[str] = field(default_factory=lambda: ["conceptual", "practical"])
    is_mvp: bool = False
    # Heuristic initial BKT priors (NOT empirically calibrated; no labelled dataset yet).
    default_p_init: float = 0.20
    default_p_learn: float = 0.15
    default_p_guess: float = 0.15
    default_p_slip: float = 0.10
    mastery_threshold: float = 0.85

    def to_dict(self) -> Dict[str, object]:
        return {
            "concept_id": self.concept_id,
            "display_name": self.display_name,
            "module_number": self.module_number,
            "module_name": self.module_name,
            "sub_concepts": list(self.sub_concepts),
            "prerequisites": list(self.prerequisites),
            "common_errors": list(self.common_errors),
            "evidence_types": list(self.evidence_types),
            "is_mvp": self.is_mvp,
            "default_bkt_priors": {
                "p_init": self.default_p_init,
                "p_learn": self.default_p_learn,
                "p_guess": self.default_p_guess,
                "p_slip": self.default_p_slip,
                "mastery_threshold": self.mastery_threshold,
            },
        }


PROPOSED_MODULES: Dict[int, str] = {
    1: "Web Foundations and HTML5",
    2: "CSS3 Styling and Layout Systems",
    3: "JavaScript Programming Fundamentals",
    4: "DOM Manipulation",
    5: "Browser Events and Interactivity",
    6: "Forms and Input Validation",
    7: "Responsive Web Design and Mobile Web",
    8: "Browser APIs and Client Storage",
    9: "Asynchronous JavaScript and REST APIs",
    10: "Backend Web Development and Routing",
    11: "Databases and SQL",
    12: "Testing, Debugging, Security, and PWAs",
}


_INITIAL_CONCEPTS: List[CourseConcept] = [
    # Module 1: Web Foundations and HTML5
    CourseConcept(
        concept_id="html_semantics",
        display_name="HTML5 Document Structure and Semantics",
        module_number=1,
        module_name=PROPOSED_MODULES[1],
        sub_concepts=[
            "doctype_and_document_skeleton",
            "semantic_landmarks",
            "heading_hierarchy",
            "accessible_media_alt_text",
            "valid_element_nesting",
        ],
        prerequisites=[],
        common_errors=[
            "HTML_SEMANTIC_MISUSE",
            "HTML_INVALID_NESTING",
            "HTML_MISSING_ALT",
            "HTML_ATTRIBUTE_USAGE",
        ],
        evidence_types=["conceptual", "practical"],
        is_mvp=False,
        default_p_init=0.25,
        default_p_learn=0.18,
        default_p_guess=0.18,
        default_p_slip=0.08,
    ),
    CourseConcept(
        concept_id="html_forms",
        display_name="HTML Forms",
        module_number=1,
        module_name=PROPOSED_MODULES[1],
        sub_concepts=[
            "form_element_action_method",
            "input_types_and_names",
            "label_for_id_association",
            "select_textarea_button",
            "fieldset_legend_grouping",
        ],
        prerequisites=["html_semantics"],
        common_errors=[
            "HTML_MISSING_LABEL",
            "HTML_FORM_STRUCTURE",
            "HTML_ATTRIBUTE_USAGE",
            "HTML_INVALID_NESTING",
        ],
        evidence_types=["conceptual", "practical"],
        is_mvp=True,
        default_p_init=0.25,
        default_p_learn=0.18,
        default_p_guess=0.15,
        default_p_slip=0.08,
    ),
    # Module 2: CSS3 Styling and Layout Systems
    CourseConcept(
        concept_id="css_box_model_selectors",
        display_name="CSS Selectors, Specificity, and Box Model",
        module_number=2,
        module_name=PROPOSED_MODULES[2],
        sub_concepts=[
            "type_class_id_attribute_selectors",
            "specificity_and_cascade",
            "margin_border_padding_content",
            "box_sizing_border_box",
        ],
        prerequisites=["html_semantics"],
        common_errors=[
            "CSS_MARGIN_PADDING_CONFUSION",
            "CSS_SELECTOR_SPECIFICITY",
            "CSS_BOX_MODEL",
        ],
        evidence_types=["conceptual", "practical"],
        is_mvp=False,
        default_p_init=0.20,
        default_p_learn=0.16,
        default_p_guess=0.15,
        default_p_slip=0.10,
    ),
    CourseConcept(
        concept_id="css_flexbox",
        display_name="CSS Flexbox",
        module_number=2,
        module_name=PROPOSED_MODULES[2],
        sub_concepts=[
            "flex_container_display_flex",
            "flex_direction_main_cross_axes",
            "justify_content_and_align_items",
            "flex_wrap_and_gap",
            "flex_grow_shrink_basis",
        ],
        prerequisites=["css_box_model_selectors"],
        common_errors=[
            "CSS_FLEXBOX_AXIS",
            "CSS_GRID_VS_FLEXBOX",
            "CSS_FIXED_WIDTH_OVERFLOW",
        ],
        evidence_types=["conceptual", "practical"],
        is_mvp=True,
        default_p_init=0.20,
        default_p_learn=0.15,
        default_p_guess=0.15,
        default_p_slip=0.10,
    ),
    CourseConcept(
        concept_id="css_grid_responsive",
        display_name="CSS Grid Layout",
        module_number=2,
        module_name=PROPOSED_MODULES[2],
        sub_concepts=[
            "grid_template_columns_rows",
            "fr_units_and_minmax",
            "grid_gap_and_placement",
            "choosing_grid_vs_flexbox",
        ],
        prerequisites=["css_flexbox"],
        common_errors=[
            "CSS_GRID_VS_FLEXBOX",
            "CSS_FIXED_WIDTH_OVERFLOW",
        ],
        evidence_types=["conceptual", "practical"],
        is_mvp=False,
        default_p_init=0.18,
        default_p_learn=0.15,
        default_p_guess=0.15,
        default_p_slip=0.10,
    ),
    # Module 3: JavaScript Programming Fundamentals
    CourseConcept(
        concept_id="js_variables_functions",
        display_name="JavaScript Variables and Functions",
        module_number=3,
        module_name=PROPOSED_MODULES[3],
        sub_concepts=[
            "let_const_var_scoping",
            "primitive_and_reference_types",
            "strict_equality_and_coercion",
            "function_declarations_expressions_arrows",
            "parameters_and_return_values",
        ],
        prerequisites=[],
        common_errors=[
            "JS_SCOPE_CONFUSION",
            "JS_EQUALITY_COERCION",
            "JS_RETURN_VALUE",
            "JS_VARIABLE_FUNCTION_ERROR",
        ],
        evidence_types=["conceptual", "practical"],
        is_mvp=True,
        default_p_init=0.20,
        default_p_learn=0.15,
        default_p_guess=0.15,
        default_p_slip=0.10,
    ),
    CourseConcept(
        concept_id="js_control_flow_arrays",
        display_name="JavaScript Control Flow and Arrays",
        module_number=3,
        module_name=PROPOSED_MODULES[3],
        sub_concepts=[
            "conditionals_and_boolean_logic",
            "loops_and_iteration",
            "array_map_filter_reduce_foreach",
            "objects_and_destructuring",
        ],
        prerequisites=["js_variables_functions"],
        common_errors=[
            "JS_ARRAY_METHOD_MISUSE",
            "JS_CONDITIONAL_LOOP_LOGIC",
            "JS_EQUALITY_COERCION",
        ],
        evidence_types=["conceptual", "practical"],
        is_mvp=False,
        default_p_init=0.20,
        default_p_learn=0.15,
        default_p_guess=0.15,
        default_p_slip=0.10,
    ),
    # Module 4: DOM Manipulation
    CourseConcept(
        concept_id="dom_manipulation",
        display_name="DOM Manipulation",
        module_number=4,
        module_name=PROPOSED_MODULES[4],
        sub_concepts=[
            "query_selector_and_get_element",
            "text_content_vs_inner_html",
            "class_list_and_attribute_updates",
            "creating_appending_removing_nodes",
        ],
        prerequisites=["html_semantics", "js_variables_functions"],
        common_errors=[
            "DOM_SELECTOR_ERROR",
            "DOM_TEXT_VS_HTML",
            "DOM_UPDATE_ERROR",
            "SEC_UNSAFE_HTML_INSERTION",
        ],
        evidence_types=["conceptual", "practical"],
        is_mvp=True,
        default_p_init=0.18,
        default_p_learn=0.16,
        default_p_guess=0.12,
        default_p_slip=0.10,
    ),
    # Module 5: Browser Events and Interactivity
    CourseConcept(
        concept_id="event_handling",
        display_name="Event Handling",
        module_number=5,
        module_name=PROPOSED_MODULES[5],
        sub_concepts=[
            "add_event_listener_callbacks",
            "event_object_target_vs_current_target",
            "event_bubbling_and_delegation",
            "prevent_default_and_stop_propagation",
        ],
        prerequisites=["dom_manipulation", "js_variables_functions"],
        common_errors=[
            "EVENT_LISTENER_ATTACHMENT",
            "EVENT_BUBBLING_MISUNDERSTANDING",
            "EVENT_PREVENT_DEFAULT",
        ],
        evidence_types=["conceptual", "practical"],
        is_mvp=True,
        default_p_init=0.18,
        default_p_learn=0.15,
        default_p_guess=0.12,
        default_p_slip=0.10,
    ),
    # Module 6: Forms and Input Validation
    CourseConcept(
        concept_id="form_validation",
        display_name="Form Validation",
        module_number=6,
        module_name=PROPOSED_MODULES[6],
        sub_concepts=[
            "html5_constraint_attributes",
            "submit_event_and_prevent_default",
            "custom_js_validation_feedback",
            "validation_vs_sanitization",
            "client_vs_server_validation_boundary",
        ],
        prerequisites=["html_forms", "event_handling"],
        common_errors=[
            "FORM_VALIDATION_ERROR",
            "EVENT_PREVENT_DEFAULT",
            "SEC_VALIDATION_VS_SANITIZATION",
            "SEC_CLIENT_ONLY_VALIDATION",
        ],
        evidence_types=["conceptual", "practical"],
        is_mvp=True,
        default_p_init=0.18,
        default_p_learn=0.15,
        default_p_guess=0.12,
        default_p_slip=0.10,
    ),
    # Module 7: Responsive Web Design and Mobile Web
    CourseConcept(
        concept_id="responsive_design",
        display_name="Responsive Design and Mobile Web Layouts",
        module_number=7,
        module_name=PROPOSED_MODULES[7],
        sub_concepts=[
            "viewport_meta_tag",
            "mobile_first_media_queries",
            "fluid_units_rem_vw_percent",
            "touch_targets_and_mobile_navigation",
        ],
        prerequisites=["css_flexbox"],
        common_errors=[
            "CSS_FIXED_WIDTH_OVERFLOW",
            "CSS_RESPONSIVE_BREAKPOINT",
            "MOBILE_UI",
            "MOBILE_NAVIGATION",
        ],
        evidence_types=["conceptual", "practical"],
        is_mvp=False,
    ),
    # Module 8: Browser APIs and Client Storage
    CourseConcept(
        concept_id="browser_apis",
        display_name="Browser APIs and Client Storage",
        module_number=8,
        module_name=PROPOSED_MODULES[8],
        sub_concepts=[
            "local_and_session_storage",
            "json_serialization_in_storage",
            "timers_and_history_api",
        ],
        prerequisites=["js_variables_functions", "dom_manipulation"],
        common_errors=[
            "JS_VARIABLE_FUNCTION_ERROR",
            "API_MISSING_JSON_PARSE",
        ],
        evidence_types=["conceptual", "practical"],
        is_mvp=False,
    ),
    # Module 9: Asynchronous JavaScript and REST APIs
    CourseConcept(
        concept_id="async_js_rest_apis",
        display_name="REST APIs and Asynchronous JavaScript",
        module_number=9,
        module_name=PROPOSED_MODULES[9],
        sub_concepts=[
            "promises_and_event_loop",
            "async_await_and_try_catch",
            "fetch_api_headers_body",
            "http_status_ok_checking",
            "json_response_parsing",
        ],
        prerequisites=["js_variables_functions", "js_control_flow_arrays"],
        common_errors=[
            "ASYNC_UNHANDLED_PROMISE",
            "ASYNC_AWAIT_MISUSE",
            "API_MISSING_JSON_PARSE",
            "API_IGNORED_HTTP_STATUS",
            "API_FETCH_HANDLING",
        ],
        evidence_types=["conceptual", "practical"],
        is_mvp=False,
    ),
    # Module 10: Backend Web Development and Routing
    CourseConcept(
        concept_id="backend_http_routing",
        display_name="Backend Development and HTTP Routing",
        module_number=10,
        module_name=PROPOSED_MODULES[10],
        sub_concepts=[
            "http_methods_get_post_put_delete",
            "route_params_vs_query_params",
            "request_body_and_response_status",
            "server_side_validation",
        ],
        prerequisites=["async_js_rest_apis"],
        common_errors=[
            "BACKEND_HTTP_METHOD",
            "BACKEND_ROUTE_VS_QUERY",
            "BACKEND_REQ_RES_HANDLING",
            "SEC_CLIENT_ONLY_VALIDATION",
        ],
        evidence_types=["conceptual", "practical"],
        is_mvp=False,
    ),
    # Module 11: Databases and SQL
    CourseConcept(
        concept_id="databases_sql",
        display_name="Databases and SQL",
        module_number=11,
        module_name=PROPOSED_MODULES[11],
        sub_concepts=[
            "relational_tables_keys_constraints",
            "crud_sql_queries",
            "joins_and_filtering",
            "parameterized_queries_vs_concatenation",
        ],
        prerequisites=["backend_http_routing"],
        common_errors=[
            "SQL_UNSAFE_CONCATENATION",
            "BACKEND_CRUD_LOGIC",
            "SQL_SYNTAX",
            "SQL_CONSTRAINT",
            "DATABASE_CONNECTION",
            "DATABASE_OPERATION",
        ],
        evidence_types=["conceptual", "practical"],
        is_mvp=False,
    ),
    # Module 12: Testing, Debugging, Security, and PWAs
    CourseConcept(
        concept_id="web_security_basics",
        display_name="Web Application Security Fundamentals",
        module_number=12,
        module_name=PROPOSED_MODULES[12],
        sub_concepts=[
            "xss_prevention_and_encoding",
            "csrf_and_auth_boundaries",
            "sql_injection_prevention",
            "secret_management",
        ],
        prerequisites=["form_validation", "backend_http_routing", "databases_sql"],
        common_errors=[
            "SEC_UNSAFE_HTML_INSERTION",
            "SEC_XSS_CSRF_SQLI_MISCONCEPTION",
            "SEC_EXPOSED_SECRETS",
            "SQL_UNSAFE_CONCATENATION",
        ],
        evidence_types=["conceptual", "practical"],
        is_mvp=False,
    ),
    CourseConcept(
        concept_id="testing_debugging",
        display_name="Testing and Debugging Web Applications",
        module_number=12,
        module_name=PROPOSED_MODULES[12],
        sub_concepts=[
            "browser_devtools_inspection",
            "unit_and_integration_testing",
            "mocking_network_requests",
        ],
        prerequisites=["js_variables_functions", "async_js_rest_apis"],
        common_errors=["JS_VARIABLE_FUNCTION_ERROR", "LOGICAL"],
        evidence_types=["conceptual", "practical"],
        is_mvp=False,
    ),
    CourseConcept(
        concept_id="pwa_fundamentals",
        display_name="Progressive Web Applications (PWA)",
        module_number=12,
        module_name=PROPOSED_MODULES[12],
        sub_concepts=[
            "web_app_manifest",
            "service_worker_lifecycle",
            "offline_caching_strategies",
            "installability_and_responsive_mobile_ux",
        ],
        prerequisites=["responsive_design", "browser_apis", "async_js_rest_apis"],
        common_errors=["API_FETCH_HANDLING", "CSS_RESPONSIVE_BREAKPOINT"],
        evidence_types=["conceptual", "practical"],
        is_mvp=False,
    ),
]


class CourseTaxonomy:
    """Extensible registry of Web and Mobile Application Development concepts."""

    def __init__(self, concepts: Optional[List[CourseConcept]] = None):
        items = concepts if concepts is not None else _INITIAL_CONCEPTS
        self._concepts: Dict[str, CourseConcept] = {
            c.concept_id: c for c in items
        }

    def register_concept(self, concept: CourseConcept) -> None:
        if not concept.concept_id or not concept.concept_id.strip():
            raise ValueError("concept_id cannot be empty")
        self._concepts[concept.concept_id] = concept

    def get(self, concept_id: str) -> Optional[CourseConcept]:
        return self._concepts.get(concept_id)

    def require(self, concept_id: str) -> CourseConcept:
        concept = self._concepts.get(concept_id)
        if concept is None:
            raise ValueError(f"Unknown concept_id: {concept_id}")
        return concept

    def is_valid(self, concept_id: str) -> bool:
        return concept_id in self._concepts

    def list_ids(self, mvp_only: bool = False) -> List[str]:
        return [
            cid
            for cid, c in self._concepts.items()
            if not mvp_only or c.is_mvp
        ]

    def list_concepts(self, mvp_only: bool = False) -> List[CourseConcept]:
        return [
            c
            for c in self._concepts.values()
            if not mvp_only or c.is_mvp
        ]

    def get_prerequisites(self, concept_id: str) -> List[str]:
        concept = self.require(concept_id)
        return list(concept.prerequisites)

    def get_by_module(self, module_number: int) -> List[CourseConcept]:
        return [
            c for c in self._concepts.values() if c.module_number == module_number
        ]


COURSE_TAXONOMY = CourseTaxonomy()
CONCEPT_CATALOG: Dict[str, CourseConcept] = {
    c.concept_id: c for c in _INITIAL_CONCEPTS
}


def get_concept(concept_id: str) -> Optional[CourseConcept]:
    return COURSE_TAXONOMY.get(concept_id)


def list_concepts(mvp_only: bool = False) -> List[CourseConcept]:
    return COURSE_TAXONOMY.list_concepts(mvp_only=mvp_only)


def list_mvp_concepts() -> List[CourseConcept]:
    return COURSE_TAXONOMY.list_concepts(mvp_only=True)


def get_prerequisites(concept_id: str) -> List[str]:
    return COURSE_TAXONOMY.get_prerequisites(concept_id)


def is_valid_concept(concept_id: str) -> bool:
    return COURSE_TAXONOMY.is_valid(concept_id)


def get_module_concepts(module_number: int) -> List[CourseConcept]:
    return COURSE_TAXONOMY.get_by_module(module_number)
