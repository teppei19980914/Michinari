"""Web公開機能・ローカル側API（開発Todo_Web公開_v1.0 単位4）。

設定（接続先URL・アカウント作成/接続/切断）、公開対象の選択・確認・公開、公開停止、履歴。
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.constants.enums import PublishTargetType
from app.database import get_db
from app.schemas.publish import (
    PublishAccountCreateRequest,
    PublishGoalHasTargetsRead,
    PublishHistoryRead,
    PublishImportAnswersResult,
    PublishLoginRequest,
    PublishTargetRead,
    PublishTargetsPublishRequest,
)
from app.schemas.setting import PublishConnectionSettingsRead
from app.services import publish_local_service, settings_service

router = APIRouter(prefix="/publish", tags=["publish"])


def _serialize_target(view: publish_local_service.PublishTargetView) -> PublishTargetRead:
    return PublishTargetRead(
        target_type=view.target_type,
        local_id=view.local_id,
        goal_id=view.goal_id,
        label=view.label,
        is_work_goal=view.is_work_goal,
        is_published=view.is_published,
        is_stale=view.is_stale,
        last_published_at=view.last_published_at,
        last_sync_error=view.last_sync_error,
    )


def _serialize_history(view: publish_local_service.PublishHistoryView) -> PublishHistoryRead:
    return PublishHistoryRead(
        target_type=view.target_type,
        local_id=view.local_id,
        goal_name=view.goal_name,
        target_label=view.target_label,
        reason=view.reason,
        changed_at=view.changed_at,
    )


@router.get("/connection", response_model=PublishConnectionSettingsRead)
def get_connection(session: Session = Depends(get_db)) -> PublishConnectionSettingsRead:
    settings = settings_service.get_app_settings(session)
    return PublishConnectionSettingsRead(**vars(settings.publish_connection))


@router.post(
    "/connection/account",
    response_model=PublishConnectionSettingsRead,
    status_code=status.HTTP_201_CREATED,
)
def create_account(
    payload: PublishAccountCreateRequest, session: Session = Depends(get_db)
) -> PublishConnectionSettingsRead:
    publish_local_service.connect_with_new_account(
        session, payload.server_url, payload.username, payload.password
    )
    session.commit()
    settings = settings_service.get_app_settings(session)
    return PublishConnectionSettingsRead(**vars(settings.publish_connection))


@router.post("/connection/login", response_model=PublishConnectionSettingsRead)
def login(
    payload: PublishLoginRequest, session: Session = Depends(get_db)
) -> PublishConnectionSettingsRead:
    publish_local_service.connect_with_existing_account(
        session, payload.server_url, payload.username, payload.password
    )
    session.commit()
    settings = settings_service.get_app_settings(session)
    return PublishConnectionSettingsRead(**vars(settings.publish_connection))


@router.delete("/connection", status_code=status.HTTP_204_NO_CONTENT)
def disconnect(session: Session = Depends(get_db)) -> None:
    publish_local_service.disconnect(session)
    session.commit()


@router.get("/targets", response_model=list[PublishTargetRead])
def list_targets(session: Session = Depends(get_db)) -> list[PublishTargetRead]:
    return [_serialize_target(v) for v in publish_local_service.list_publish_targets(session)]


@router.get("/targets/for-goal/{goal_id}", response_model=PublishGoalHasTargetsRead)
def has_published_targets_for_goal(
    goal_id: int, session: Session = Depends(get_db)
) -> PublishGoalHasTargetsRead:
    return PublishGoalHasTargetsRead(
        has_published_targets=publish_local_service.has_published_targets_for_goal(session, goal_id)
    )


@router.get("/targets/for-deck/{deck_id}", response_model=PublishGoalHasTargetsRead)
def has_published_target_for_vocab_deck(
    deck_id: int, session: Session = Depends(get_db)
) -> PublishGoalHasTargetsRead:
    """単語帳デッキ削除確認の警告文切替専用（開発Todo_Web公開_v1.0 単位4拡張）。"""
    return PublishGoalHasTargetsRead(
        has_published_targets=publish_local_service.has_published_target_for_vocab_deck(
            session, deck_id
        )
    )


@router.post("/targets/publish", response_model=list[PublishTargetRead])
def publish_targets(
    payload: PublishTargetsPublishRequest, session: Session = Depends(get_db)
) -> list[PublishTargetRead]:
    selections = [(s.target_type, s.local_id) for s in payload.selections]
    views = publish_local_service.publish_targets(session, selections)
    session.commit()
    return [_serialize_target(v) for v in views]


@router.delete("/targets/{target_type}/{local_id}", status_code=status.HTTP_204_NO_CONTENT)
def unpublish_target(
    target_type: PublishTargetType, local_id: int, session: Session = Depends(get_db)
) -> None:
    publish_local_service.unpublish_target(session, target_type, local_id)
    session.commit()


@router.post("/sync", response_model=list[PublishTargetRead])
def sync_all_published(session: Session = Depends(get_db)) -> list[PublishTargetRead]:
    """現在公開中の全対象を一括で同期する（内容の再アップロード＋単語帳の解答実績送信、
    ローカル解答実績のWeb同期、単位4拡張）。
    """
    views = publish_local_service.sync_all_published(session)
    session.commit()
    return [_serialize_target(v) for v in views]


@router.post("/import-answers", response_model=PublishImportAnswersResult)
def import_remote_answers(session: Session = Depends(get_db)) -> PublishImportAnswersResult:
    """Web回答履歴のローカル取込（開発Todo_Web公開_v1.0 単位5、「Web回答を取り込む」ボタン）。"""
    result = publish_local_service.import_remote_answers(session)
    session.commit()
    return PublishImportAnswersResult(
        imported_count=result.imported_count, skipped_count=result.skipped_count
    )


@router.get("/history", response_model=list[PublishHistoryRead])
def list_history(session: Session = Depends(get_db)) -> list[PublishHistoryRead]:
    return [_serialize_history(v) for v in publish_local_service.list_history(session)]
