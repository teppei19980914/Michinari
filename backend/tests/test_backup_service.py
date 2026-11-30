"""backup_service のテスト（仕様書6.12 SC-12、実装フェーズ分割計画書Phase10）。

pytestが使う実際のDBファイル（tests/_test.db、conftest.py）を書き換えるとテスト全体が
壊れるため、database_path をtmp_path配下のスタブDBへ差し替えて検証する
（BACKUP_DIRも同様にtmp_path配下へ差し替える）。
"""

import json
import sqlite3
from pathlib import Path

import pytest

from app.models.base import Base
from app.services import backup_service, publish_token_storage
from app.services.exceptions import ValidationError


def _make_sqlite_db(path, *, extra_tables=True):
    connection = sqlite3.connect(path)
    try:
        if extra_tables:
            connection.execute("CREATE TABLE goal (id INTEGER PRIMARY KEY, name TEXT)")
            connection.execute("CREATE TABLE material (id INTEGER PRIMARY KEY)")
            connection.execute("CREATE TABLE app_setting (id INTEGER PRIMARY KEY)")
            connection.execute("INSERT INTO goal (id, name) VALUES (1, 'マーカー')")
        else:
            connection.execute("CREATE TABLE unrelated (id INTEGER PRIMARY KEY)")
        connection.commit()
    finally:
        connection.close()
    return path


class _NoopConnection:
    """_NoopEngine.connect() が返すスタブ接続（WALチェックポイント呼び出しを無害化する）。"""

    def __enter__(self) -> "_NoopConnection":
        return self

    def __exit__(self, *exc_info: object) -> None:
        return None

    def exec_driver_sql(self, sql: str) -> None:
        pass


class _NoopDialect:
    name = "sqlite"


class _NoopEngine:
    """テスト用スタブ。backup_service.engine.dispose() が本物のSQLAlchemyエンジン
    （pytestが使う共有DBに紐づく）へ波及しないようにする。dispose()呼び出し自体は
    仕様（SQLiteファイルコピー前に接続を解放する）の一部として検証したいが、
    対象を本物のengineにすると、テスト間で共有される接続プールへ影響し、
    Windows環境でテストDBファイルのロック解放に失敗することがあるため分離する。
    checkpoint_and_dispose（database.py）がdialect.name・connect()も参照するため、
    実際のEngineと同じ最小限のインターフェースをここでも提供する。"""

    def __init__(self) -> None:
        self.disposed = False
        self.dialect = _NoopDialect()

    def connect(self) -> _NoopConnection:
        return _NoopConnection()

    def dispose(self) -> None:
        self.disposed = True


@pytest.fixture
def stub_db(tmp_path, monkeypatch):
    db_path = tmp_path / "michinari.db"
    _make_sqlite_db(db_path)
    monkeypatch.setattr(backup_service, "database_path", lambda: db_path)
    monkeypatch.setattr(backup_service, "BACKUP_DIR", tmp_path / "backups")
    monkeypatch.setattr(backup_service, "engine", _NoopEngine())
    return db_path


def test_create_backup_creates_a_copy(seeded_session, stub_db):
    info = backup_service.create_backup(seeded_session)

    backups = backup_service.list_backups()
    assert len(backups) == 1
    assert backups[0].id == info.id
    assert backups[0].size_bytes == stub_db.stat().st_size


def test_create_backup_prunes_beyond_retention_count(seeded_session, stub_db, monkeypatch):
    from app.services import setting_reader

    monkeypatch.setattr(setting_reader, "get_int", lambda session, key: 2)

    import time

    for _ in range(4):
        backup_service.create_backup(seeded_session)
        time.sleep(1.1)  # ファイル名のタイムスタンプ（秒精度）を確実にずらすため

    backups = backup_service.list_backups()
    assert len(backups) == 2


def test_list_backups_orders_newest_first(seeded_session, stub_db):
    import time

    first = backup_service.create_backup(seeded_session)
    time.sleep(1.1)
    second = backup_service.create_backup(seeded_session)

    backups = backup_service.list_backups()
    assert [b.id for b in backups] == [second.id, first.id]


def test_restore_backup_overwrites_current_database(seeded_session, stub_db, monkeypatch):
    original = backup_service.create_backup(seeded_session)

    # DBを書き換えてから復元し、バックアップ時点の内容へ戻ることを確認する。
    connection = sqlite3.connect(stub_db)
    connection.execute("UPDATE goal SET name = '書き換え後' WHERE id = 1")
    connection.commit()
    connection.close()

    backup_service.restore_backup(original.id)

    connection = sqlite3.connect(stub_db)
    name = connection.execute("SELECT name FROM goal WHERE id = 1").fetchone()[0]
    connection.close()
    assert name == "マーカー"
    # 復元前の安全退避コピーが残っている。
    assert any("pre_restore" in p.name for p in (backup_service.BACKUP_DIR).glob("*.db"))


def test_restore_missing_backup_raises_not_found(stub_db):
    from app.services.exceptions import NotFoundError

    with pytest.raises(NotFoundError):
        backup_service.restore_backup("backup_20000101_000000")


def test_list_backups_returns_empty_list_when_backup_dir_missing(stub_db):
    assert backup_service.list_backups() == []


def test_list_backups_ignores_files_not_matching_naming_pattern(seeded_session, stub_db):
    backup_service.create_backup(seeded_session)
    (backup_service.BACKUP_DIR / "backup_not_a_timestamp.db").write_bytes(b"junk")

    backups = backup_service.list_backups()

    assert len(backups) == 1


def test_restore_backup_with_malformed_id_raises_not_found(stub_db):
    from app.services.exceptions import NotFoundError

    with pytest.raises(NotFoundError):
        backup_service.restore_backup("not-a-valid-backup-id")


def test_database_path_resolves_from_configured_database_url(monkeypatch):
    """database_path自体（モックしていない実装）がsqlite:///URLを正しくパースすることを検証する
    （他のテストはdatabase_pathをスタブへ差し替えるため、実装そのものはここでのみ検証する）。"""
    from app.config import Settings

    monkeypatch.setattr(
        backup_service,
        "get_settings",
        lambda: Settings(database_url="sqlite:///C:/tmp/michinari_test.db"),
    )

    assert backup_service.database_path() == Path("C:/tmp/michinari_test.db")


def test_database_path_rejects_non_sqlite_url(monkeypatch):
    from app.config import Settings
    from app.services.exceptions import ValidationError

    monkeypatch.setattr(
        backup_service,
        "get_settings",
        lambda: Settings(database_url="postgresql://localhost/michinari"),
    )

    with pytest.raises(ValidationError):
        backup_service.database_path()


# --- export_all_data / import_all_data（全データのエクスポート/インポート、
# 実装フェーズ分割計画書Phase10完了条件「JSON出力をインポートして復元できる」） ---


@pytest.fixture
def full_schema_db(tmp_path, monkeypatch):
    """goal/material/app_setting 等の3表だけの stub_db では
    export_all_data/import_all_data が対象とする Base.metadata の全テーブルを
    網羅できない（存在しないテーブルへのSELECTでエラーになる）ため、
    実際のモデル定義から全テーブルを構築したDBを使う。"""
    from sqlalchemy import create_engine

    db_path = tmp_path / "michinari_full.db"
    temp_engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=temp_engine)
    temp_engine.dispose()

    monkeypatch.setattr(backup_service, "database_path", lambda: db_path)
    monkeypatch.setattr(backup_service, "BACKUP_DIR", tmp_path / "backups")
    monkeypatch.setattr(backup_service, "engine", _NoopEngine())
    return db_path


def _insert_minimal_goal(db_path, *, id_=1, name="マーカー"):
    connection = sqlite3.connect(db_path)
    try:
        connection.execute(
            "INSERT INTO goal (id, name, start_date, status, category, "
            "created_at, updated_at) VALUES (?, ?, '2026-01-01', 'DRAFT', 'EXAM', "
            "'2026-01-01T00:00:00', '2026-01-01T00:00:00')",
            (id_, name),
        )
        connection.commit()
    finally:
        connection.close()


def test_export_all_data_includes_schema_version_and_table_rows(full_schema_db):
    _insert_minimal_goal(full_schema_db)

    data = backup_service.export_all_data()

    assert data["schema_version"] == backup_service.DATA_SCHEMA_VERSION
    assert "exported_at" in data
    assert data["tables"]["goal"] == [
        {
            "id": 1,
            "category": "EXAM",
            "name": "マーカー",
            "start_date": "2026-01-01",
            "status": "DRAFT",
            "memo": None,
            "activated_at": None,
            "closed_at": None,
            "archived_at": None,
            "resumed_at": None,
            "created_at": "2026-01-01T00:00:00",
            "updated_at": "2026-01-01T00:00:00",
        }
    ]
    # 空テーブルも（0件のリストとして）キーが含まれる。
    assert data["tables"]["material"] == []
    # S10で追加した goal_consultation_log も、他の新規テーブルと同様に
    # コード変更無しで対象に入ることを確認する（開発Todo v1.1 V6・B-08）。
    assert data["tables"]["goal_consultation_log"] == []
    # S11で追加した goal_consultation_conversation も同様（開発Todo v1.2 W6）。
    assert data["tables"]["goal_consultation_conversation"] == []
    # 復習クイズ（quiz_question・quiz_answer_log）も同様（開発Todo_復習クイズ_v1.0）。
    assert data["tables"]["quiz_question"] == []
    assert data["tables"]["quiz_answer_log"] == []
    # Web公開機能（publish_target・publish_unpublish_history）も同様（開発Todo_Web公開_v1.0
    # 単位4。APIトークンはこの2テーブルに含まれない＝DBではなくDPAPI暗号化した別ファイルで
    # 保管するため、バックアップ対象に秘密情報が混入しないことの裏付けでもある）。
    assert data["tables"]["publish_target"] == []
    assert data["tables"]["publish_unpublish_history"] == []


def test_export_all_data_never_includes_the_publish_api_token(
    full_schema_db, monkeypatch, tmp_path
):
    """公開APIトークンはDBではなくDPAPI暗号化した別ファイルに保管するため（D-19）、
    バックアップ・エクスポートの対象に秘密情報として混入しないことを明示的に検証する
    （指示必須の観点）。
    """
    monkeypatch.setattr(publish_token_storage, "DEFAULT_DATA_DIR", tmp_path)
    publish_token_storage.save_token("super-secret-publish-token")
    _insert_minimal_goal(full_schema_db)

    data = backup_service.export_all_data()

    assert "super-secret-publish-token" not in json.dumps(data)


def test_export_all_data_round_trips_goal_consultation_log_rows(full_schema_db):
    _insert_minimal_goal(full_schema_db)
    connection = sqlite3.connect(full_schema_db)
    try:
        connection.execute(
            "INSERT INTO goal_consultation_conversation (id, goal_id, title, created_at) "
            "VALUES (1, 1, '', '2026-01-10T00:00:00')"
        )
        connection.execute(
            "INSERT INTO goal_consultation_log "
            "(id, goal_id, conversation_id, question, answer_status, answer_body, "
            "cited_dates, cited_weeks, created_at) VALUES "
            "(1, 1, 1, '質問', 'ANSWERED', '回答', '2026-01-10', '', '2026-01-10T00:00:00')"
        )
        connection.commit()
    finally:
        connection.close()

    data = backup_service.export_all_data()

    assert data["tables"]["goal_consultation_conversation"] == [
        {"id": 1, "goal_id": 1, "title": "", "created_at": "2026-01-10T00:00:00"}
    ]
    assert data["tables"]["goal_consultation_log"] == [
        {
            "id": 1,
            "goal_id": 1,
            "conversation_id": 1,
            "question": "質問",
            "answer_status": "ANSWERED",
            "answer_body": "回答",
            "cited_dates": "2026-01-10",
            "cited_weeks": "",
            "created_at": "2026-01-10T00:00:00",
        }
    ]


def test_export_all_data_round_trips_attachment_rows(full_schema_db):
    """添付ファイル（開発Todo_添付ファイル機能_v1.0）はextracted_textがTEXT型のみで
    構成されるため、BLOB非使用でJSON化（sqlite3.Row→dict→JSON）が成立することを確認する。
    """
    _insert_minimal_goal(full_schema_db)
    connection = sqlite3.connect(full_schema_db)
    try:
        connection.execute(
            "INSERT INTO daily_record (id, record_date, created_at) "
            "VALUES (1, '2026-01-10', '2026-01-10T00:00:00')"
        )
        connection.execute(
            "INSERT INTO attachment (id, file_name, extracted_text, char_count, created_at) "
            "VALUES (1, 'exam.pdf', '過去問の本文', 6, '2026-01-10T00:00:00')"
        )
        connection.execute(
            "INSERT INTO chat_message (id, daily_record_id, goal_id, purpose, role, content, "
            "sequence, created_at) VALUES "
            "(1, 1, 1, 'DAILY_FEEDBACK', 'ASSISTANT', '回答', 1, '2026-01-10T00:00:00')"
        )
        connection.execute(
            "INSERT INTO chat_message_attachment (id, chat_message_id, attachment_id) "
            "VALUES (1, 1, 1)"
        )
        connection.commit()
    finally:
        connection.close()

    data = backup_service.export_all_data()

    assert data["tables"]["attachment"] == [
        {
            "id": 1,
            "file_name": "exam.pdf",
            "extracted_text": "過去問の本文",
            "char_count": 6,
            "created_at": "2026-01-10T00:00:00",
        }
    ]
    assert data["tables"]["chat_message_attachment"] == [
        {"id": 1, "chat_message_id": 1, "attachment_id": 1}
    ]

    backup_service.import_all_data(data)
    restored = backup_service.export_all_data()
    assert restored["tables"]["attachment"] == data["tables"]["attachment"]


def test_import_all_data_round_trips_rows(full_schema_db):
    _insert_minimal_goal(full_schema_db, name="インポート前")
    data = backup_service.export_all_data()
    data["tables"]["goal"][0]["name"] = "インポート後"

    backup_service.import_all_data(data)

    connection = sqlite3.connect(full_schema_db)
    name = connection.execute("SELECT name FROM goal WHERE id = 1").fetchone()[0]
    connection.close()
    assert name == "インポート後"


def test_import_all_data_replaces_existing_rows_rather_than_appending(full_schema_db):
    _insert_minimal_goal(full_schema_db, id_=1, name="既存データ")
    data = backup_service.export_all_data()
    data["tables"]["goal"] = [
        {
            "id": 2,
            "category": "EXAM",
            "name": "新データ",
            "start_date": "2026-02-01",
            "status": "DRAFT",
            "memo": None,
            "activated_at": None,
            "closed_at": None,
            "created_at": "2026-02-01T00:00:00",
            "updated_at": "2026-02-01T00:00:00",
        }
    ]

    backup_service.import_all_data(data)

    connection = sqlite3.connect(full_schema_db)
    rows = connection.execute("SELECT id, name FROM goal").fetchall()
    connection.close()
    assert rows == [(2, "新データ")]


def test_import_all_data_creates_safety_backup(full_schema_db):
    _insert_minimal_goal(full_schema_db)
    data = backup_service.export_all_data()

    backup_service.import_all_data(data)

    assert any("pre_import" in p.name for p in backup_service.BACKUP_DIR.glob("*.db"))


def test_import_all_data_rejects_missing_tables_key(full_schema_db):
    with pytest.raises(ValidationError):
        backup_service.import_all_data({"schema_version": "0.0"})


def test_import_accepts_previous_schema_version_1_1(full_schema_db):
    """1.1で書き出したバックアップは取り込める（追加された列・テーブルは既定値で補われる）。"""
    _insert_minimal_goal(full_schema_db)
    data = backup_service.export_all_data()
    data["schema_version"] = "1.1"
    data["tables"].pop("goal_status_history", None)
    data["tables"].pop("goal_consultation_log", None)
    data["tables"].pop("goal_consultation_conversation", None)
    for row in data["tables"]["goal"]:
        row.pop("resumed_at", None)

    backup_service.import_all_data(data)

    restored = backup_service.export_all_data()
    assert restored["tables"]["goal"][0]["name"] == "マーカー"
    assert restored["tables"]["goal_status_history"] == []
    assert restored["tables"]["goal_consultation_log"] == []
    assert restored["tables"]["goal_consultation_conversation"] == []


def test_import_accepts_previous_schema_version_1_2(full_schema_db):
    """1.2で書き出したバックアップは取り込める（S10で追加したgoal_consultation_logが
    無いだけで、形式自体は互換のため。開発Todo v1.1 V6・B-08）。"""
    _insert_minimal_goal(full_schema_db)
    data = backup_service.export_all_data()
    data["schema_version"] = "1.2"
    data["tables"].pop("goal_consultation_log", None)
    data["tables"].pop("goal_consultation_conversation", None)

    backup_service.import_all_data(data)

    restored = backup_service.export_all_data()
    assert restored["tables"]["goal"][0]["name"] == "マーカー"
    assert restored["tables"]["goal_consultation_log"] == []
    assert restored["tables"]["goal_consultation_conversation"] == []


def test_import_accepts_previous_schema_version_1_3(full_schema_db):
    """1.3で書き出したバックアップは取り込める（S11で追加したgoal_consultation_conversation・
    goal_consultation_log.conversation_idが無いだけで、形式自体は互換のため。1.3時点の
    goal_consultation_logの行は会話の概念を持たないため、インポート後は両テーブルとも空に
    戻る（conversation_id無しの行のバックフィルはこのインポート経路の対象外、開発Todo v1.2
    §7別件。Alembicマイグレーション13d2faa51317側では既存データのバックフィルを別途検証済み）。
    """
    _insert_minimal_goal(full_schema_db)
    data = backup_service.export_all_data()
    data["schema_version"] = "1.3"
    data["tables"].pop("goal_consultation_conversation", None)

    backup_service.import_all_data(data)

    restored = backup_service.export_all_data()
    assert restored["tables"]["goal"][0]["name"] == "マーカー"
    assert restored["tables"]["goal_consultation_log"] == []
    assert restored["tables"]["goal_consultation_conversation"] == []


def test_import_accepts_previous_schema_version_1_4(full_schema_db):
    """1.4で書き出したバックアップは取り込める（添付ファイル機能で追加したattachment等
    3テーブルが無いだけで、形式自体は互換のため。インポート後は3テーブルとも空に戻る
    （開発Todo_添付ファイル機能_v1.0、登録済み添付ファイルの取り込みは対象外）。
    """
    _insert_minimal_goal(full_schema_db)
    data = backup_service.export_all_data()
    data["schema_version"] = "1.4"
    data["tables"].pop("attachment", None)
    data["tables"].pop("chat_message_attachment", None)
    data["tables"].pop("goal_consultation_log_attachment", None)

    backup_service.import_all_data(data)

    restored = backup_service.export_all_data()
    assert restored["tables"]["goal"][0]["name"] == "マーカー"
    assert restored["tables"]["attachment"] == []


def test_import_all_data_rejects_schema_version_mismatch(full_schema_db):
    data = backup_service.export_all_data()
    data["schema_version"] = "9.9"

    with pytest.raises(ValidationError):
        backup_service.import_all_data(data)


def test_import_all_data_rejects_missing_required_tables(full_schema_db):
    with pytest.raises(ValidationError):
        backup_service.import_all_data(
            {"schema_version": backup_service.DATA_SCHEMA_VERSION, "tables": {"unrelated": []}}
        )


def test_import_all_data_rolls_back_on_failure_partway_through(full_schema_db):
    """挿入中に失敗した場合、ロールバックしてDBを触る前の状態に戻す
    （全削除→全再構築の途中で失敗しても中途半端な状態を残さないため）。"""
    _insert_minimal_goal(full_schema_db, name="ロールバック確認用")
    data = backup_service.export_all_data()
    # goalテーブルのNOT NULL列（status等）を欠いた不正な行を混入させ、INSERT時に失敗させる。
    data["tables"]["goal"] = [{"id": 1, "name": "不正データ"}]

    with pytest.raises(sqlite3.Error):
        backup_service.import_all_data(data)

    connection = sqlite3.connect(full_schema_db)
    name = connection.execute("SELECT name FROM goal WHERE id = 1").fetchone()[0]
    connection.close()
    assert name == "ロールバック確認用"
