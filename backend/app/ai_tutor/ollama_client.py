"""
Ollama client for Web and Mobile Application Development tutoring.

Talks to a locally hosted Ollama server (OLLAMA_BASE_URL / OLLAMA_MODEL). It exposes the same
interface the tutor modules already use (`is_configured`, `check_health`, `generate_content`)
so every caller degrades to deterministic fallbacks when Ollama is offline or the model is missing.
The LLM only produces wording; correctness and mastery always come from the backend.
"""

from typing import Any, Dict, Optional
import httpx

from app.core.config import settings
from app.core.logging import logger

_NAME = "Ollama (local LLM)"


class OllamaClient:
    def __init__(
        self,
        base_url: Optional[str] = None,
        model_name: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
    ):
        self.base_url = (base_url if base_url is not None else settings.OLLAMA_BASE_URL).rstrip("/")
        self.model_name = model_name if model_name is not None else settings.OLLAMA_MODEL
        self.timeout_seconds = timeout_seconds if timeout_seconds is not None else settings.OLLAMA_TIMEOUT_SECONDS

    @property
    def is_configured(self) -> bool:
        return bool(self.base_url and self.model_name)

    def _status(self, status: str, healthy: bool, message: str) -> Dict[str, Any]:
        return {
            "name": _NAME,
            "status": status,
            "is_healthy": healthy,
            "endpoint": self.base_url,
            "model": self.model_name,
            "message": message,
        }

    async def check_health(self) -> Dict[str, Any]:
        if not self.is_configured:
            return self._status("unconfigured", False, "OLLAMA_BASE_URL / OLLAMA_MODEL not set. Tutoring uses deterministic fallbacks.")
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                res = await client.get(f"{self.base_url}/api/tags")
            if res.status_code != 200:
                return self._status("degraded", False, f"Ollama returned HTTP {res.status_code}. Using fallbacks.")
            names = [m.get("name", "") for m in res.json().get("models", [])]
            if not any(n == self.model_name or n.split(":")[0] == self.model_name.split(":")[0] for n in names):
                return self._status("model_missing", False, f"Ollama is running but model '{self.model_name}' is not pulled. Using fallbacks.")
            return self._status("online", True, f"Ollama model {self.model_name} is available.")
        except httpx.RequestError:
            return self._status("offline", False, "Ollama is not reachable. Tutoring uses deterministic fallbacks.")

    @staticmethod
    def _fail(error: str, unconfigured: bool = False) -> Dict[str, Any]:
        return {"success": False, "text": "", "raw_response": None, "error": error, "is_unconfigured": unconfigured}

    async def generate_content(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.2,
        max_output_tokens: int = 600,
        response_mime_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not self.is_configured:
            return self._fail("Ollama is not configured.", unconfigured=True)

        payload: Dict[str, Any] = {
            "model": self.model_name,
            "prompt": prompt,
            "stream": False,
            "think": False,  # no hidden reasoning tokens: keeps hints short and fast
            "options": {"temperature": temperature, "num_predict": max_output_tokens},
        }
        if system_instruction:
            payload["system"] = system_instruction
        if response_mime_type == "application/json":
            payload["format"] = "json"

        try:
            async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                res = await client.post(f"{self.base_url}/api/generate", json=payload)
            if res.status_code != 200:
                logger.warning(f"Ollama HTTP {res.status_code}: {res.text[:160]}")
                return self._fail(f"Ollama returned HTTP {res.status_code}.")
            data = res.json()
            text = (data.get("response") or "").strip()
            if not text:
                return self._fail("Ollama returned an empty response.")
            return {"success": True, "text": text, "raw_response": data, "error": None, "is_unconfigured": False}
        except httpx.TimeoutException:
            return self._fail(f"Ollama timed out after {self.timeout_seconds}s.")
        except httpx.RequestError as exc:
            return self._fail(f"Ollama is unreachable: {exc}")
        except ValueError:
            return self._fail("Ollama returned malformed JSON.")


ollama_client = OllamaClient()
