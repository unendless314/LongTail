"""
Tests for ErrorLogger
測試錯誤日誌、分類、統計與清理
"""

import tempfile
from pathlib import Path

# 將 src 加入路徑
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from error_logger import ErrorLogger


def test_log_error_and_monthly_file_written():
    with tempfile.TemporaryDirectory() as tmpdir:
        logs_dir = Path(tmpdir) / "logs"
        el = ErrorLogger(logs_dir=str(logs_dir))

        el.log_error(url_id=1, error_type='API_TIMEOUT', url='https://ex', message='timeout')

        # 應存在本月錯誤檔案
        files = list(logs_dir.glob('*-errors.log'))
        assert len(files) == 1
        content = files[0].read_text(encoding='utf-8')
        assert 'API_TIMEOUT' in content and 'URL_ID:1' in content

        # 會話統計
        s = el.get_session_statistics()
        assert s['total_errors'] == 1
        assert s['error_types'].get('API_TIMEOUT') == 1


def test_unknown_error_type_normalized():
    with tempfile.TemporaryDirectory() as tmpdir:
        el = ErrorLogger(logs_dir=str(Path(tmpdir) / 'logs'))
        el.log_error(url_id=2, error_type='SOMETHING_NEW', url='https://ex', message='x')

        s = el.get_session_statistics()
        # 會被轉為 UNEXPECTED_ERROR
        assert s['error_types'].get('UNEXPECTED_ERROR') == 1


def test_monthly_and_overall_statistics_and_cleanup():
    with tempfile.TemporaryDirectory() as tmpdir:
        logs_dir = Path(tmpdir) / 'logs'
        el = ErrorLogger(logs_dir=str(logs_dir))

        # 記錄不同類型
        el.log_error(1, 'API_TIMEOUT', 'https://a', 'x')
        el.log_error(2, 'API_RATE_LIMIT', 'https://b', 'y')
        el.log_error(3, 'INVALID_RESPONSE', 'https://c', 'z')

        overall = el.get_overall_statistics()
        assert overall['total_errors'] == 3
        assert overall['error_types']['API_TIMEOUT'] == 1

        # 生成舊檔並清理
        old_file = logs_dir / '2000-01-errors.log'
        logs_dir.mkdir(parents=True, exist_ok=True)
        old_file.write_text('old', encoding='utf-8')

        assert old_file.exists()
        el.cleanup_old_logs(keep_months=12)
        # 舊檔案應被刪除
        assert not old_file.exists()

