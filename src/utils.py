"""Utility functions for the pipeline."""

import json
import time
from datetime import datetime
from functools import wraps
from pathlib import Path
from typing import Callable, Any, Dict


def measure_time(func: Callable) -> Callable:
    """Decorator to measure function execution time."""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start = time.time()
        try:
            result = await func(*args, **kwargs)
            duration_ms = int((time.time() - start) * 1000)
            return result, duration_ms
        except Exception as e:
            duration_ms = int((time.time() - start) * 1000)
            raise e from e
    return wrapper


def log_event(log_file: Path, event: Dict[str, Any]) -> None:
    """Write an event to the JSONL log file."""
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")


def format_timestamp(dt: datetime | None = None) -> str:
    """Format datetime as ISO string."""
    if dt is None:
        dt = datetime.now()
    return dt.isoformat()


def sanitize_filename(name: str) -> str:
    """Sanitize string for safe filename usage."""
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        name = name.replace(char, "_")
    return name.strip()


def ensure_dir(path: Path) -> Path:
    """Ensure directory exists, create if needed."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def read_file_safe(path: Path, encoding: str = "utf-8") -> str:
    """Read file safely, return empty string on error."""
    try:
        with open(path, "r", encoding=encoding) as f:
            return f.read()
    except Exception:
        return ""


def write_file_safe(path: Path, content: str, encoding: str = "utf-8") -> bool:
    """Write file safely, return success status."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding=encoding) as f:
            f.write(content)
        return True
    except Exception:
        return False


def append_file_safe(path: Path, content: str, encoding: str = "utf-8") -> bool:
    """Append to file safely, return success status."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding=encoding) as f:
            f.write(content)
        return True
    except Exception:
        return False


def count_words(text: str) -> int:
    """Count words in text (basic implementation)."""
    return len(text.split())


def count_chars(text: str, without_spaces: bool = False) -> int:
    """Count characters in text."""
    if without_spaces:
        return len(text.replace(" ", "").replace("\n", ""))
    return len(text)
