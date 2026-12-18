"""Ollama client: offline and malformed-server behaviour must degrade, never raise."""

import pytest

from app.ai_tutor.ollama_client import OllamaClient

DEAD = "http://127.0.0.1:9"  # nothing listens here


@pytest.mark.asyncio
async def test_health_offline():
    h = await OllamaClient(base_url=DEAD, model_name="llama3.2").check_health()
    assert h["status"] == "offline" and h["is_healthy"] is False


@pytest.mark.asyncio
async def test_generate_offline_returns_failure_not_exception():
    r = await OllamaClient(base_url=DEAD, model_name="llama3.2").generate_content("hi")
    assert r["success"] is False and r["text"] == "" and r["error"]


@pytest.mark.asyncio
async def test_unconfigured():
    c = OllamaClient(base_url="", model_name="")
    assert c.is_configured is False
    r = await c.generate_content("hi")
    assert r["is_unconfigured"] is True


@pytest.mark.asyncio
async def test_hint_falls_back_when_ollama_offline(client, db_session, monkeypatch):
    from app.ai_tutor.ollama_client import ollama_client

    monkeypatch.setattr(ollama_client, "base_url", DEAD)
    from app.content.seed_data import seed_initial_content

    seed_initial_content(db_session)
    res = client.post(
        "/api/v1/tutoring/hint",
        json={"student_id": 1, "activity_id": 1, "current_code": "<form></form>", "scaffold_level": 1},
    )
    assert res.status_code == 200
    assert res.json()["data"]["is_fallback"] is True
