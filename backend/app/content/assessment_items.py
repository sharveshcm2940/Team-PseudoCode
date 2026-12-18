"""
Starter question bank (MCQ, multiple-select, output prediction) for the six MVP concepts.
Answer keys live only on the server (Activity.test_cases_json) and are never sent to the browser.
This is a small starter set; instructors should review and extend it.
"""

import json
from sqlalchemy.orm import Session

from app.core.logging import logger
from app.models.activity import Activity
from app.models.topic import Topic

QUESTION_FORMATS = ("mcq", "multi_select", "output_prediction", "debugging", "scenario")
MULTI_FORMATS = ("multi_select",)


def _opts(*texts):
    return [{"id": chr(97 + i), "text": t} for i, t in enumerate(texts)]


ASSESSMENT_ITEMS = [
    {
        "topic_code": "html_forms", "slug": "q-html-label-for", "format": "mcq", "difficulty": "Easy",
        "title": "Linking a label to an input",
        "prompt": "Which attribute connects a `<label>` to its `<input>` so clicking the label focuses the input?",
        "options": _opts("The label's `for` attribute, matching the input's `id`", "The label's `name` attribute", "The input's `label` attribute", "The input's `class` attribute"),
        "correct": ["a"],
        "explanation": "`<label for=\"email\">` pairs with `<input id=\"email\">`. This also gives screen readers an accessible name.",
    },
    {
        "topic_code": "html_forms", "slug": "q-html-input-types", "format": "multi_select", "difficulty": "Medium",
        "title": "Input types with built-in validation",
        "prompt": "Select **all** input types where the browser checks the value's format before submitting.",
        "options": _opts("`type=\"email\"`", "`type=\"url\"`", "`type=\"number\"`", "`type=\"text\"`", "`type=\"hidden\"`"),
        "correct": ["a", "b", "c"],
        "explanation": "email, url and number are format-checked. `text` accepts any string and `hidden` is not user-editable.",
    },
    {
        "topic_code": "css_flexbox", "slug": "q-flex-cross-axis", "format": "mcq", "difficulty": "Easy",
        "title": "Flexbox cross-axis alignment",
        "prompt": "A container has `display: flex; flex-direction: row;`. Which property aligns items along the **cross axis** (vertically)?",
        "options": _opts("`justify-content`", "`align-items`", "`flex-wrap`", "`order`"),
        "correct": ["b"],
        "explanation": "`justify-content` works on the main axis (horizontal for `row`); `align-items` works on the cross axis. With `flex-direction: column` the two swap.",
    },
    {
        "topic_code": "css_flexbox", "slug": "q-flex-column-axis", "format": "output_prediction", "difficulty": "Medium",
        "title": "Main axis with flex-direction: column",
        "prompt": "A flex container has `flex-direction: column`. In which direction does `justify-content` distribute items? Answer with one word: `horizontal` or `vertical`.",
        "accepted": ["vertical", "vertically"],
        "explanation": "`justify-content` always follows the main axis. For `column` the main axis is vertical, so `align-items` becomes the horizontal one.",
    },
    {
        "topic_code": "js_variables_functions", "slug": "q-js-scope-output", "format": "output_prediction", "difficulty": "Medium",
        "title": "Predict the output: block and function scope",
        "prompt": "What does this print? Write the values separated by a space.\n\n```javascript\nlet x = 1;\nfunction f() { let x = 2; return x; }\nconsole.log(f(), x);\n```",
        "accepted": ["2 1"],
        "explanation": "The `x` inside `f` shadows the outer one, so `f()` returns 2 while the outer `x` is still 1.",
    },
    {
        "topic_code": "js_variables_functions", "slug": "q-js-typeof-null", "format": "mcq", "difficulty": "Medium",
        "title": "typeof null",
        "prompt": "What does `typeof null` evaluate to in JavaScript?",
        "options": _opts("`\"null\"`", "`\"object\"`", "`\"undefined\"`", "`\"number\"`"),
        "correct": ["b"],
        "explanation": "It is a long-standing quirk: `typeof null` is `\"object\"`. Check for null with `value === null`.",
    },
    {
        "topic_code": "dom_manipulation", "slug": "q-dom-textcontent", "format": "mcq", "difficulty": "Medium",
        "title": "Inserting untrusted text safely",
        "prompt": "You want to show text typed by a user inside a `<p>`. Which is the safer property to set?",
        "options": _opts("`innerHTML`", "`textContent`", "`outerHTML`", "`insertAdjacentHTML`"),
        "correct": ["b"],
        "explanation": "`textContent` treats the value as plain text. The HTML-parsing properties can run injected markup (XSS).",
    },
    {
        "topic_code": "dom_manipulation", "slug": "q-dom-queryselectorall", "format": "output_prediction", "difficulty": "Easy",
        "title": "Predict the output: querySelectorAll",
        "prompt": "Given `<ul><li>A</li><li>B</li><li>C</li></ul>`, what number does `document.querySelectorAll('li').length` give?",
        "accepted": ["3"],
        "explanation": "`querySelectorAll` returns every matching element, so three `<li>` give 3.",
    },
    {
        "topic_code": "event_handling", "slug": "q-event-preventdefault", "format": "multi_select", "difficulty": "Medium",
        "title": "What preventDefault does",
        "prompt": "Select **all** true statements about `event.preventDefault()`.",
        "options": _opts(
            "In a form's `submit` handler it stops the browser from submitting and reloading the page",
            "It stops the event from bubbling to parent elements",
            "It cancels the browser's default action for that event",
            "It removes the event listener",
        ),
        "correct": ["a", "c"],
        "explanation": "`preventDefault()` cancels the default action only. Stopping bubbling is `stopPropagation()`, and listeners are removed with `removeEventListener`.",
    },
    {
        "topic_code": "event_handling", "slug": "q-event-bubbling", "format": "output_prediction", "difficulty": "Hard",
        "title": "Predict the output: event bubbling",
        "prompt": "A `<div id=\"outer\">` contains `<button id=\"inner\">`. Each has a click listener that logs its own id (`outer` or `inner`). The user clicks the button. What is logged, in order? Separate with a space.",
        "accepted": ["inner outer"],
        "explanation": "Events fire on the target first, then bubble up to ancestors: `inner` then `outer`.",
    },
    {
        "topic_code": "form_validation", "slug": "q-validation-server", "format": "mcq", "difficulty": "Medium",
        "title": "Client-side validation and security",
        "prompt": "A form validates every field in JavaScript before submitting. Is that enough to protect the server from bad input?",
        "options": _opts("Yes, the browser blocks invalid data", "No, requests can bypass the page, so the server must validate too", "Yes, if the form uses HTTPS", "No, but only older browsers skip validation"),
        "correct": ["b"],
        "explanation": "Client-side checks improve usability only. Anyone can send a request directly, so the server must validate and sanitise.",
    },
    {
        "topic_code": "form_validation", "slug": "q-validation-empty", "format": "multi_select", "difficulty": "Medium",
        "title": "Checking a required field is filled",
        "prompt": "Select **all** valid ways to check that a required text input is not empty.",
        "options": _opts("`input.value.trim() !== ''`", "`input.checkValidity()` on an input with the `required` attribute", "`input.value === null`", "`input.isEmpty()`"),
        "correct": ["a", "b"],
        "explanation": "`value` is always a string (never `null`) and there is no `isEmpty()` method. Trim before comparing so spaces do not count as input.",
    },
    {
        "topic_code": "html_forms", "slug": "q-debug-form-missing-name", "format": "debugging", "difficulty": "Medium",
        "title": "Debug: the email is never submitted",
        "prompt": "This form submits, but the server never receives the email. What is the bug?\n\n```html\n<form action=\"/join\" method=\"post\">\n  <label for=\"email\">Email</label>\n  <input id=\"email\" type=\"email\">\n  <button>Join</button>\n</form>\n```",
        "options": _opts("The input has no `name` attribute, so its value is not sent", "The label is missing a `name` attribute", "`method=\"post\"` must be uppercase", "The button needs `type=\"email\"`"),
        "correct": ["a"],
        "explanation": "Browsers send form fields by their `name`. `id` is only for scripts, styles and label pairing.",
    },
    {
        "topic_code": "css_flexbox", "slug": "q-debug-flex-center", "format": "debugging", "difficulty": "Medium",
        "title": "Debug: the card is not vertically centred",
        "prompt": "The card should be centred horizontally and vertically, but it sits at the top. What is the bug?\n\n```css\n.page { display: flex; justify-content: center; }\n```",
        "options": _opts("`justify-content` only centres on the main axis; add `align-items: center` and give `.page` a height", "`display: flex` must be `display: block`", "`justify-content` should be `text-align`", "Flexbox cannot centre vertically"),
        "correct": ["a"],
        "explanation": "Vertical centring in a row flex container needs `align-items: center`, and the container needs a height (e.g. `min-height: 100vh`) to centre within.",
    },
    {
        "topic_code": "js_variables_functions", "slug": "q-debug-js-undefined", "format": "debugging", "difficulty": "Easy",
        "title": "Debug: why undefined?",
        "prompt": "`add(2, 3)` prints `undefined`. What is the bug?\n\n```javascript\nfunction add(a, b) {\n  a + b;\n}\nconsole.log(add(2, 3));\n```",
        "options": _opts("The function never returns the sum, so it returns `undefined`", "`a + b` must use `===`", "`console.log` cannot print numbers", "Functions need the `async` keyword"),
        "correct": ["a"],
        "explanation": "A function without a `return` statement returns `undefined`. Use `return a + b;`.",
    },
    {
        "topic_code": "dom_manipulation", "slug": "q-scenario-xss-comment", "format": "scenario", "difficulty": "Hard",
        "title": "Scenario: displaying user comments",
        "prompt": "You are building a comment board. Users type a comment and you show it on the page. A tester posts `<img src=x onerror=alert(1)>` and an alert pops up for every visitor. What is the best fix?",
        "options": _opts("Render comments with `textContent` instead of `innerHTML`", "Hide the comment box from the tester", "Add a `required` attribute to the comment box", "Convert the comment to uppercase"),
        "correct": ["a"],
        "explanation": "`textContent` shows the markup as plain text instead of running it. This is how you avoid DOM-based XSS.",
    },
    {
        "topic_code": "event_handling", "slug": "q-scenario-double-submit", "format": "scenario", "difficulty": "Medium",
        "title": "Scenario: the signup form reloads the page",
        "prompt": "Your signup form validates in a `click` handler on the button, but the page still reloads and the error message disappears. Which change fixes this most directly?",
        "options": _opts("Listen for the form's `submit` event and call `event.preventDefault()` when validation fails", "Change the button's colour", "Move the script to the top of the `<head>` without changing it", "Replace `addEventListener` with `onload`"),
        "correct": ["a"],
        "explanation": "The reload is the form's default submit action. Handle `submit` (so keyboard Enter is covered too) and cancel it with `preventDefault()` when the input is invalid.",
    },
    {
        "topic_code": "form_validation", "slug": "q-scenario-api-bypass", "format": "scenario", "difficulty": "Hard",
        "title": "Scenario: negative quantities in the database",
        "prompt": "Your order form blocks negative quantities with JavaScript, yet the database contains an order with quantity -5. What is the most likely explanation and the right fix?",
        "options": _opts("The request was sent without the page (e.g. with a script); validate the quantity on the server too", "The browser cache stored an old value; clear it", "The input should use `type=\"text\"`", "JavaScript validation does not work in production"),
        "correct": ["a"],
        "explanation": "Client-side checks can be bypassed by calling the endpoint directly. Always validate on the server.",
    },
]


def seed_assessment_items(db: Session) -> int:
    """Idempotently adds question-bank activities (by slug). Safe on existing databases."""
    added = 0
    topics = {t.code: t for t in db.query(Topic).all()}
    for item in ASSESSMENT_ITEMS:
        topic = topics.get(item["topic_code"])
        if topic is None or db.query(Activity).filter(Activity.slug == item["slug"]).first():
            continue
        spec = {
            "format": item["format"],
            "multi": bool(item.get("multi", item["format"] in MULTI_FORMATS)),
            "options": item.get("options", []),
            "correct": item.get("correct", []),
            "accepted": item.get("accepted", []),
            "explanation": item["explanation"],
        }
        db.add(
            Activity(
                topic_id=topic.id,
                title=item["title"],
                slug=item["slug"],
                activity_type=item["format"],
                difficulty=item["difficulty"],
                description_md=item["prompt"],
                starter_template="",
                test_cases_json=json.dumps(spec),
                is_active=True,
            )
        )
        added += 1
    if added:
        db.commit()
        logger.info(f"Seeded {added} assessment question(s).")
    return added
