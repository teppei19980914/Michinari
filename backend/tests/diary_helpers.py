"""資格試験の目標・日記を作るテスト用ヘルパー（複数のテストモジュールで共有する）。"""

import datetime as dt

from app.constants.enums import AiPurpose, ChatRole, GoalCategory, GoalStatus
from app.models.goal import Goal
from app.models.record import ChatMessage
from app.services import record_service_common, record_service_exam
from app.services.record_service_exam import DiaryEntryItem


def make_exam_goal(session, name: str = "資格目標", status: GoalStatus = GoalStatus.ACTIVE) -> Goal:
    goal = Goal(
        name=name,
        category=GoalCategory.EXAM,
        start_date=dt.date(2026, 1, 1),
        status=status,
    )
    session.add(goal)
    session.flush()
    return goal


def diary_item(goal_id: int, diary_body: str = "", diary_learned: str = "") -> DiaryEntryItem:
    return DiaryEntryItem(goal_id=goal_id, diary_body=diary_body, diary_learned=diary_learned)


def finalize_diary(
    session, goal: Goal, day: dt.date, *, diary_body: str = "", diary_learned: str = ""
) -> None:
    item = diary_item(goal.id, diary_body, diary_learned)
    record_service_exam.finalize_record(session, day, [], [item], day)


def finalize_without_diary(session, day: dt.date) -> None:
    """日記なしで報告だけ確定する（ひとこと記録モード、R-にあたる既存の確定経路）。

    日次報告チャットでの発言はあるが日記は空、という日を作るテスト用（仕様変更
    2026-12-03、日記が空でもチャットがあれば今日の復習・単語帳提案の材料に含める）。
    """
    record_service_exam.finalize_record(session, day, [], [], day)


_UNSET = object()


def add_user_chat(
    session,
    goal: Goal,
    day: dt.date,
    content: str,
    *,
    sequence: int = 1,
    role: ChatRole = ChatRole.USER,
    purpose: AiPurpose = AiPurpose.DAILY_FEEDBACK,
    goal_id=_UNSET,
) -> ChatMessage:
    """指定日の日次報告チャットへ1件の発言を追加する（仕様変更2026-12-03のテスト用）。

    `goal_id`省略時は`goal.id`を使う。旧データ（goal_id=NULL）を模す場合は明示的に
    `goal_id=None`を渡す。
    """
    record = record_service_common.ensure_daily_record(session, day)
    message = ChatMessage(
        daily_record_id=record.id,
        goal_id=goal.id if goal_id is _UNSET else goal_id,
        purpose=purpose,
        role=role,
        content=content,
        sequence=sequence,
    )
    session.add(message)
    session.flush()
    return message
