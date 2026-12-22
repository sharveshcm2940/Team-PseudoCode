"""
Master API v1 Router.
Aggregates modular routes for health, concepts, problems, execution, tutoring, and learners.
"""

from fastapi import APIRouter
from app.routes.assessment_routes import router as assessment_router
from app.routes.attempt_routes import router as attempt_router
from app.routes.auth_routes import router as auth_router
from app.routes.concept_routes import router as concept_router
from app.routes.course_routes import router as course_router
from app.routes.execution_routes import router as execution_router
from app.routes.faculty_routes import router as faculty_router
from app.routes.health_routes import router as health_router
from app.routes.learner_routes import router as learner_router
from app.routes.problem_routes import router as problem_router
from app.routes.tutoring_routes import router as tutoring_router

api_v1_router = APIRouter()

api_v1_router.include_router(health_router, tags=["System Health"])
api_v1_router.include_router(concept_router, prefix="/concepts", tags=["Web & Mobile Curriculum Concepts"])
api_v1_router.include_router(problem_router, prefix="/problems", tags=["Web & Mobile Practice Activities"])
api_v1_router.include_router(execution_router, prefix="/execution", tags=["Web Validation & Execution"])
api_v1_router.include_router(tutoring_router, prefix="/tutoring", tags=["Adaptive Tutoring & Scaffolding"])
api_v1_router.include_router(learner_router, prefix="/learners", tags=["Learner Knowledge States"])
api_v1_router.include_router(course_router, prefix="/courses", tags=["Courses & Topic Configuration"])
api_v1_router.include_router(assessment_router, prefix="/assessments", tags=["Assessment Questions"])
api_v1_router.include_router(faculty_router, prefix="/faculty", tags=["Faculty"])
api_v1_router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
api_v1_router.include_router(attempt_router, prefix="/attempts", tags=["Attempts"])
