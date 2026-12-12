"""Web公開機能・ローカル側のオーケストレーション（開発Todo_Web公開_v1.0 単位4）。

公開対象の一覧・公開・公開停止、および目標の完了・中断・物理削除に連動した
自動公開停止を担う（D-27、このセッションでの利用者確認結果）。

**自動公開停止のネットワーク障害耐性**: 目標の完了・中断・物理削除という中核操作は、
publish_serverに到達できない場合でも失敗させない。`recap_generation_service.run_all`
（`backend/app/services/recap_generation_service.py`）と同じ「1件の失敗で全体を
止めない」慣用句（`except Exception: ログ; continue`）を使う。既知の制約として、
自動停止時にpublish_serverへ到達できない場合はリモート側データが残存しうる
（孤立データ。再接続後に利用者が手動で選び直せば解消する。専用の再試行キューは
本単位では作らない）。
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, replace
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.constants.app_setting_keys import PUBLISH_HTTP_TIMEOUT_SECONDS, PUBLISH_SERVER_URL
from app.constants.enums import GoalCategory, GoalStatus, PublishTargetType, PublishUnpublishReason
from app.models.base import utcnow
from app.models.publish import PublishTarget, PublishUnpublishHistory
from app.services import (
    goal_service,
    publish_answer_import_service,
    publish_answer_sync_service,
    publish_client_service,
    publish_snapshot_builder,
    publish_token_storage,
    publish_url_validation,
    setting_reader,
    settings_service,
    vocab_service,
)
from app.services.exceptions import NotFoundError
from app.services.publish_answer_import_service import ImportResult
from app.services.publish_exceptions import PublishNotConnectedError, PublishTargetNotEligibleError

_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class PublishConnection:
    server_url: str
    api_token: str


@dataclass(frozen=True)
class PublishTargetView:
    """`GET /publish/targets`の1行分（開発Todo 単位4、公開対象選択画面）。"""

    target_type: PublishTargetType
    local_id: int
    goal_id: int
    label: str
    is_published: bool
    is_stale: bool
    last_published_at: datetime | None
    #: 直前の「同期」（`sync_all_published`）でこの対象の処理に失敗したか（都度算出では
    #: ないため唯一の例外：同期直後の1回の応答にのみ載せる一時的な表示用フラグ）。
    last_sync_error: bool = False


@dataclass(frozen=True)
class PublishHistoryView:
    target_type: PublishTargetType
    local_id: int
    goal_name: str
    target_label: str
    reason: PublishUnpublishReason
    changed_at: datetime


def _load_connection(session: Session) -> PublishConnection | None:
    server_url = setting_reader.get_str(session, PUBLISH_SERVER_URL)
    api_token = publish_token_storage.load_token()
    if not server_url or not api_token:
        return None
    return PublishConnection(server_url=server_url, api_token=api_token)


def _require_connection(session: Session) -> PublishConnection:
    connection = _load_connection(session)
    if connection is None:
        raise PublishNotConnectedError()
    return connection


def _resolve_timeout_seconds(session: Session) -> int:
    """publish_serverへのHTTP呼び出し1回あたりのタイムアウト秒数（`app_setting`、
    `PUBLISH_HTTP_TIMEOUT_SECONDS`のdocstring参照）。呼び出し箇所ごとに都度解決する
    （CLAUDE.md DRYの原則、`setting_reader.get_int`の呼び出しを集約）。
    """
    return setting_reader.get_int(session, PUBLISH_HTTP_TIMEOUT_SECONDS)


def build_target_snapshot(session: Session, target_type: PublishTargetType, local_id: int) -> dict:
    """1対象分の送信本文を組み立てる（GANTTはそのまま、VOCABは単語帳＋由来の問題を
    まとめて1つの辞書にする。保存・差分判定もこの単位で行う、CLAUDE.md DRYの原則）。
    """
    if target_type == PublishTargetType.GANTT:
        return publish_snapshot_builder.build_gantt_snapshot(session, local_id)
    return {
        "vocab": publish_snapshot_builder.build_vocab_snapshot(session, local_id),
        "quiz": publish_snapshot_builder.build_quiz_snapshot(session, local_id),
    }


def _ensure_target_eligible(session: Session, goal_id: int) -> None:
    """公開機能はEXAM（資格試験）のACTIVE（進行中）目標に限定する（D-04改訂）。"""
    goal = goal_service.get_goal(session, goal_id)
    if goal.category != GoalCategory.EXAM or goal.status != GoalStatus.ACTIVE:
        raise PublishTargetNotEligibleError(goal_id)


def _get_target_row(
    session: Session, target_type: PublishTargetType, local_id: int
) -> PublishTarget | None:
    return session.execute(
        select(PublishTarget).where(
            PublishTarget.target_type == target_type, PublishTarget.local_id == local_id
        )
    ).scalar_one_or_none()


def _find_enabled_targets_by_goal(session: Session, goal_id: int) -> list[PublishTarget]:
    return list(
        session.execute(
            select(PublishTarget).where(
                PublishTarget.goal_id == goal_id, PublishTarget.enabled.is_(True)
            )
        ).scalars()
    )


def list_publish_targets(session: Session) -> list[PublishTargetView]:
    """公開対象の候補を全件返す（GANTT・VOCABとも、進行中の資格試験目標のみ）。

    公開機能はEXAM（資格試験）目標に限定し、仕事目標・読書目標は候補にすら含めない
    （D-04改訂。仕事目標の社外秘情報を誤って公開対象にしないための絞り込みであり、
    D-27改訂で一時停止も自動公開停止の対象に加えたこととあわせ、ACTIVE以外の目標の
    公開対象が候補一覧に残り続けることもない）。

    「未反映の変更あり」は保存禁止（CLAUDE.md）のため都度算出する：今組み立てた
    スナップショットと、最後に実際送信した内容（`publish_target.
    last_published_snapshot_json`）を文字列比較するだけで判定する。
    """
    views: list[PublishTargetView] = []
    goals = [
        goal
        for goal in goal_service.list_goals(session)
        if goal.category == GoalCategory.EXAM and goal.status == GoalStatus.ACTIVE
    ]
    for goal in goals:
        views.append(_build_view(session, PublishTargetType.GANTT, goal.id, goal.id, goal.name))
    for goal in goals:
        for deck in vocab_service.list_decks_for_goal(session, goal.id):
            views.append(
                _build_view(session, PublishTargetType.VOCAB, deck.id, goal.id, deck.name)
            )
    return views


def _build_view(
    session: Session,
    target_type: PublishTargetType,
    local_id: int,
    goal_id: int,
    label: str,
) -> PublishTargetView:
    row = _get_target_row(session, target_type, local_id)
    current_json = publish_snapshot_builder.canonical_json(
        build_target_snapshot(session, target_type, local_id)
    )
    is_published = row is not None and row.enabled
    is_stale = is_published and row.last_published_snapshot_json != current_json
    return PublishTargetView(
        target_type=target_type,
        local_id=local_id,
        goal_id=goal_id,
        label=label,
        is_published=is_published,
        is_stale=is_stale,
        last_published_at=row.last_published_at if row else None,
    )


def has_published_targets_for_goal(session: Session, goal_id: int) -> bool:
    """`DeleteGoalModal`の警告文切替専用（この目標に有効な公開対象があるか）。"""
    return len(_find_enabled_targets_by_goal(session, goal_id)) > 0


def has_published_target_for_vocab_deck(session: Session, deck_id: int) -> bool:
    """単語帳デッキ削除確認の警告文切替専用（このデッキが有効な公開対象か）。"""
    row = _get_target_row(session, PublishTargetType.VOCAB, deck_id)
    return row is not None and row.enabled


def delete_vocab_deck_target_silently(session: Session, deck_id: int) -> None:
    """単語帳デッキ単体の削除（目標自体は削除しない）に連動する後処理。

    `publish_target.local_id`（deck_id）にはFK制約を付けていない（GANTT/VOCABで参照先の
    テーブルが異なるため）。そのため目標の物理削除時のON DELETE CASCADEには乗らず、
    デッキ単体の削除経路（`DELETE /vocab-decks/{deck_id}`）ではこの関数で明示的に
    対象行を削除する必要がある。D-27と同じ「物理削除は履歴を残さない」方針（ローカルの
    元データ自体が削除され復元できないため）。
    """
    row = _get_target_row(session, PublishTargetType.VOCAB, deck_id)
    if row is None:
        return
    was_enabled = row.enabled
    session.delete(row)
    session.flush()
    if not was_enabled:
        return
    connection = _load_connection(session)
    if connection is None:
        return
    _try_delete_target_remote(
        connection,
        PublishTargetType.VOCAB,
        deck_id,
        timeout_seconds=_resolve_timeout_seconds(session),
        context="削除された単語帳デッキの公開データ",
    )


def _upload_target(
    connection: PublishConnection,
    target_type: PublishTargetType,
    local_id: int,
    payload: dict,
    timeout_seconds: int,
) -> None:
    if target_type == PublishTargetType.GANTT:
        publish_client_service.upload_gantt(
            connection.server_url, connection.api_token, local_id, payload, timeout_seconds
        )
    else:
        publish_client_service.upload_vocab(
            connection.server_url,
            connection.api_token,
            local_id,
            payload["vocab"],
            timeout_seconds,
        )
        publish_client_service.upload_quiz(
            connection.server_url,
            connection.api_token,
            local_id,
            payload["quiz"],
            timeout_seconds,
        )


def _delete_target_remote(
    connection: PublishConnection,
    target_type: PublishTargetType,
    local_id: int,
    timeout_seconds: int,
) -> None:
    if target_type == PublishTargetType.GANTT:
        publish_client_service.delete_gantt(
            connection.server_url, connection.api_token, local_id, timeout_seconds
        )
    else:
        # VOCABの削除はpublish_server側でそのデッキ由来の問題もCASCADEで削除する
        # （単位2、`publish_server/app/api/publish.py`のDELETE /publish/vocab）。
        publish_client_service.delete_vocab(
            connection.server_url, connection.api_token, local_id, timeout_seconds
        )


def _try_delete_target_remote(
    connection: PublishConnection,
    target_type: PublishTargetType,
    local_id: int,
    *,
    timeout_seconds: int,
    context: str,
) -> None:
    """リモート削除をbest-effortで試みる（1件の失敗で呼び出し元の操作自体を止めないため、
    例外を握りつぶしてログするだけに留める。モジュールdocstring参照）。
    """
    try:
        _delete_target_remote(connection, target_type, local_id, timeout_seconds)
    except Exception:  # noqa: BLE001 - 呼び出し元の操作自体を止めないため意図的に握りつぶす
        _logger.exception(
            "%sのリモート削除に失敗しました: target_type=%s local_id=%s",
            context,
            target_type,
            local_id,
        )


def publish_targets(
    session: Session, selections: list[tuple[PublishTargetType, int]]
) -> list[PublishTargetView]:
    """選択された対象を公開する（複数選択可）。いずれかの失敗で以降を中断する
    （利用者の明示操作のため、成否をそのまま伝える。既にアップロード済みの対象は
    upsertのためやり直しても害はない）。

    公開機能はEXAM（資格試験）のACTIVE（進行中）目標に限定する（D-04改訂）。候補一覧
    （`list_publish_targets`）はこの条件で既に絞り込んでいるが、このAPIを直接呼ばれた
    場合にも同じ制約を適用する（境界での検証）。
    """
    connection = _require_connection(session)
    timeout_seconds = _resolve_timeout_seconds(session)
    for target_type, local_id in selections:
        if target_type == PublishTargetType.GANTT:
            goal_id = local_id
        else:
            goal_id = vocab_service.get_deck(session, local_id).goal_id
        _ensure_target_eligible(session, goal_id)
        payload = build_target_snapshot(session, target_type, local_id)
        _upload_target(connection, target_type, local_id, payload, timeout_seconds)
        row = _get_target_row(session, target_type, local_id)
        if row is None:
            row = PublishTarget(target_type=target_type, local_id=local_id, goal_id=goal_id)
            session.add(row)
        row.enabled = True
        row.last_published_at = utcnow()
        row.last_published_snapshot_json = publish_snapshot_builder.canonical_json(payload)
    session.flush()
    return list_publish_targets(session)


def _record_history(
    session: Session, target: PublishTarget, reason: PublishUnpublishReason
) -> None:
    goal_name = ""
    try:
        goal_name = goal_service.get_goal(session, target.goal_id).name
    except NotFoundError:  # pragma: no cover - goal_idはFK制約(CASCADE)のため実際には必ず存在する
        pass
    target_label = ""
    if target.target_type == PublishTargetType.VOCAB:
        try:
            target_label = vocab_service.get_deck(session, target.local_id).name
        except NotFoundError:
            pass
    session.add(
        PublishUnpublishHistory(
            target_type=target.target_type,
            local_id=target.local_id,
            goal_id=target.goal_id,
            goal_name=goal_name,
            target_label=target_label,
            reason=reason,
            changed_at=utcnow(),
        )
    )


def _clear_target(target: PublishTarget) -> None:
    target.enabled = False
    target.last_published_at = None
    target.last_published_snapshot_json = None


def unpublish_target(session: Session, target_type: PublishTargetType, local_id: int) -> None:
    """利用者の明示操作による公開停止。リモート削除に失敗した場合は例外を伝播し、
    ローカル状態は変更しない（成否をそのまま伝える）。
    """
    row = _get_target_row(session, target_type, local_id)
    if row is None or not row.enabled:
        raise NotFoundError("PublishTarget", f"{target_type}:{local_id}")
    connection = _require_connection(session)
    _delete_target_remote(connection, target_type, local_id, _resolve_timeout_seconds(session))
    _record_history(session, row, PublishUnpublishReason.MANUAL_UNPUBLISH)
    _clear_target(row)
    session.flush()


def unpublish_goal_targets_best_effort(
    session: Session, goal_id: int, reason: PublishUnpublishReason
) -> None:
    """目標の完了・中断に連動した自動公開停止（D-27）。ネットワーク障害で目標操作
    自体を失敗させない（モジュールdocstring参照）。
    """
    targets = _find_enabled_targets_by_goal(session, goal_id)
    if not targets:
        return
    connection = _load_connection(session)
    timeout_seconds = _resolve_timeout_seconds(session)
    for target in targets:
        _record_history(session, target, reason)
        if connection is not None:
            _try_delete_target_remote(
                connection,
                target.target_type,
                target.local_id,
                timeout_seconds=timeout_seconds,
                context=f"公開停止（reason={reason}）",
            )
        _clear_target(target)
    session.flush()


def find_enabled_targets_for_goal(
    session: Session, goal_id: int
) -> list[tuple[PublishTargetType, int]]:
    """`delete_goal`実行前に呼ぶ（物理削除後はpublish_targetもCASCADEで消えるため、
    プレーンな値のタプルで保持する）。D-27：物理削除は履歴を残さない。
    """
    return [(t.target_type, t.local_id) for t in _find_enabled_targets_by_goal(session, goal_id)]


def delete_remote_targets_silently(
    session: Session, targets: list[tuple[PublishTargetType, int]]
) -> None:
    """`delete_goal`実行・コミット後に呼ぶ。履歴は残さず、リモート削除だけ試みる
    （目標の削除自体を止めないため1件ずつ握りつぶす）。
    """
    if not targets:
        return
    connection = _load_connection(session)
    if connection is None:
        return
    timeout_seconds = _resolve_timeout_seconds(session)
    for target_type, local_id in targets:
        _try_delete_target_remote(
            connection,
            target_type,
            local_id,
            timeout_seconds=timeout_seconds,
            context="削除された目標の公開データ",
        )


def import_remote_answers(session: Session) -> ImportResult:
    """「Web回答を取り込む」ボタン専用（開発Todo_Web公開_v1.0 単位5）。全VOCAB対象を
    まとめて1回で取り込む（デッキ単位にしない理由は`publish_answer_import_service`・
    publish_server側`list_account_answer_records`のdocstring参照）。接続自体が無い場合は
    例外を伝播する。
    """
    connection = _require_connection(session)
    return publish_answer_import_service.import_remote_answers(
        session, connection.server_url, connection.api_token, _resolve_timeout_seconds(session)
    )


def list_history(session: Session) -> list[PublishHistoryView]:
    rows = session.execute(
        select(PublishUnpublishHistory).order_by(PublishUnpublishHistory.changed_at.desc())
    ).scalars()
    return [
        PublishHistoryView(
            target_type=row.target_type,
            local_id=row.local_id,
            goal_name=row.goal_name,
            target_label=row.target_label,
            reason=row.reason,
            changed_at=row.changed_at,
        )
        for row in rows
    ]


def connect_with_new_account(
    session: Session, server_url: str, username: str, password: str
) -> None:
    """新規アカウントを作成して接続する（D-16：Web公開アカウントは1人1つ）。"""
    publish_url_validation.validate_server_url(server_url)
    publish_client_service.create_account(
        server_url, username, password, _resolve_timeout_seconds(session)
    )
    _login_and_store(session, server_url, username, password)


def connect_with_existing_account(
    session: Session, server_url: str, username: str, password: str
) -> None:
    """既存アカウントでログインして接続する（再接続・別PCからの接続）。"""
    publish_url_validation.validate_server_url(server_url)
    _login_and_store(session, server_url, username, password)


def _login_and_store(session: Session, server_url: str, username: str, password: str) -> None:
    timeout_seconds = _resolve_timeout_seconds(session)
    login_result = publish_client_service.login(server_url, username, password, timeout_seconds)
    api_token = publish_client_service.issue_api_token(server_url, login_result, timeout_seconds)
    publish_token_storage.save_token(api_token)
    settings_service.set_publish_connection_state(
        session, server_url=server_url, username=username, connected=True
    )
    session.flush()


def disconnect(session: Session) -> None:
    """切断する。サーバ側のトークン失効は行わない（モジュールdocstring・
    `publish_client_service`のdocstring参照：パスワードを保存しないため
    再ログイン無しにセッションを得られず、UIの複雑化を避けるため）。
    """
    publish_token_storage.clear_token()
    settings_service.set_publish_connection_state(
        session,
        server_url=setting_reader.get_str(session, PUBLISH_SERVER_URL),
        username="",
        connected=False,
    )
    session.flush()


def _sync_one_target(
    session: Session, connection: PublishConnection, target: PublishTarget
) -> None:
    """1対象分の同期：内容が`STALE`なら再アップロードし、VOCABなら未アップロードの
    解答実績も送る（ローカル解答実績のWeb同期、単位4拡張）。
    """
    timeout_seconds = _resolve_timeout_seconds(session)
    payload = build_target_snapshot(session, target.target_type, target.local_id)
    current_json = publish_snapshot_builder.canonical_json(payload)
    if current_json != target.last_published_snapshot_json:
        _upload_target(connection, target.target_type, target.local_id, payload, timeout_seconds)
        target.last_published_at = utcnow()
        target.last_published_snapshot_json = current_json
    if target.target_type == PublishTargetType.VOCAB:
        publish_answer_sync_service.sync_pending_answers(
            session,
            connection.server_url,
            connection.api_token,
            target.local_id,
            timeout_seconds,
        )


def sync_all_published(session: Session) -> list[PublishTargetView]:
    """「同期」ボタン専用：選択UIを介さず、現在`enabled=True`の全対象を一括で同期する。
    1対象の失敗で他を止めない（`run_all`と同じ慣用句。利用者の明示操作だが、複数対象を
    一度に扱うため全対象を失敗させるのは不適切）。接続自体が無い場合は例外を伝播する。
    """
    connection = _require_connection(session)
    targets = list(
        session.execute(select(PublishTarget).where(PublishTarget.enabled.is_(True))).scalars()
    )
    error_keys: set[tuple[PublishTargetType, int]] = set()
    for target in targets:
        try:
            _sync_one_target(session, connection, target)
        except Exception:  # noqa: BLE001 - 1件の失敗で他の対象の同期を止めないため意図的に握りつぶす
            _logger.exception(
                "同期に失敗しました: target_type=%s local_id=%s",
                target.target_type,
                target.local_id,
            )
            error_keys.add((target.target_type, target.local_id))
    session.flush()
    views = list_publish_targets(session)
    if not error_keys:
        return views
    return [
        replace(view, last_sync_error=True)
        if (view.target_type, view.local_id) in error_keys
        else view
        for view in views
    ]
