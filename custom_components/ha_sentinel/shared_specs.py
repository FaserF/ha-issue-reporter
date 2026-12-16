"""Loader for shared issue-reporter JSON specs synced from FaserF/repo-template."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

_SPECS_DIR = Path(__file__).resolve().parent / "shared_specs"


@lru_cache(maxsize=8)
def load_shared_spec(filename: str) -> dict[str, Any]:
    """Load and cache a JSON specification file from shared_specs/."""
    path = _SPECS_DIR / filename
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def compile_regex_list(
    patterns: list[str], *, flags: int = re.IGNORECASE
) -> tuple[re.Pattern[str], ...]:
    """Compile a list of regex strings into a tuple of compiled patterns."""
    return tuple(re.compile(pat, flags) for pat in patterns if pat.strip())
