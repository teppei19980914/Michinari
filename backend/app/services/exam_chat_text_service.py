"""資格試験の目標について、日次報告チャットで利用者が送った発言を「今日の復習」
（`quiz_generation_service`）・単語帳の登録提案（`vocab_term_suggestion_service`）の材料に
含めるための共通処理（仕様変更2026-12-03）。

対象は日次報告チャット（`AiPurpose.DAILY_FEEDBACK`・`DAILY_FEEDBACK_BRIEF`）の
`ChatRole.USER`の発言のみ。AIの返信・他用途の対話は対象外。`goal_id`がNULLの行は移行前の
レガシーメッセージ（Phase26）であり、どの目標宛てか判別不能なため対象外とする
（`daily_feedback_service`の対話履歴注入と同じ絞り込み方針）。
"""

import datetime as dt
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.constants.enums import AiPurpose, ChatRole
from app.models.record import ChatMessage, DailyRecord

_CHAT_PURPOSES = (AiPurpose.DAILY_FEEDBACK, AiPurpose.DAILY_FEEDBACK_BRIEF)


def collect_user_chat_texts(
    session: Session, goal_id: int, start: dt.date, end: dt.date
) -> dict[dt.date, str]:
    """期間内の、利用者が送った日次報告チャットの発言を日付ごとに連結して返す。

    1日分は`sequence`順に改行で連結する。発言が1件も無い日はキー自体を持たない
    （呼び出し側は`.get(date, "")`で空文字列として扱う）。
    """
    rows = session.execute(
        select(DailyRecord.record_date, ChatMessage.content)
        .join(ChatMessage, ChatMessage.daily_record_id == DailyRecord.id)
        .where(
            DailyRecord.record_date >= start,
            DailyRecord.record_date <= end,
            ChatMessage.goal_id == goal_id,
            ChatMessage.purpose.in_(_CHAT_PURPOSES),
            ChatMessage.role == ChatRole.USER,
        )
        .order_by(DailyRecord.record_date, ChatMessage.sequence)
    ).all()
    parts_by_date: dict[dt.date, list[str]] = defaultdict(list)
    for record_date, content in rows:
        stripped = content.strip()
        if stripped:
            parts_by_date[record_date].append(stripped)
    return {record_date: "\n".join(parts) for record_date, parts in parts_by_date.items()}
