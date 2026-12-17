"""
Services package exporting external integration and validation clients.
"""

from app.services.gemini_service import gemini_service, GeminiServiceClient
from app.services.web_execution_service import web_execution_service, WebExecutionServiceClient

__all__ = [
    "gemini_service",
    "GeminiServiceClient",
    "web_execution_service",
    "WebExecutionServiceClient",
]
