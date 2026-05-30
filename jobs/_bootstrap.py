"""Shared PYTHONPATH setup for CLI jobs (load via importlib, not as a package)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

for subpath in (ROOT / "packages", ROOT / "apps" / "api"):
    entry = str(subpath)
    if entry not in sys.path:
        sys.path.insert(0, entry)
