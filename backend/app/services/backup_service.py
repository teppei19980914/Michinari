"""データ管理（バックアップ・全データのエクスポート/インポート、
設計書データ構造編6.2「設定・データ管理」、仕様書6.12 SC-12、実装フェーズ分割計画書Phase10）。

「全データのエクスポート／インポート」は、データ構造編7章のナレッジエクスポート専用JSON
スキーマとは別に、全テーブルを汎用的にJSON化する形式で実現する（実装フェーズ分割計画書
Phase10完了条件「JSON出力をインポートして復元できる」）。テーブル定義（`Base.metadata`）
から動的に全テーブル・全行を読み書きするため、テーブル追加時にもこのモジュールの改修は
不要（CLAUDE.md DRYの原則）。

一方、バックアップ（`create_backup`/`restore_backup`）は仕様書6.12「データベースファイルの
複製を作成」の通り、SQLiteファイルそのものを複製する方式のまま据え置く（エクスポート/
インポートとは別の完了条件・別の操作であり、混同しない）。
"""

import datetime as dt
import re
import shutil
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import BACKUP_DIR, get_settings
from app.constants.app_setting_keys import BACKUP_RETENTION_COUNT
from app.database import checkpoint_and_dispose, engine
from app.models.base import Base
from app.services import setting_reader
from app.services.exceptions import NotFoundError, ValidationError

#: バックアップファイル名の形式（作成日時の古い順ソート・IDとの往復に使う）。
_BACKUP_NAME_PATTERN = re.compile(r"^backup_(\d{8}_\d{6})\.db$")

#: 全データエクスポートJSONのスキーマ版数（データ構造編9章D-04と同じ方針：固定文字列とし、
#: インポート時に不一致なら拒否する。ナレッジエクスポート（export_service_common.SCHEMA_VERSION）
#: とは別用途のため別定数とする）。
#: 1.1: goal.resource_ratio廃止・goal_slot_allocation等の新設に伴うテーブル構成の変更。
#: 1.2: goal.resumed_at（再開日）と goal_status_history（状態遷移履歴、開発Todo 1-6）の追加。
#: 1.3: goal_consultation_log（目標相談チャットの履歴、S10開発Todo v1.1 V6）の追加。
#: 1.4: goal_consultation_conversation（会話単位、S11開発Todo v1.2 W6）の追加と、
#:      goal_consultation_log.conversation_id（NOT NULL）の追加。1.3以前の書き出しは
#:      goal_consultation_logに行があってもconversation_id列を持たないため、
#:      インポート時はgoal_consultation_conversation・goal_consultation_logとも空に戻る
#:      （1.3以前の相談履歴の取り込みは対象外、開発Todo v1.2 §7別件）。
#: 1.5: attachment・chat_message_attachment・goal_consultation_log_attachment
#:      （添付ファイル機能、開発Todo_添付ファイル機能_v1.0）の追加。1.4以前の書き出しは
#:      これら3テーブルを持たないため、インポート時は空に戻る（登録済み添付ファイルの
#:      取り込みは対象外）。
#: 1.6: goal_milestone_achievement（節目のお祝い、開発Todo_節目のお祝い_v1.0）の追加。
#:      1.5以前の書き出しはこのテーブルを持たないため、インポート時は空に戻る
#:      （節目の履行履歴の取り込みは対象外。再度到達を判定した時点で新たに記録される）。
#: 1.7: quiz_question・quiz_answer_log（復習クイズ、開発Todo_復習クイズ_v1.0）の追加。
#:      1.6以前の書き出しはこれら2テーブルを持たないため、インポート時は空に戻る
#:      （未出題のクイズ・解答履歴の取り込みは対象外。起動時バッチまたは手動操作で
#:      改めて生成される）。
#: 1.8: daily_record_mood（ひとこと記録モードの気分スタンプ、開発Todo「ひとこと記録」
#:      v1.0）の追加。1.7以前の書き出しはこのテーブルを持たないため、インポート時は
#:      空に戻る（気分の履行履歴の取り込みは対象外。匿名化・ナレッジエクスポートの
#:      対象外のため元々失われても実害は小さい）。
#: 1.9: vocab_deck・vocab_card・vocab_answer_log（単語帳、開発Todo_単語帳_v1.0
#:      要件A）の追加。1.8以前の書き出しはこれら3テーブルを持たないため、インポート時は
#:      空に戻る（単語帳・解答履歴の取り込みは対象外。利用者が単語帳機能で改めて
#:      登録・解答する）。単語帳はナレッジエクスポートの対象外（開発Todo §0 U5）のため
#:      元々このエクスポートとは別経路であり影響は小さい。
#: 1.10: goal_schedule・schedule_item・schedule_column・schedule_cell・
#:      schedule_item_history（スケジュール・ガントチャート機能、開発Todo_スケジュール・
#:      ガントチャート_v1.1 単位2）の追加。開発Todo本文は本機能の着手時点（1.1、
#:      2026-11-12）の実際の版数（1.2）を前提に「1.2から1.3へ上げる」と記しているが、
#:      その後に完了した他機能（単語帳等）により実際の版数は1.9まで進んでいた
#:      （設計書と現行コードの食い違い。版数を1つ上げ、直前の版の取り込みを受け付ける
#:      という意図自体は変わらないため、現在の実際の版数を起点に1.10へ上げる。
#:      15.1手順5「仕様に影響しない実装上の詳細」として処理）。1.9以前の書き出しは
#:      これら5テーブルを持たないため、インポート時は空に戻る（スケジュール・履歴の
#:      取り込みは対象外。利用者が改めて登録する）。
#: 1.11: schedule_revision_proposal・schedule_revision_proposal_item（AIによる
#:      スケジュール修正案、開発Todo_スケジュール・ガントチャート_v1.1 第13章、単位5）の
#:      追加。1.10以前の書き出しはこれら2テーブルを持たないため、インポート時は空に戻る
#:      （未判断・判断済みの修正案の取り込みは対象外。利用者が改めてAIに依頼する）。
#: 1.12: study_log_slot_time（資格試験の時間枠別内訳、開発Todo_資格目標スロット撤廃_v1.0）
#:      の削除と、goal.category=EXAMの既存goal_slot_allocation行の削除に伴う変更。
#:      1.11以前の書き出しはこれらを含むが、インポート時は`_ordered_table_names`
#:      （現行スキーマ由来）に存在しないテーブルは参照されず自然に無視され、
#:      goal_slot_allocationはテーブル自体が引き続き存在するためREADING分を含め
#:      そのまま復元される（EXAM分が書き出し時点の古いデータを含んでいた場合は
#:      それも復元されるが、資格目標は配分対象外のため実害は小さい）。
#: 1.13: resource_slot・resource_slot_weekday・goal_slot_allocation・reading_log_slot_time
#:      （時間スロット・リソース配分機構そのもの、開発Todo_読書目標スロット撤廃_v1.0）の
#:      削除。1.12以前の書き出しはこれらを含むが、`_ordered_table_names`に存在しない
#:      テーブルとして自然に無視される（スロット・配分・内訳の取り込みは対象外。
#:      利用者が改めてスロットを登録する必要はない。読書目標はスロット撤廃後も
#:      reading_log.minutes_spentへ直接入力する運用に変わるのみで、記録自体は失われない）。
DATA_SCHEMA_VERSION = "1.13"
#: インポートで受け付ける版数。旧い版の書き出しは、テーブルや列が無いだけで形式は互換のため
#: 受け入れる（欠けたテーブル・列は既定値で復元される。履歴は空になり、報告率の停止期間は
#: 計算されない／相談履歴は空になる）。
_IMPORTABLE_SCHEMA_VERSIONS = frozenset(
    {
        "1.1",
        "1.2",
        "1.3",
        "1.4",
        "1.5",
        "1.6",
        "1.7",
        "1.8",
        "1.9",
        "1.10",
        "1.11",
        "1.12",
        DATA_SCHEMA_VERSION,
    }
)


def database_path() -> Path:
    """DBファイルの実パスを解決する（app.main.upgrade_database_schemaのマイグレーション前
    安全退避コピーでも使うため公開関数とする。CLAUDE.md DRYの原則）。"""
    url = get_settings().database_url
    if not url.startswith("sqlite:///"):
        raise ValidationError("Backup is only supported for SQLite databases")
    return Path(url.removeprefix("sqlite:///"))


@dataclass(frozen=True)
class BackupInfo:
    id: str
    created_at: dt.datetime
    size_bytes: int


def _backup_path(backup_id: str) -> Path:
    match = _BACKUP_NAME_PATTERN.fullmatch(f"{backup_id}.db")
    if match is None:
        raise NotFoundError("Backup", backup_id)
    return BACKUP_DIR / f"{backup_id}.db"


def list_backups() -> list[BackupInfo]:
    """作成日時の新しい順に一覧を返す（データ構造編6.2 GET /data/backups）。"""
    if not BACKUP_DIR.exists():
        return []
    infos = []
    for path in BACKUP_DIR.glob("backup_*.db"):
        match = _BACKUP_NAME_PATTERN.fullmatch(path.name)
        if match is None:
            continue
        created_at = dt.datetime.strptime(match.group(1), "%Y%m%d_%H%M%S").replace(tzinfo=dt.UTC)
        infos.append(
            BackupInfo(id=path.stem, created_at=created_at, size_bytes=path.stat().st_size)
        )
    infos.sort(key=lambda info: info.created_at, reverse=True)
    return infos


def _prune_old_backups(retention_count: int) -> None:
    """retention_countを超える古いバックアップを削除する（データ構造編6.2「D-02」、既定5）。"""
    infos = list_backups()
    for info in infos[retention_count:]:
        _backup_path(info.id).unlink(missing_ok=True)


def create_backup(session: Session) -> BackupInfo:
    """データベースファイルの複製を作成する（仕様書6.12「バックアップ」）。"""
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = dt.datetime.now(dt.UTC).strftime("%Y%m%d_%H%M%S")
    backup_id = f"backup_{timestamp}"
    destination = BACKUP_DIR / f"{backup_id}.db"

    # SQLiteファイルのコピー前にWAL内容を本体へ統合し、接続を解放する（Windowsのファイル
    # ロック対策を兼ねる）。
    checkpoint_and_dispose(engine)
    shutil.copy2(database_path(), destination)

    retention_count = setting_reader.get_int(session, BACKUP_RETENTION_COUNT)
    _prune_old_backups(retention_count)

    return BackupInfo(
        id=backup_id, created_at=dt.datetime.now(dt.UTC), size_bytes=destination.stat().st_size
    )


def create_safety_copy(db_path: Path, suffix: str) -> None:
    """現在のDBを差し替える・変更する直前に、安全退避コピーを作成する（誤操作・不具合からの
    回復手段を残すため。restore_backup・import_all_data・app.main.upgrade_database_schema
    （起動時のAlembicマイグレーション適用前）で共用。CLAUDE.md DRYの原則）。"""
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = dt.datetime.now(dt.UTC).strftime("%Y%m%d_%H%M%S")
    shutil.copy2(db_path, BACKUP_DIR / f"backup_{timestamp}_{suffix}.db")


def restore_backup(backup_id: str) -> None:
    """バックアップから復元する（仕様書6.12「バックアップ一覧」の復元操作）。

    復元前に現在のDBの安全退避コピーを作成する（誤操作からの回復手段を残すため）。
    """
    source = _backup_path(backup_id)
    if not source.exists():
        raise NotFoundError("Backup", backup_id)

    checkpoint_and_dispose(engine)
    db_path = database_path()
    create_safety_copy(db_path, "pre_restore")

    shutil.copy2(source, db_path)


def _ordered_table_names() -> list[str]:
    """外部キー依存順（親→子）のテーブル名一覧を返す。INSERTはこの順、
    DELETEは逆順が安全（`Base.metadata.sorted_tables`はFK依存を解決した順序を返す）。
    Alembic自身が管理する`alembic_version`テーブルはBase.metadataに含まれないため、
    エクスポート/インポートの対象から自然に除外される（スキーマ移行状態には触れない）。
    """
    return [table.name for table in Base.metadata.sorted_tables]


def export_all_data() -> dict:
    """全データのエクスポート（仕様書6.12「エクスポート」、データ構造編6.2 GET /data/export）。

    SQLiteファイルを直接読み取り、テーブルごとの行をそのままJSON化する
    （SQLAlchemyの型変換を経由しないため、日付・真偽値等もSQLite上の生の格納表現
    のまま往復し、インポート時の型解釈の齟齬を避けられる）。
    """
    db_path = database_path()
    connection = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        tables = {
            table_name: [
                dict(row) for row in connection.execute(f"SELECT * FROM {table_name}").fetchall()
            ]
            for table_name in _ordered_table_names()
        }
    finally:
        connection.close()

    return {
        "schema_version": DATA_SCHEMA_VERSION,
        "exported_at": dt.datetime.now(dt.UTC).isoformat(),
        "tables": tables,
    }


def _validate_full_data_export(data: dict) -> None:
    """アップロードされたJSONが本アプリの全データエクスポート形式として妥当かを検証する
    （データ構造編9章D-04と同じ考え方：想定外の形式・版数を静かに受け入れない）。"""
    if not isinstance(data, dict) or "tables" not in data:
        raise ValidationError("Import file is not a valid export format")
    if data.get("schema_version") not in _IMPORTABLE_SCHEMA_VERSIONS:
        raise ValidationError(
            "Import file has an unsupported schema version "
            f"(supported: {', '.join(sorted(_IMPORTABLE_SCHEMA_VERSIONS))}, "
            f"received: {data.get('schema_version')})"
        )
    required_tables = {"goal", "material", "app_setting"}
    if not required_tables.issubset(data["tables"].keys()):
        raise ValidationError("Import file is not a Michinari database export")


def import_all_data(data: dict) -> None:
    """データのインポート（仕様書6.12「既存データの上書きを確認」。確認自体はフロントエンドの
    確認モーダルで行い、本関数は確認済みの実行のみを担う）。

    復元と同じく、実行前に現在のDBの安全退避コピーを作成する。全テーブルを削除してから
    エクスポートJSONの内容で再構築する（外部キー依存順を守った削除・挿入順序で行う）。
    """
    _validate_full_data_export(data)

    checkpoint_and_dispose(engine)
    db_path = database_path()
    create_safety_copy(db_path, "pre_import")

    table_names = _ordered_table_names()
    connection = sqlite3.connect(db_path)
    try:
        for table_name in reversed(table_names):
            connection.execute(f"DELETE FROM {table_name}")
        for table_name in table_names:
            rows = data["tables"].get(table_name) or []
            if not rows:
                continue
            columns = list(rows[0].keys())
            column_list = ", ".join(columns)
            placeholders = ", ".join("?" for _ in columns)
            connection.executemany(
                f"INSERT INTO {table_name} ({column_list}) VALUES ({placeholders})",
                [tuple(row[column] for column in columns) for row in rows],
            )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
