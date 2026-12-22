"""
Seed data module for Web and Mobile Application Development curriculum structures,
topics, prerequisites, and MVP benchmark activities.
Does NOT fabricate student performance data.
"""

import json
from sqlalchemy.orm import Session

from app.content.curriculum import (
    PROPOSED_COURSE_ID,
    PROPOSED_COURSE_NAME,
    WEB_MOBILE_CURRICULUM,
)
from app.core.logging import logger
from app.models.activity import Activity
from app.models.prerequisite import Prerequisite
from app.models.subject import Subject
from app.models.topic import Topic
from app.models.unit import Unit


_MVP_ACTIVITIES = [
    {
        "topic_code": "html_forms",
        "title": "Accessible Student Registration Form",
        "slug": "accessible-registration-form",
        "activity_type": "coding_exercise",
        "difficulty": "Easy",
        "description_md": (
            "Build an accessible HTML5 registration form containing:\n"
            "- A `<form>` element with `action=\"/register\"` and `method=\"post\"`\n"
            "- A `<label for=\"email\">` paired with `<input id=\"email\" name=\"email\" type=\"email\" required>`\n"
            "- A submit `<button type=\"submit\">Register</button>`."
        ),
        "starter_template": (
            "<!-- language: html -->\n"
            "<form action=\"/register\" method=\"post\">\n"
            "  <!-- TODO: Add accessible label and email input -->\n"
            "  <button type=\"submit\">Register</button>\n"
            "</form>\n"
        ),
        "solution_reference": (
            "<form action=\"/register\" method=\"post\">\n"
            "  <label for=\"email\">Email</label>\n"
            "  <input id=\"email\" name=\"email\" type=\"email\" required>\n"
            "  <button type=\"submit\">Register</button>\n"
            "</form>\n"
        ),
        "test_cases": [
            {"id": 1, "input": "tag:form", "expected": "contains:<form", "is_hidden": False, "explanation": "Form wrapper must exist."},
            {"id": 2, "input": "tag:label", "expected": "contains:<label", "is_hidden": False, "explanation": "Accessible label must exist."},
            {"id": 3, "input": "attr:name", "expected": "contains:name=", "is_hidden": False, "explanation": "Input requires a name attribute."},
            {"id": 4, "input": "tag:button", "expected": "contains:<button", "is_hidden": True, "explanation": "Submit control required."},
        ],
    },
    {
        "topic_code": "css_flexbox",
        "title": "Responsive Navigation Bar with CSS Flexbox",
        "slug": "css-flexbox-navbar",
        "activity_type": "coding_exercise",
        "difficulty": "Easy",
        "description_md": (
            "Style `.navbar` using CSS Flexbox so navigation items sit in a horizontal row "
            "with space distributed along the main axis (`justify-content: space-between`) "
            "and centered along the cross axis (`align-items: center`)."
        ),
        "starter_template": (
            "/* language: css */\n"
            ".navbar {\n"
            "  /* TODO: Enable flex layout and align main/cross axes */\n"
            "  padding: 12px 16px;\n"
            "}\n"
        ),
        "solution_reference": (
            ".navbar {\n"
            "  display: flex;\n"
            "  justify-content: space-between;\n"
            "  align-items: center;\n"
            "  padding: 12px 16px;\n"
            "}\n"
        ),
        "test_cases": [
            {"id": 1, "input": "prop:display:flex", "expected": "contains:display: flex", "is_hidden": False, "explanation": "Flex container required."},
            {"id": 2, "input": "prop:justify-content", "expected": "contains:justify-content", "is_hidden": False, "explanation": "Main-axis alignment required."},
            {"id": 3, "input": "prop:align-items", "expected": "contains:align-items", "is_hidden": False, "explanation": "Cross-axis alignment required."},
        ],
    },
    {
        "topic_code": "js_variables_functions",
        "title": "Cart Total Calculator Function",
        "slug": "js-cart-total-function",
        "activity_type": "coding_exercise",
        "difficulty": "Easy",
        "description_md": (
            "Write a JavaScript function `calculateTotal(price, quantity)` using `const`/`let` "
            "and strict equality (`===`) guards that returns `price * quantity` (or `0` if quantity `=== 0`)."
        ),
        "starter_template": (
            "// language: javascript\n"
            "function calculateTotal(price, quantity) {\n"
            "  // TODO: Return total price using strict equality guard\n"
            "}\n"
        ),
        "solution_reference": (
            "function calculateTotal(price, quantity) {\n"
            "  if (quantity === 0) {\n"
            "    return 0;\n"
            "  }\n"
            "  const total = price * quantity;\n"
            "  return total;\n"
            "}\n"
        ),
        "test_cases": [
            {"id": 1, "input": "calculateTotal(10, 3)", "expected": "30", "is_hidden": False},
            {"id": 2, "input": "calculateTotal(15, 0)", "expected": "0", "is_hidden": False},
            {"id": 3, "input": "strict_equality", "expected": "===", "is_hidden": True},
        ],
    },
    {
        "topic_code": "dom_manipulation",
        "title": "Safe Status Banner DOM Update",
        "slug": "dom-status-banner-update",
        "activity_type": "coding_exercise",
        "difficulty": "Medium",
        "description_md": (
            "Select the `#status-banner` element using `document.querySelector` or `document.getElementById` "
            "and safely display a user message using `textContent` (not `innerHTML`)."
        ),
        "starter_template": (
            "// language: javascript\n"
            "function updateBanner(message) {\n"
            "  // TODO: Select #status-banner and set its textContent safely\n"
            "}\n"
        ),
        "solution_reference": (
            "function updateBanner(message) {\n"
            "  const banner = document.getElementById('status-banner');\n"
            "  if (banner) {\n"
            "    banner.textContent = message;\n"
            "  }\n"
            "}\n"
        ),
        "test_cases": [
            {"id": 1, "input": "updateBanner('Saved')", "expected": "Saved", "is_hidden": False},
            {"id": 2, "input": "safe_text_sink", "expected": "textContent", "is_hidden": False},
        ],
    },
    {
        "topic_code": "event_handling",
        "title": "Prevent Default Form Submission Handler",
        "slug": "event-handling-prevent-default",
        "activity_type": "coding_exercise",
        "difficulty": "Medium",
        "description_md": (
            "Attach a `submit` event listener to `#signup-form` using `addEventListener('submit', ...)` "
            "and call `event.preventDefault()` before running client-side logic."
        ),
        "starter_template": (
            "// language: javascript\n"
            "const form = document.querySelector('#signup-form');\n"
            "// TODO: Attach submit listener and prevent default reload\n"
        ),
        "solution_reference": (
            "const form = document.querySelector('#signup-form');\n"
            "if (form) {\n"
            "  form.addEventListener('submit', (event) => {\n"
            "    event.preventDefault();\n"
            "  });\n"
            "}\n"
        ),
        "test_cases": [
            {"id": 1, "input": "listener_attached", "expected": "addEventListener", "is_hidden": False},
            {"id": 2, "input": "prevents_reload", "expected": "preventDefault", "is_hidden": False},
        ],
    },
    {
        "topic_code": "form_validation",
        "title": "Client-Side Email & Required Input Validation",
        "slug": "form-validation-email-check",
        "activity_type": "coding_exercise",
        "difficulty": "Medium",
        "description_md": (
            "Validate that the trimmed email input is non-empty and matches an email format, "
            "displaying an accessible message in `#email-error` via `textContent`."
        ),
        "starter_template": (
            "// language: javascript\n"
            "function validateEmailInput(value, errorEl) {\n"
            "  // TODO: Validate non-empty email and report via errorEl.textContent\n"
            "}\n"
        ),
        "solution_reference": (
            "function validateEmailInput(value, errorEl) {\n"
            "  const email = (value || '').trim();\n"
            "  const isValid = email.includes('@') && email.includes('.');\n"
            "  if (!isValid && errorEl) {\n"
            "    errorEl.textContent = 'Please enter a valid email address.';\n"
            "  }\n"
            "  return isValid;\n"
            "}\n"
        ),
        "test_cases": [
            {"id": 1, "input": "validateEmailInput('student@example.com')", "expected": "true", "is_hidden": False},
            {"id": 2, "input": "validateEmailInput('')", "expected": "false", "is_hidden": False},
        ],
    },
]


def seed_initial_content(db: Session) -> None:
    """
    Populates structural curriculum content for Web and Mobile Application Development:
    Subject, Units, Topics (keyed by ML concept IDs), Prerequisites, and MVP Activities.
    Does NOT create fake student attempts or performance data.
    """
    existing_subject = (
        db.query(Subject).filter(Subject.code == PROPOSED_COURSE_ID).first()
    )
    if existing_subject is not None:
        logger.info("Web and Mobile curriculum structure already seeded. Skipping.")
        return

    logger.info("Seeding Web and Mobile Application Development curriculum architecture...")

    web_subject = Subject(
        code=PROPOSED_COURSE_ID,
        name=PROPOSED_COURSE_NAME,
        description=(
            "Proposed 12-module Web and Mobile Application Development curriculum "
            "covering HTML5, CSS3, JavaScript, DOM, Events, Forms, Responsive Web, "
            "Browser APIs, REST APIs, Backend Routing, SQL, Security, Testing, and PWAs."
        ),
        is_active=True,
    )
    db.add(web_subject)
    db.flush()

    topics_map = {}

    for unit_data in WEB_MOBILE_CURRICULUM:
        unit_obj = Unit(
            subject_id=web_subject.id,
            unit_number=unit_data["unit"],
            title=f"Module {unit_data['unit']}: {unit_data['name']}",
            description=unit_data["category"],
            order_index=unit_data["unit"],
        )
        db.add(unit_obj)
        db.flush()

        for topic_data in unit_data["concepts"]:
            existing_topic = (
                db.query(Topic).filter(Topic.code == topic_data["code"]).first()
            )
            if existing_topic is not None:
                topics_map[topic_data["code"]] = existing_topic
                continue

            topic_obj = Topic(
                unit_id=unit_obj.id,
                code=topic_data["code"],
                name=topic_data["name"],
                description=topic_data["description"],
                difficulty_level=topic_data.get("difficulty_level", "Intermediate"),
                order_index=topic_data["order_index"],
            )
            db.add(topic_obj)
            db.flush()
            topics_map[topic_data["code"]] = topic_obj

    # Seed Prerequisite DAG edges directly from ml_models/course_topics.py
    for unit_data in WEB_MOBILE_CURRICULUM:
        for topic_data in unit_data["concepts"]:
            target_topic = topics_map.get(topic_data["code"])
            if not target_topic:
                continue
            for prereq_code in topic_data.get("prerequisites", []):
                prereq_topic = topics_map.get(prereq_code)
                if not prereq_topic:
                    continue
                exists = (
                    db.query(Prerequisite)
                    .filter(
                        Prerequisite.topic_id == target_topic.id,
                        Prerequisite.prerequisite_topic_id == prereq_topic.id,
                    )
                    .first()
                )
                if not exists:
                    db.add(
                        Prerequisite(
                            topic_id=target_topic.id,
                            prerequisite_topic_id=prereq_topic.id,
                            strength=1.0,
                            is_mandatory=True,
                        )
                    )

    # Seed Web & Mobile MVP Activities
    for act_data in _MVP_ACTIVITIES:
        topic_obj = topics_map.get(act_data["topic_code"])
        if not topic_obj:
            continue
        if db.query(Activity).filter(Activity.slug == act_data["slug"]).first():
            continue
        db.add(
            Activity(
                topic_id=topic_obj.id,
                title=act_data["title"],
                slug=act_data["slug"],
                activity_type=act_data["activity_type"],
                difficulty=act_data["difficulty"],
                description_md=act_data["description_md"],
                starter_template=act_data["starter_template"],
                solution_reference=act_data["solution_reference"],
                test_cases_json=json.dumps(act_data["test_cases"]),
                is_active=True,
            )
        )

    db.commit()
    logger.info("Web and Mobile curriculum seeded successfully with zero fabricated student performance.")
