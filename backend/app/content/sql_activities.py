"""SQL practice activities. Graded by the runner against an in-memory SQLite database."""

import json
from sqlalchemy.orm import Session

from app.core.logging import logger
from app.models.activity import Activity
from app.models.topic import Topic

_SEED = (
    "CREATE TABLE scores(name TEXT, points INTEGER);"
    "INSERT INTO scores VALUES('Ana',92),('Ben',85),('Cy',61),('Dee',78);"
)

SQL_ACTIVITIES = [
    {
        "topic_code": "databases_sql",
        "title": "Top Scorers Query",
        "slug": "sql-top-scorers",
        "difficulty": "Easy",
        "description_md": (
            "The table `scores(name, points)` holds quiz results.\n"
            "Write one `SELECT` that returns the **names** of students with at least 80 points, "
            "highest score first."
        ),
        "starter_template": "-- language: sql\nSELECT\n  -- TODO: names of students with points >= 80, highest first\nFROM scores;\n",
        "solution_reference": "SELECT name FROM scores WHERE points >= 80 ORDER BY points DESC;",
        "test_cases": [
            {"id": 1, "input": _SEED, "expected": "Ana\nBen", "is_hidden": False, "explanation": "Returns Ana then Ben for the sample data."},
            {"id": 2, "input": "CREATE TABLE scores(name TEXT, points INTEGER);INSERT INTO scores VALUES('Zed',80),('Yan',99);", "expected": "Yan\nZed", "is_hidden": True, "explanation": "80 counts (>=), and order is highest first."},
            {"id": 3, "input": "CREATE TABLE scores(name TEXT, points INTEGER);INSERT INTO scores VALUES('Low',10);", "expected": "", "is_hidden": True, "explanation": "No qualifying rows gives an empty result."},
        ],
    },
]


def seed_sql_activities(db: Session) -> int:
    added = 0
    topics = {t.code: t for t in db.query(Topic).all()}
    for item in SQL_ACTIVITIES:
        topic = topics.get(item["topic_code"])
        if topic is None or db.query(Activity).filter(Activity.slug == item["slug"]).first():
            continue
        db.add(
            Activity(
                topic_id=topic.id,
                title=item["title"],
                slug=item["slug"],
                activity_type="coding_exercise",
                difficulty=item["difficulty"],
                description_md=item["description_md"],
                starter_template=item["starter_template"],
                solution_reference=item["solution_reference"],
                test_cases_json=json.dumps(item["test_cases"]),
                is_active=True,
            )
        )
        added += 1
    if added:
        db.commit()
        logger.info(f"Seeded {added} SQL activity(ies).")
    return added
