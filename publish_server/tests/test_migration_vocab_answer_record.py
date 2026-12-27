"""`published_vocab_deck`への`weak_accuracy_percent`・`mastery_streak`列追加（開発Todo_
Web版問題集・ガント充実_v1.0 単位B）の、既存データに対する安全性を検証する
（CODING_RULES.md「DBマイグレーションのテスト」）。

既存テーブルへの列追加のため、空DBへの`upgrade head`だけでは検出できない不具合
（`server_default`の指定漏れによるNOT NULL制約違反等）を防ぐ目的で、既存行がある状態での
適用を直接検証する。

テーブルの削除・新設のみ（`published_quiz_question`の削除、`published_vocab_answer_record`
の新設）は、CODING_RULES.md「DBマイグレーションのテスト」の判断の目安により対象外
（コピー元データが存在しないため）。
"""

import os
from pathlib import Path

from alembic.config import Config

from alembic import command
from tests.migration_helpers import (
    ALEMBIC_INI_PATH,
    PUBLISH_SERVER_DIR,
    preserve_logging_state,
    sqlite_connection,
)

_PREVIOUS_REVISION = "c47a9e21d8f3"


def _build_config() -> Config:
    config = Config(str(ALEMBIC_INI_PATH))
    config.set_main_option("script_location", str(PUBLISH_SERVER_DIR / "alembic"))
    return config


def test_vocab_answer_record_migration_preserves_existing_vocab_deck_rows(tmp_path):
    db_path: Path = tmp_path / "pre_existing_vocab_deck.db"
    original_url = os.environ.get("PUBLISH_DATABASE_URL")
    os.environ["PUBLISH_DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"
    try:
        config = _build_config()
        with preserve_logging_state():
            command.upgrade(config, _PREVIOUS_REVISION)

        with sqlite_connection(db_path) as connection:
            connection.execute(
                "INSERT INTO publish_account "
                "(id, username, password_hash, failed_login_count, locked_until, "
                "created_at, updated_at) VALUES "
                "(1, 'existing-user', 'hash', 0, NULL, '2026-01-01T00:00:00', "
                "'2026-01-01T00:00:00')"
            )
            connection.execute(
                "INSERT INTO published_vocab_deck "
                "(id, account_id, local_deck_id, deck_name, cards_json, published_at, "
                "updated_at) VALUES "
                "(1, 1, 1, '既存の単語帳', '[]', '2026-01-01T00:00:00', "
                "'2026-01-01T00:00:00')"
            )

        with preserve_logging_state():
            command.upgrade(config, "head")

        with sqlite_connection(db_path) as connection:
            row = connection.execute(
                "SELECT deck_name, weak_accuracy_percent, mastery_streak "
                "FROM published_vocab_deck WHERE id = 1"
            ).fetchone()

        assert row[0] == "既存の単語帳"
        assert row[1] == 70
        assert row[2] == 3
    finally:
        if original_url is None:
            os.environ.pop("PUBLISH_DATABASE_URL", None)
        else:
            os.environ["PUBLISH_DATABASE_URL"] = original_url
