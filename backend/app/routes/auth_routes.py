"""Student registration, login and identity."""

import re
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.auth import get_auth_learner_id
from app.core.database import get_db
from app.core.security import create_token, hash_password, verify_password
from app.models.credential import StudentCredential
from app.models.student import Student
from app.utilities.exceptions import AppException
from app.utilities.response import ApiResponse, success_response

router = APIRouter()

_FAILS: Dict[str, Deque[float]] = defaultdict(deque)
_MAX_FAILS, _WINDOW = 5, 300.0
_DUMMY = hash_password("not-a-real-password")


class RegisterRequest(BaseModel):
    student_id: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_.-]+$")
    full_name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=5, max_length=150, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    student_id: str = Field(min_length=1, max_length=30)
    password: str = Field(min_length=1, max_length=128)


class LearnerInfo(BaseModel):
    id: int
    student_id: str
    full_name: str


class AuthResult(BaseModel):
    token: str
    learner: LearnerInfo


def _info(s: Student) -> LearnerInfo:
    return LearnerInfo(id=s.id, student_id=s.external_id, full_name=s.full_name)


def _check_rate(key: str) -> None:
    now = time.time()
    q = _FAILS[key]
    while q and now - q[0] > _WINDOW:
        q.popleft()
    if len(q) >= _MAX_FAILS:
        raise AppException("Too many failed sign-in attempts. Try again in a few minutes.", status_code=429)


@router.post("/register", response_model=ApiResponse[AuthResult], summary="Create a student account")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(Student).filter((Student.external_id == payload.student_id) | (Student.email == payload.email)).first():
        raise AppException("That student id or email is already registered.", status_code=409)
    student = Student(external_id=payload.student_id, full_name=payload.full_name.strip(), email=payload.email, is_active=True)
    db.add(student)
    db.flush()
    h, salt = hash_password(payload.password)
    db.add(StudentCredential(student_id=student.id, password_hash=h, salt=salt))
    db.commit()
    return success_response(data=AuthResult(token=create_token(student.id), learner=_info(student)), message="Account created")


@router.post("/login", response_model=ApiResponse[AuthResult], summary="Sign in")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    key = f"{payload.student_id.lower()}|{request.client.host if request.client else '?'}"
    _check_rate(key)
    student = db.query(Student).filter(Student.external_id == payload.student_id, Student.is_active == True).first()  # noqa: E712
    cred = db.get(StudentCredential, student.id) if student else None
    # Always run one scrypt verification so response time does not reveal whether the id exists.
    h, salt = (cred.password_hash, cred.salt) if cred else _DUMMY
    ok = verify_password(payload.password, h, salt) and cred is not None
    if not ok:
        _FAILS[key].append(time.time())
        raise AppException("Incorrect student id or password.", status_code=401)
    _FAILS.pop(key, None)
    return success_response(data=AuthResult(token=create_token(student.id), learner=_info(student)), message="Signed in")


@router.get("/me", response_model=ApiResponse[LearnerInfo], summary="Current learner")
def me(auth_id: Optional[int] = Depends(get_auth_learner_id), db: Session = Depends(get_db)):
    student = db.get(Student, auth_id) if auth_id is not None else None
    if not student:
        raise AppException("Sign in to continue.", status_code=401)
    return success_response(data=_info(student), message="OK")
