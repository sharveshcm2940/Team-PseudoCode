"""FastAPI dependencies for learner authentication and ownership checks."""

from typing import Optional

from fastapi import Header

from app.core.config import settings
from app.core.security import read_token
from app.utilities.exceptions import AppException


def get_auth_learner_id(authorization: Optional[str] = Header(default=None)) -> Optional[int]:
    """
    Returns the authenticated student id from `Authorization: Bearer <token>`.
    When AUTH_REQUIRED is on, a missing or invalid token is a 401. When it is off (legacy/dev/tests),
    a missing token yields None and the request's own learner id is trusted.
    """
    if authorization and authorization.lower().startswith("bearer "):
        sid = read_token(authorization[7:].strip())
        if sid is not None:
            return sid
        if settings.AUTH_REQUIRED:
            raise AppException("Your session has expired. Please sign in again.", status_code=401)
    elif settings.AUTH_REQUIRED:
        raise AppException("Sign in to continue.", status_code=401)
    return None


def resolve_learner(auth_id: Optional[int], requested: Optional[int]) -> int:
    """
    The id every handler must use. With a valid token, a different requested id is forbidden:
    one learner can never read or write another learner's data.
    """
    if auth_id is not None:
        if requested is not None and requested != auth_id:
            raise AppException("You can only access your own data.", status_code=403)
        return auth_id
    return requested if requested is not None else 1
