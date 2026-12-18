"""
Pytest configuration and test fixtures.
Sets up an in-memory SQLite database and test HTTP client.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app

# In-memory SQLite engine for fast, isolated unit testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db_session():
    """Provides a clean in-memory database session for each test."""
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    """Provides a TestClient with dependency override for get_db."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()



@pytest.fixture(autouse=True)
def _offline_llm(monkeypatch):
    """Tests must not depend on (or wait for) a real local Ollama server."""
    from app.ai_tutor.ollama_client import ollama_client

    monkeypatch.setattr(ollama_client, "base_url", "http://127.0.0.1:9")


@pytest.fixture(autouse=True)
def _auth_off_by_default(request, monkeypatch):
    """Legacy tests send learner ids directly. Tests marked `auth` run with real authentication."""
    from app.core.config import settings

    monkeypatch.setattr(settings, "AUTH_REQUIRED", request.node.get_closest_marker("auth") is not None)
