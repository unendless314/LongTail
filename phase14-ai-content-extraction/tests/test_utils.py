"""
Tests for utils module
檔名淨化、安全寫檔、Markdown 驗證、檔案資訊
"""

import os
import io
import tempfile
from pathlib import Path

# 將 src 加入路徑
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

import pytest

from utils import (
    sanitize_filename,
    create_filename,
    ensure_directory,
    safe_write_file,
    get_safe_output_path,
    validate_markdown_content,
    extract_file_info,
)


def test_sanitize_filename_and_create_filename():
    # 不允許字元替換與空白處理
    title = '  Inva:l*id / Name?  '
    sanitized = sanitize_filename(title)
    assert sanitized == 'Inva_l_id_Name'

    # 保留字
    assert sanitize_filename('CON').startswith('_')

    # 長度限制
    long_title = 'a' * 400
    assert len(sanitize_filename(long_title)) <= 150

    # create_filename 格式
    fname = create_filename(7, 'My Title')
    assert fname.startswith('007_My_Title') and fname.endswith('.md')


def test_safe_write_file_and_extract_file_info(monkeypatch):
    with tempfile.TemporaryDirectory() as tmpdir:
        p = Path(tmpdir) / 'x' / 'file.md'
        ok = safe_write_file(p, 'hello')
        assert ok is True and p.exists()

        info = extract_file_info(p)
        assert info['exists'] is True and info['size_bytes'] > 0

        # 失敗分支：mock open 失敗（patch builtins.open）
        def bad_open(file, mode='r', encoding=None):
            raise IOError('nope')

        import builtins
        monkeypatch.setattr(builtins, 'open', bad_open)
        p2 = Path(tmpdir) / 'bad' / 'file.md'
        ok2 = safe_write_file(p2, 'data')
        assert ok2 is False


def test_get_safe_output_path_long_path_shortening():
    with tempfile.TemporaryDirectory() as tmpdir:
        # 建立較長的基底路徑來觸發長度限制 (>260)
        segment = 'a' * 200
        base = Path(tmpdir) / segment / segment
        base.mkdir(parents=True, exist_ok=True)

        long_title = 'T' * 300
        result = get_safe_output_path(str(base), 1, long_title)

        # 驗證使用截斷後的 50 字標題
        short_title = long_title[:50]
        expected = base / create_filename(1, short_title)
        assert result == expected


def test_validate_markdown_content():
    valid = (
        "---\nsummary: \"s\"\nkeywords: [\"a\"]\nrelated_topics: [\"b\"]\n---\n\n# H\n\n" + "x" * 120
    )
    ok, msg = validate_markdown_content(valid, min_length=100)
    assert ok is True

    no_yaml = "# H\ncontent"
    ok, msg = validate_markdown_content(no_yaml)
    assert ok is False and 'frontmatter' in msg.lower()

    too_short = (
        "---\nsummary: \"s\"\nkeywords: [\"a\"]\nrelated_topics: [\"b\"]\n---\n\n# H\n\nshort"
    )
    ok, msg = validate_markdown_content(too_short, min_length=100)
    assert ok is False and 'too short' in msg.lower()
