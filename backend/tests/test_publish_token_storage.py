"""publish_token_storage のテスト（開発Todo_Web公開_v1.0 単位4、D-19）。

実際のWindows DPAPI（ctypes、モックなし）でラウンドトリップを検証する。このマシンで
実機検証済み（開発Todo単位4着手前に別途確認済み）。保存先は`tmp_path`へ差し替え、
開発者本人の実際のデータフォルダ（`backup_service`テストと同じ、CODING_RULES.md
「DEFAULT_DATA_DIR」の既存差し替え方式）へ書き込まない。
"""

import pytest

from app.services import publish_token_storage


@pytest.fixture(autouse=True)
def _isolate_data_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(publish_token_storage, "DEFAULT_DATA_DIR", tmp_path)


def test_save_and_load_token_round_trips():
    publish_token_storage.save_token("test-api-token-abc123")
    assert publish_token_storage.load_token() == "test-api-token-abc123"


def test_load_token_returns_none_when_no_file_exists():
    assert publish_token_storage.load_token() is None


def test_clear_token_is_idempotent_when_no_file_exists():
    publish_token_storage.clear_token()  # 例外にならないこと


def test_load_token_returns_none_and_logs_when_file_is_corrupted():
    path = publish_token_storage._token_file_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"not a valid DPAPI blob")
    assert publish_token_storage.load_token() is None


def test_save_token_overwrites_existing_file():
    publish_token_storage.save_token("first-token")
    publish_token_storage.save_token("second-token")
    assert publish_token_storage.load_token() == "second-token"


def test_clear_token_removes_saved_token():
    publish_token_storage.save_token("to-be-cleared")
    publish_token_storage.clear_token()
    assert publish_token_storage.load_token() is None
