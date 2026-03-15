"""
General utility functions shared across tools.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from bs4 import BeautifulSoup


def clean_html(value: Optional[str]) -> str:
    """
    Clean HTML content and extract plain text.

    Args:
        value: HTML string

    Returns:
        Plain text with HTML tags removed
    """
    if not value:
        return ""
    soup = BeautifulSoup(value, "html.parser")
    text = soup.get_text("\n")
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def compact_json(data: Any) -> str:
    """
    Convert data to compact JSON string.

    Args:
        data: Any JSON-serializable data

    Returns:
        Formatted JSON string
    """
    return json.dumps(data, ensure_ascii=True, indent=2)


def ensure_dir(path: Path) -> None:
    """
    Ensure a directory exists, creating it if necessary.

    Args:
        path: Directory path
    """
    path.mkdir(parents=True, exist_ok=True)


def log(msg: str) -> None:
    """
    Log a message with a timestamp.

    Args:
        msg: Message to log
    """
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)
