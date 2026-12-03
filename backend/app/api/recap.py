"""振り返り（テーマ累積）のAPI（仕様書6.1.3）。

テーマ一覧は目標配下、テーマの詳細・改名・統合はテーマ単位のパスに置く。
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.constants.enums import GoalCategory
from app.database import get_db
from app.models.goal import Goal
from app.schemas.recap import (
    RecapThemeDetailRead,
    RecapThemeEntryRead,
    RecapThemeMerge,
    RecapThemeRename,
    RecapThemeSummaryRead,
)
from app.services import goal_service, quiz_service, recap_generation_service, recap_service

router = APIRouter(tags=["recap"])


def _detail(session: Session, theme) -> RecapThemeDetailRead:
    goal = session.get(Goal, theme.goal_id)
    return RecapThemeDetailRead(
        id=theme.id,
        goal_id=theme.goal_id,
        name=theme.name,
        body=theme.body,
        updated_at=theme.updated_at,
        entries=[
            RecapThemeEntryRead(source_kind=e.source_kind, record_date=e.record_date, text=e.text)
            for e in recap_service.theme_entries(session, theme)
        ],
        quiz_question_count=quiz_service.count_questions_for_theme(session, theme.id),
        can_generate_quiz=goal.category == GoalCategory.EXAM,
    )


@router.get("/goals/{goal_id}/recap-themes", response_model=list[RecapThemeSummaryRead])
def list_recap_themes(goal_id: int, session: Session = Depends(get_db)):
    goal = goal_service.get_goal(session, goal_id)
    themes = recap_service.list_themes(session, goal)
    quiz_counts = quiz_service.count_questions_by_theme(session, [t.id for t in themes])
    return [
        RecapThemeSummaryRead(
            id=t.id,
            name=t.name,
            entry_count=t.entry_count,
            updated_at=t.updated_at,
            quiz_question_count=quiz_counts.get(t.id, 0),
        )
        for t in themes
    ]


@router.get("/recap-themes/{theme_id}", response_model=RecapThemeDetailRead)
def get_recap_theme(theme_id: int, session: Session = Depends(get_db)):
    theme = recap_service.get_theme(session, theme_id)
    return _detail(session, theme)


@router.patch("/recap-themes/{theme_id}", response_model=RecapThemeDetailRead)
def rename_recap_theme(
    theme_id: int, payload: RecapThemeRename, session: Session = Depends(get_db)
):
    theme = recap_service.get_theme(session, theme_id)
    recap_service.rename_theme(session, theme, payload.name)
    # 改名で内容の対応関係が変わるため、既存のクイズは作り直す対象とする（開発Todo
    # 復習クイズ v1.0 §0 U3。goal削除等と同じCASCADEではなく改名はtheme_id不変のため
    # ここで明示的に削除する）。
    quiz_service.delete_questions_for_theme(session, theme.id, only_unanswered=False)
    session.commit()
    return _detail(session, theme)


@router.post("/recap-themes/{theme_id}/merge", response_model=RecapThemeDetailRead)
def merge_recap_theme(theme_id: int, payload: RecapThemeMerge, session: Session = Depends(get_db)):
    source = recap_service.get_theme(session, theme_id)
    target = recap_service.get_theme(session, payload.target_theme_id)
    # sourceのクイズはmerge_themesのsession.delete(source)に伴うDB側CASCADEで削除される。
    # targetは行自体が残るため、ここで明示的に削除する（開発Todo 復習クイズ v1.0 §0 U3）。
    quiz_service.delete_questions_for_theme(session, target.id, only_unanswered=False)
    merged = recap_service.merge_themes(session, source, target)
    session.commit()
    return _detail(session, merged)


@router.post("/recap-themes/{theme_id}/rebuild", response_model=RecapThemeDetailRead)
def rebuild_recap_theme(theme_id: int, session: Session = Depends(get_db)):
    theme = recap_service.get_theme(session, theme_id)
    goal = session.get(Goal, theme.goal_id)
    recap_generation_service.rebuild_theme(session, goal, theme)
    # 本文が作り直されるため、既存のクイズは古い内容のまま出題し続けないよう削除する
    # （開発Todo 復習クイズ v1.0 §0 U3）。
    quiz_service.delete_questions_for_theme(session, theme.id, only_unanswered=False)
    session.commit()
    return _detail(session, theme)
