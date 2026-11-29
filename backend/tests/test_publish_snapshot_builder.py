"""publish_snapshot_builder のテスト（開発Todo_Web公開_v1.0 単位4）。

D-03（単語帳由来の問題のみを公開）・対象外データ（日次報告等）が混ざらないことを
明示的に検証する（指示必須の観点）。
"""

import datetime as dt

from app.constants.enums import ScheduleItemStatus
from app.models.recap import RecapTheme
from app.models.setting import Holiday
from app.services import publish_snapshot_builder
from tests.publish_local_helpers import (
    make_goal,
    make_quiz_question,
    make_schedule,
    make_vocab_card,
    make_vocab_deck,
)


def test_build_gantt_snapshot_contains_items_columns_cells_and_holidays(seeded_session):
    goal = make_goal(seeded_session, name="資格A")
    make_schedule(seeded_session, goal)

    payload = publish_snapshot_builder.build_gantt_snapshot(seeded_session, goal.id)

    assert payload["goal_name"] == "資格A"
    assert len(payload["items"]) == 1
    assert payload["items"][0]["title"] == "第1章"
    assert len(payload["columns"]) == 1
    assert payload["cells"] == [{"local_item_id": 1, "local_column_id": 1, "value": "進捗良好"}]
    assert payload["holidays"] == []  # 期間内に祝日データを登録していないため


def test_build_gantt_snapshot_includes_holidays_within_actual_date_range(seeded_session):
    """実績日（actual_start_date/actual_end_date）も祝日検索の範囲に含まれることを検証する。"""
    goal = make_goal(seeded_session, name="資格C")
    item, _column = make_schedule(seeded_session, goal)
    item.status = ScheduleItemStatus.DONE
    item.actual_start_date = dt.date(2026, 1, 12)
    item.actual_end_date = dt.date(2026, 1, 15)
    seeded_session.add(Holiday(holiday_date=dt.date(2026, 1, 12), name="成人の日"))
    seeded_session.flush()

    payload = publish_snapshot_builder.build_gantt_snapshot(seeded_session, goal.id)

    assert payload["holidays"] == ["2026-01-12"]
    assert payload["items"][0]["actual_start_date"] == "2026-01-12"
    assert payload["items"][0]["actual_end_date"] == "2026-01-15"


def test_build_gantt_snapshot_with_no_schedule_returns_empty_lists(seeded_session):
    goal = make_goal(seeded_session, name="資格B")
    payload = publish_snapshot_builder.build_gantt_snapshot(seeded_session, goal.id)
    assert payload["items"] == []
    assert payload["columns"] == []
    assert payload["cells"] == []
    assert payload["holidays"] == []


def test_build_vocab_snapshot_contains_cards(seeded_session):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal, name="英単語")
    make_vocab_card(seeded_session, deck, term="apple", meaning="りんご")

    payload = publish_snapshot_builder.build_vocab_snapshot(seeded_session, deck.id)

    assert payload["deck_name"] == "英単語"
    assert len(payload["cards"]) == 1
    assert payload["cards"][0]["term"] == "apple"
    assert payload["cards"][0]["local_card_id"] == 1


def test_build_quiz_snapshot_includes_only_vocab_card_sourced_questions(seeded_session):
    """D-03必須：単語帳由来の問題だけが入り、テーマ由来の問題は含まれないことを検証する。"""
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    vocab_question = make_quiz_question(seeded_session, card, correct_choice_index=0)

    theme = RecapTheme(goal_id=goal.id, name="テーマ1", body="本文")
    seeded_session.add(theme)
    seeded_session.flush()
    make_quiz_question(seeded_session, card, theme_id=theme.id)

    payload = publish_snapshot_builder.build_quiz_snapshot(seeded_session, deck.id)

    assert len(payload["questions"]) == 1
    assert payload["questions"][0]["local_question_id"] == vocab_question.id
    assert payload["questions"][0]["local_card_id"] == card.id


def test_build_quiz_snapshot_excludes_other_decks_cards(seeded_session):
    goal = make_goal(seeded_session)
    deck_a = make_vocab_deck(seeded_session, goal, name="デッキA")
    deck_b = make_vocab_deck(seeded_session, goal, name="デッキB")
    card_a = make_vocab_card(seeded_session, deck_a, term="apple")
    card_b = make_vocab_card(seeded_session, deck_b, term="banana")
    make_quiz_question(seeded_session, card_a)
    make_quiz_question(seeded_session, card_b)

    payload = publish_snapshot_builder.build_quiz_snapshot(seeded_session, deck_a.id)

    assert len(payload["questions"]) == 1
    assert payload["questions"][0]["local_card_id"] == card_a.id


def test_build_quiz_snapshot_with_no_cards_returns_empty_list(seeded_session):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    payload = publish_snapshot_builder.build_quiz_snapshot(seeded_session, deck.id)
    assert payload["questions"] == []


def test_build_vocab_snapshot_only_contains_the_documented_fields(seeded_session):
    """対象外データ（日次報告等）が送信データに混ざらないことの明示的な検証（指示必須）。

    `build_vocab_snapshot`は`vocab_deck`・`vocab_card`しか問い合わせない
    （`app/services/publish_snapshot_builder.py`参照）ため、日次報告等の対象外データが
    構造的に混入し得ない。ペイロードのキー集合が想定どおりであることで、将来の実装変更が
    意図せず別テーブルを取り込んでいないことを固定する。
    """
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    make_vocab_card(seeded_session, deck)

    payload = publish_snapshot_builder.build_vocab_snapshot(seeded_session, deck.id)

    assert set(payload.keys()) == {"deck_name", "cards"}
    assert set(payload["cards"][0].keys()) == {
        "local_card_id",
        "card_type",
        "term",
        "meaning",
        "aliases",
        "note",
        "situation_text",
        "question_text",
        "display_order",
    }


def test_canonical_json_is_key_sorted_and_stable():
    first = publish_snapshot_builder.canonical_json({"b": 1, "a": 2})
    second = publish_snapshot_builder.canonical_json({"a": 2, "b": 1})
    assert first == second == '{"a":2,"b":1}'
