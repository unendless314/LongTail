import pytest
from datetime import datetime
import sys
from pathlib import Path

# 確保測試可以導入 src 模塊
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    # allow importing models for typed fixtures without executing app logic
    from src.models import URLRecord
except Exception:  # pragma: no cover - keep fixture import safe before impl
    URLRecord = None  # type: ignore


@pytest.fixture
def sample_url_record():
    """Provide a minimal URLRecord sample for tests."""
    if URLRecord is None:
        pytest.skip("URLRecord not available yet")
    return URLRecord(
        id=123,
        title="Sample Title",
        url="https://example.com/post",
        published=datetime(2024, 1, 1, 0, 0, 0),
        result="relevant",
        confidence="high",
    )


@pytest.fixture
def tmp_output_dir(tmp_path, monkeypatch):
    """Create isolated raw/processed output dirs and expose via env vars."""
    root = tmp_path / "output"
    (root / "raw").mkdir(parents=True)
    (root / "processed").mkdir(parents=True)
    monkeypatch.setenv("OUTPUT_RAW_DIR", str(root / "raw"))
    monkeypatch.setenv("OUTPUT_PROCESSED_DIR", str(root / "processed"))
    return root


@pytest.fixture
def fake_llm_response():
    return "{\n  \"project\": \"Example\",\n  \"summary\": \"Hello\"\n}"

