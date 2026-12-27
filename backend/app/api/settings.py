"""アプリ設定・プロンプトテンプレートのAPI（データ構造編6.2、仕様書6.11、
実装フェーズ分割計画書Phase7）。
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.constants.enums import AiPurpose
from app.database import get_db
from app.models.setting import PromptTemplate
from app.schemas.setting import (
    AiConnectionSettingsRead,
    AppSettingsRead,
    AppSettingsUpdate,
    DashboardLayoutSettingsRead,
    DesktopSettingsRead,
    DisplaySettingsRead,
    LogSettingsRead,
    MilestoneThresholdSettingsRead,
    OnThisDaySettingsRead,
    PromptDegradationSettingsRead,
    PromptTemplateRead,
    PromptTemplateUpdate,
    PublishConnectionSettingsRead,
    QuickRecordSettingsRead,
    VocabMasterySettingsRead,
    VocabSituationLimitsSettingsRead,
)
from app.services import settings_service
from app.services.exceptions import NotFoundError

router = APIRouter(tags=["settings"])


def _serialize_settings(settings: settings_service.AppSettings) -> AppSettingsRead:
    return AppSettingsRead(
        ai_connection=AiConnectionSettingsRead(**vars(settings.ai_connection)),
        prompt_degradation=PromptDegradationSettingsRead(**vars(settings.prompt_degradation)),
        display=DisplaySettingsRead(**vars(settings.display)),
        desktop=DesktopSettingsRead(**vars(settings.desktop)),
        log=LogSettingsRead(**vars(settings.log)),
        milestone_threshold=MilestoneThresholdSettingsRead(**vars(settings.milestone_threshold)),
        on_this_day=OnThisDaySettingsRead(**vars(settings.on_this_day)),
        quick_record=QuickRecordSettingsRead(**vars(settings.quick_record)),
        vocab_mastery=VocabMasterySettingsRead(**vars(settings.vocab_mastery)),
        vocab_situation_limits=VocabSituationLimitsSettingsRead(
            **vars(settings.vocab_situation_limits)
        ),
        publish_connection=PublishConnectionSettingsRead(**vars(settings.publish_connection)),
        dashboard_layout=DashboardLayoutSettingsRead(**vars(settings.dashboard_layout)),
    )


def _serialize_prompt_template(template: PromptTemplate) -> PromptTemplateRead:
    return PromptTemplateRead(
        purpose=AiPurpose(template.purpose),
        body=template.body,
        is_customized=template.is_customized,
    )


def _resolve_purpose(purpose: str) -> AiPurpose:
    try:
        return AiPurpose(purpose)
    except ValueError as exc:
        raise NotFoundError("PromptTemplate", purpose) from exc


@router.get("/settings", response_model=AppSettingsRead)
def get_settings(session: Session = Depends(get_db)) -> AppSettingsRead:
    return _serialize_settings(settings_service.get_app_settings(session))


@router.patch("/settings", response_model=AppSettingsRead)
def update_settings(
    payload: AppSettingsUpdate, session: Session = Depends(get_db)
) -> AppSettingsRead:
    groups = payload.model_dump(exclude_unset=True)
    updated = settings_service.update_app_settings(
        session,
        ai_connection=groups.get("ai_connection"),
        prompt_degradation=groups.get("prompt_degradation"),
        display=groups.get("display"),
        desktop=groups.get("desktop"),
        log=groups.get("log"),
        milestone_threshold=groups.get("milestone_threshold"),
        on_this_day=groups.get("on_this_day"),
        quick_record=groups.get("quick_record"),
        vocab_mastery=groups.get("vocab_mastery"),
        vocab_situation_limits=groups.get("vocab_situation_limits"),
        publish_connection=groups.get("publish_connection"),
        dashboard_layout=groups.get("dashboard_layout"),
    )
    session.commit()
    return _serialize_settings(updated)


@router.get("/prompt-templates", response_model=list[PromptTemplateRead])
def list_prompt_templates(session: Session = Depends(get_db)) -> list[PromptTemplateRead]:
    return [_serialize_prompt_template(t) for t in settings_service.list_prompt_templates(session)]


@router.patch("/prompt-templates/{purpose}", response_model=PromptTemplateRead)
def update_prompt_template(
    purpose: str, payload: PromptTemplateUpdate, session: Session = Depends(get_db)
) -> PromptTemplateRead:
    template = settings_service.update_prompt_template(
        session, _resolve_purpose(purpose), payload.body
    )
    session.commit()
    return _serialize_prompt_template(template)


@router.post("/prompt-templates/{purpose}/reset", response_model=PromptTemplateRead)
def reset_prompt_template(purpose: str, session: Session = Depends(get_db)) -> PromptTemplateRead:
    template = settings_service.reset_prompt_template(session, _resolve_purpose(purpose))
    session.commit()
    return _serialize_prompt_template(template)
