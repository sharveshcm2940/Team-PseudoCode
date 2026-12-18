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
    {
        "topic_code": "html_forms", "slug": "q-html-method-attr", "format": "mcq", "difficulty": "Easy",
        "title": "Choosing the HTTP method of a form",
        "prompt": "Which `<form>` attribute sets the HTTP method (GET or POST) used to send the data?",
        "options": _opts("`action`", "`method`", "`enctype`", "`target`"),
        "correct": ["b"],
        "explanation": "`method` picks GET or POST. `action` is the URL, `enctype` the encoding, and `target` where the response opens.",
    },
    {
        "topic_code": "html_forms", "slug": "q-html-submitted-fields", "format": "output_prediction", "difficulty": "Hard",
        "title": "Predict: how many fields are submitted",
        "prompt": "How many fields does this form send when submitted? Answer with a number.\n\n```html\n<form>\n  <input name=\"a\" value=\"1\">\n  <input value=\"2\">\n  <input name=\"c\" value=\"3\" disabled>\n</form>\n```",
        "accepted": ["1"],
        "explanation": "Only fields that have a `name` and are not `disabled` are submitted. Only `a` qualifies.",
    },
    {
        "topic_code": "css_flexbox", "slug": "q-flex-wrap", "format": "multi_select", "difficulty": "Medium",
        "title": "Making flex items wrap",
        "prompt": "Select **all** declarations that let flex items wrap onto new lines when they run out of space.",
        "options": _opts("`flex-wrap: wrap`", "`flex-flow: row wrap`", "`flex-direction: wrap`", "`align-content: wrap`"),
        "correct": ["a", "b"],
        "explanation": "`flex-wrap: wrap` enables wrapping, and `flex-flow` is shorthand for `flex-direction` plus `flex-wrap`. `flex-direction` has no `wrap` value.",
    },
    {
        "topic_code": "css_flexbox", "slug": "q-flex-grow", "format": "mcq", "difficulty": "Medium",
        "title": "What flex: 1 does",
        "prompt": "Three sibling items in a flex row each have `flex: 1`. What happens to the free space in the row?",
        "options": _opts("It is shared equally between the three items", "Only the first item grows", "The items shrink to zero width", "The items stack vertically"),
        "correct": ["a"],
        "explanation": "`flex: 1` sets `flex-grow: 1`, so each item takes an equal share of the remaining space.",
    },
    {
        "topic_code": "js_variables_functions", "slug": "q-js-equality", "format": "output_prediction", "difficulty": "Medium",
        "title": "Predict the output: == versus ===",
        "prompt": "What does this print? Separate the two values with a space.\n\n```javascript\nconsole.log(0 == '0', 0 === '0');\n```",
        "accepted": ["true false"],
        "explanation": "`==` converts types before comparing, so `0 == '0'` is true. `===` also compares types, so it is false.",
    },
    {
        "topic_code": "js_variables_functions", "slug": "q-js-const", "format": "mcq", "difficulty": "Easy",
        "title": "Preventing reassignment",
        "prompt": "Which keyword declares a variable that cannot be reassigned?",
        "options": _opts("`var`", "`let`", "`const`", "`static`"),
        "correct": ["c"],
        "explanation": "`const` forbids reassigning the binding (an object it points to can still be changed).",
    },
    {
        "topic_code": "dom_manipulation", "slug": "q-dom-queryselector-first", "format": "mcq", "difficulty": "Easy",
        "title": "querySelector with several matches",
        "prompt": "Three elements have the class `item`. What does `document.querySelector('.item')` return?",
        "options": _opts("The first matching element", "All three elements as an array", "The last matching element", "`null`"),
        "correct": ["a"],
        "explanation": "`querySelector` returns the first match. Use `querySelectorAll` to get all of them.",
    },
    {
        "topic_code": "dom_manipulation", "slug": "q-dom-add-element", "format": "multi_select", "difficulty": "Medium",
        "title": "Adding an element to the page",
        "prompt": "Select **all** that put a newly created `<li>` called `el` into an existing list `ul`.",
        "options": _opts("`ul.appendChild(el)`", "`ul.append(el)`", "`document.createElement('li')` on its own", "`el.getAttribute('id')`"),
        "correct": ["a", "b"],
        "explanation": "`createElement` only makes a detached element. It appears on the page once you append it to something in the document.",
    },
    {
        "topic_code": "event_handling", "slug": "q-event-once", "format": "mcq", "difficulty": "Medium",
        "title": "Run a handler only once",
        "prompt": "Which `addEventListener` option makes the handler run at most one time?",
        "options": _opts("`{ once: true }`", "`{ passive: true }`", "`{ capture: true }`", "`{ single: true }`"),
        "correct": ["a"],
        "explanation": "`{ once: true }` removes the listener after its first call. `passive` and `capture` do different things.",
    },
    {
        "topic_code": "event_handling", "slug": "q-event-two-listeners", "format": "output_prediction", "difficulty": "Easy",
        "title": "Predict the output: two listeners",
        "prompt": "A button has two click listeners added in this order: the first logs `A`, the second logs `B`. The user clicks once. What is logged? Separate with a space.",
        "accepted": ["a b"],
        "explanation": "Listeners on the same element run in the order they were added, and both run.",
    },
    {
        "topic_code": "form_validation", "slug": "q-validation-required", "format": "mcq", "difficulty": "Easy",
        "title": "Requiring a field in HTML",
        "prompt": "Which HTML attribute stops a form from submitting when a field is empty?",
        "options": _opts("`required`", "`mandatory`", "`validate`", "`notempty`"),
        "correct": ["a"],
        "explanation": "`required` is the built-in attribute. The browser shows a message and blocks submission.",
    },
    {
        "topic_code": "form_validation", "slug": "q-validation-regex", "format": "output_prediction", "difficulty": "Medium",
        "title": "Predict the output: a regex check",
        "prompt": "What does this print?\n\n```javascript\nconsole.log(/^\\d{3}$/.test('12a'));\n```",
        "accepted": ["false"],
        "explanation": "The pattern needs exactly three digits from start to end. `12a` has a letter, so `test` returns false.",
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
