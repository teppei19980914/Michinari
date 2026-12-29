"""`published_vocab_deck`への`chunk_index`列追加（開発Todo_Web公開_v1.0 D-42）の、
既存データに対する安全性を検証する（CODING_RULES.md「DBマイグレーションのテスト」）。

既存テーブルへの列追加・一意制約の張り替えのため、空DBへの`upgrade head`だけでは
検出できない不具合（`server_default`の指定漏れによるNOT NULL制約違反、制約の
張り替え順序ミスによる既存行の一意性喪失等）を防ぐ目的で、既存行がある状態での
適用を直接検証する。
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

_PREVIOUS_REVISION = "56be53db002f"


def _build_config() -> Config:
    config = Config(str(ALEMBIC_INI_PATH))
    config.set_main_option("script_location", str(PUBLISH_SERVER_DIR / "alembic"))
    return config


def test_vocab_deck_chunk_index_migration_preserves_existing_vocab_deck_rows(tmp_path):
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
                "(id, account_id, local_deck_id, deck_name, cards_json, "
                "weak_accuracy_percent, mastery_streak, published_at, updated_at) "
                "VALUES "
                "(1, 1, 1, '既存の単語帳', '[]', 70, 3, '2026-01-01T00:00:00', "
                "'2026-01-01T00:00:00')"
            )

        with preserve_logging_state():
            command.upgrade(config, "head")

        with sqlite_connection(db_path) as connection:
            row = connection.execute(
                "SELECT deck_name, chunk_index FROM published_vocab_deck WHERE id = 1"
            ).fetchone()
            # 新しい一意制約(account_id, local_deck_id, chunk_index)の下でも
            # 既存行(chunk_index=0)と衝突せず2件目を追加できることを確認する。
            connection.execute(
                "INSERT INTO published_vocab_deck "
                "(id, account_id, local_deck_id, chunk_index, deck_name, cards_json, "
                "weak_accuracy_percent, mastery_streak, published_at, updated_at) "
                "VALUES "
                "(2, 1, 1, 1, '既存の単語帳', '[]', 70, 3, '2026-01-01T00:00:00', "
                "'2026-01-01T00:00:00')"
            )

        assert row[0] == "既存の単語帳"
        assert row[1] == 0
    finally:
        if original_url is None:
            os.environ.pop("PUBLISH_DATABASE_URL", None)
        else:
            os.environ["PUBLISH_DATABASE_URL"] = original_url
