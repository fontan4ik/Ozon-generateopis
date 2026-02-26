"""Custom exceptions for pipeline."""

from typing import Dict, Any


class PipelineStepError(Exception):
    """Raised when a pipeline step fails."""

    def __init__(self, step: str, message: str, details: Dict[str, Any] | None = None):
        self.step = step
        self.message = message
        self.details = details or {}
        super().__init__(f"{step}: {message}")
