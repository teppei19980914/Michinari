"""Web公開機能・ローカル側（開発Todo_Web公開_v1.0 単位4）のテスト用ヘルパー。

`tests/schedule_helpers.py`の`make_goal`と同じ流儀：ORMへ直接insertしてサービス層の
副作用（例: EXAM目標作成時の単語帳自動生成）を避け、テストごとに必要な行だけを作る。
"""

import datetime as dt

from app.constants.enums import (
    GoalCategory,
    GoalStatus,
    ScheduleColumnType,
    ScheduleItemStatus,
    VocabCardType,
)
from app.models.goal import Goal
from app.models.quiz import QuizAnswerLog, QuizQuestion
from app.models.schedule import ScheduleCell, ScheduleColumn, ScheduleItem
from app.models.vocab import VocabCard, VocabDeck
from app.services import publish_url_validation

DEFAULT_PASSWORD = "correct-horse-battery-staple"


def mock_public_dns(monkeypatch) -> None:
    """接続テストで使う`_SERVER_URL`（RFC 2606の解決不能なテスト用ドメイン）を、実際の
    DNSへ問い合わせずに公開IPアドレスへ解決したことにする（`publish_url_validation.
    validate_server_url`がDNS解決するようになった単位6対応。`test_publish_local_service.py`・
    `test_api_publish.py`の両方から使う、dry-reviewerレビュー2026-12-02で重複指摘）。"""
    monkeypatch.setattr(
        publish_url_validation.socket,
        "getaddrinfo",
        lambda *a, **k: [(2, 1, 6, "", ("93.184.216.34", 0))],
    )


def make_goal(
    session,
    name: str = "目標A",
    *,
    category: GoalCategory = GoalCategory.EXAM,
    status: GoalStatus = GoalStatus.ACTIVE,
) -> Goal:
    goal = Goal(name=name, category=category, start_date=dt.date(2026, 1, 1), status=status)
    session.add(goal)
    session.flush()
    return goal


def make_schedule(session, goal: Goal) -> tuple[ScheduleItem, ScheduleColumn]:
    """最小構成のガント（1行・1列・1セル）を作る。"""
    item = ScheduleItem(
        goal_id=goal.id,
        title="第1章",
        description="重要",
        planned_start_date=dt.date(2026, 1, 1),
        planned_end_date=dt.date(2026, 1, 10),
        status=ScheduleItemStatus.NOT_STARTED,
        display_order=0,
    )
    column = ScheduleColumn(
        goal_id=goal.id, name="メモ", column_type=ScheduleColumnType.TEXT, display_order=0
    )
    session.add_all([item, column])
    session.flush()
    session.add(
        ScheduleCell(schedule_item_id=item.id, schedule_column_id=column.id, value="進捗良好")
    )
    session.flush()
    return item, column


def make_vocab_deck(session, goal: Goal, name: str = "英単語") -> VocabDeck:
    deck = VocabDeck(goal_id=goal.id, name=name)
    session.add(deck)
    session.flush()
    return deck


def make_vocab_card(
    session, deck: VocabDeck, term: str = "apple", meaning: str = "りんご"
) -> VocabCard:
    card = VocabCard(deck_id=deck.id, card_type=VocabCardType.TERM, term=term, meaning=meaning)
    session.add(card)
    session.flush()
    return card


def make_quiz_question(
    session,
    card: VocabCard,
    *,
    correct_choice_index: int = 0,
    theme_id: int | None = None,
    vocab_card_id: int | None = None,
) -> QuizQuestion:
    """既定は単語帳由来（`vocab_card_id`）。テーマ由来を作る場合は`theme_id`を指定し、
    `vocab_card_id=None`を明示する（D-03対象外データのテスト用）。
    """
    question = QuizQuestion(
        theme_id=theme_id,
        vocab_card_id=card.id if theme_id is None else vocab_card_id,
        question_text=f"{card.term}の意味は？",
        choice_1="りんご",
        choice_2="バナナ",
        choice_3="みかん",
        choice_4="ぶどう",
        correct_choice_index=correct_choice_index,
        explanation=f"{card.term}は{card.meaning}です。",
        citation_date=dt.date(2026, 1, 1) if theme_id is not None else None,
        next_due_date=dt.date(2026, 1, 1),
    )
    session.add(question)
    session.flush()
    return question


def make_answer_log(
    session, question: QuizQuestion, *, is_correct: bool = True, uploaded: bool = False
) -> QuizAnswerLog:
    log = QuizAnswerLog(
        vocab_card_id=question.vocab_card_id,
        question_id=question.id,
        is_correct=is_correct,
        answered_at=dt.datetime(2026, 1, 1, 9, 0, 0),
        uploaded_at=dt.datetime(2026, 1, 1, 9, 5, 0) if uploaded else None,
        client_answer_uuid="existing-uuid" if uploaded else None,
    )
    session.add(log)
    session.flush()
    return log
