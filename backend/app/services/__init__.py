"""
Services package exporting external validation clients.
"""

from app.services.web_execution_service import web_execution_service, WebExecutionServiceClient

__all__ = [
    "web_execution_service",
    "WebExecutionServiceClient",
]
