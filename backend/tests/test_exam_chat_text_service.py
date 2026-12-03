"""日次報告チャットの材料化で使う共通収集関数のテスト（仕様変更2026-12-03）。"""

import datetime as dt

from app.services import exam_chat_text_service
from tests.diary_helpers import add_user_chat, make_exam_goal


def test_collect_user_chat_texts_joins_same_day_messages_in_order(seeded_session):
    goal = make_exam_goal(seeded_session)
    day = dt.date(2026, 11, 20)
    add_user_chat(seeded_session, goal, day, "TCPについて質問", sequence=1)
    add_user_chat(seeded_session, goal, day, "UDPとの違いも知りたい", sequence=2)

    result = exam_chat_text_service.collect_user_chat_texts(seeded_session, goal.id, day, day)

    assert result == {day: "TCPについて質問\nUDPとの違いも知りたい"}


def test_collect_user_chat_texts_excludes_whitespace_only_message(seeded_session):
    goal = make_exam_goal(seeded_session)
    day = dt.date(2026, 11, 20)
    add_user_chat(seeded_session, goal, day, "   ")

    result = exam_chat_text_service.collect_user_chat_texts(seeded_session, goal.id, day, day)

    assert result == {}


def test_collect_user_chat_texts_excludes_whitespace_only_among_other_messages(seeded_session):
    goal = make_exam_goal(seeded_session)
    day = dt.date(2026, 11, 20)
    add_user_chat(seeded_session, goal, day, "TCPについて質問", sequence=1)
    add_user_chat(seeded_session, goal, day, "   ", sequence=2)

    result = exam_chat_text_service.collect_user_chat_texts(seeded_session, goal.id, day, day)

    assert result == {day: "TCPについて質問"}


def test_collect_user_chat_texts_returns_empty_dict_when_no_messages(seeded_session):
    goal = make_exam_goal(seeded_session)
    day = dt.date(2026, 11, 20)

    result = exam_chat_text_service.collect_user_chat_texts(seeded_session, goal.id, day, day)

    assert result == {}
