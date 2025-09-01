"""
Shared pytest configuration and fixtures for the Phase 6 test suite.

Provides:
- Repository root import path setup
- tmp_output: temp OUTPUT_ROOT/CONTENT_ROOT/LOGS_ROOT
- env_stub_crawl: environment for stub crawling
- example_csv: tiny CSV factory helper
"""

from __future__ import annotations

import os
import sys
import csv
import tempfile
from pathlib import Path
from typing import Callable, Iterable, Mapping, Any

import pytest


# Ensure repository root is on sys.path so `import src...` works from any subfolder
_THIS_FILE = Path(__file__).resolve()
for parent in [_THIS_FILE.parent] + list(_THIS_FILE.parents):
    if (parent / "src").exists():
        if str(parent) not in sys.path:
            sys.path.insert(0, str(parent))
        break


@pytest.fixture
def tmp_output(monkeypatch: pytest.MonkeyPatch):
    """Create a temp output sandbox and point env to it.

    Exposes OUTPUT_ROOT, CONTENT_ROOT, LOGS_ROOT. Cleans up automatically.
    Returns the base temp directory as `Path` for convenience.
    """
    base = Path(tempfile.mkdtemp(prefix="p6_tests_"))
    output = base / "output"
    content = base / "content"
    logs = base / "logs"
    output.mkdir(parents=True, exist_ok=True)
    content.mkdir(parents=True, exist_ok=True)
    logs.mkdir(parents=True, exist_ok=True)

    monkeypatch.setenv("OUTPUT_ROOT", str(output))
    monkeypatch.setenv("CONTENT_ROOT", str(content))
    monkeypatch.setenv("LOGS_ROOT", str(logs))

    yield base

    # Cleanup handled by OS temp; no explicit rm to avoid permission traps


@pytest.fixture
def env_stub_crawl(monkeypatch: pytest.MonkeyPatch):
    """Force stub crawling and ignore robots for deterministic tests."""
    monkeypatch.setenv("CRAWL_MODE", "stub")
    monkeypatch.setenv("RESPECT_ROBOTS_TXT", "0")
    yield


@pytest.fixture
def example_csv(tmp_path: Path) -> Callable[[Iterable[Mapping[str, Any]]], Path]:
    """Factory that writes a tiny CSV file for tests and returns its path.

    Usage:
        path = example_csv([{"url": "https://...", "title": "..."}])
    """

    def _make(rows: Iterable[Mapping[str, Any]]) -> Path:
        rows = list(rows)
        if not rows:
            raise ValueError("example_csv requires at least one row")
        headers = list(rows[0].keys())
        path = tmp_path / "example.csv"
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=headers)
            w.writeheader()
            for r in rows:
                w.writerow(r)
        return path

    return _make


@pytest.fixture
def freeze_time(monkeypatch: pytest.MonkeyPatch) -> Callable[[float], None]:
    """Freeze time.time() to a fixed epoch for deterministic timing tests.

    Example:
        freezer = freeze_time
        freezer(1_723_000_000.0)
    """

    def _freeze(epoch_seconds: float) -> None:
        monkeypatch.setattr("time.time", lambda: float(epoch_seconds))

    return _freeze

