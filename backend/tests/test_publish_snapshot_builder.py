"""publish_snapshot_builder のテスト（開発Todo_Web公開_v1.0 単位4、
開発Todo_Web版問題集・ガント充実_v1.0 単位A）。

対象外データ（日次報告等）が混ざらないことを明示的に検証する（指示必須の観点）。
"""

import datetime as dt

from sqlalchemy import select

from app.constants.app_setting_keys import VOCAB_MASTERY_STREAK, VOCAB_WEAK_ACCURACY_PERCENT
from app.constants.enums import ScheduleItemStatus
from app.models.setting import AppSetting, Holiday
from app.services import publish_snapshot_builder
from tests.publish_local_helpers import make_goal, make_schedule, make_vocab_card, make_vocab_deck


def _set_setting(session, key, value):
    row = session.scalar(select(AppSetting).where(AppSetting.key == key))
    row.value = value
    session.flush()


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


def test_build_vocab_snapshot_includes_is_checked_and_filter_thresholds(seeded_session):
    """Web版問題集機能（開発Todo_Web版問題集・ガント充実_v1.0 D-5・D-6）：ワードノートの
    絞り込みをpublish_server側で再現するための`is_checked`・閾値設定が同梱されることを
    検証する。閾値は既定値のままハードコードされていないことを示すため、既定値（70・3）
    から変更した値が反映されることまで確認する。
    """
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    make_vocab_card(seeded_session, deck, term="apple", meaning="りんご")
    _set_setting(seeded_session, VOCAB_WEAK_ACCURACY_PERCENT, "60")
    _set_setting(seeded_session, VOCAB_MASTERY_STREAK, "5")
    checked_card = make_vocab_card(seeded_session, deck, term="banana", meaning="バナナ")
    checked_card.is_checked = True
    seeded_session.flush()

    payload = publish_snapshot_builder.build_vocab_snapshot(seeded_session, deck.id)

    assert payload["weak_accuracy_percent"] == 60
    assert payload["mastery_streak"] == 5
    cards_by_term = {card["term"]: card for card in payload["cards"]}
    assert cards_by_term["apple"]["is_checked"] is False
    assert cards_by_term["banana"]["is_checked"] is True


def test_build_vocab_snapshot_only_contains_the_documented_fields(seeded_session):
    """対象外データ（日次報告等）が送信データに混ざらないことの明示的な検証（指示必須）。

    `build_vocab_snapshot`は`vocab_deck`・`vocab_card`・絞り込み閾値の設定しか問い合わせない
    （`app/services/publish_snapshot_builder.py`参照）ため、日次報告等の対象外データが
    構造的に混入し得ない。ペイロードのキー集合が想定どおりであることで、将来の実装変更が
    意図せず別テーブルを取り込んでいないことを固定する。
    """
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    make_vocab_card(seeded_session, deck)

    payload = publish_snapshot_builder.build_vocab_snapshot(seeded_session, deck.id)

    assert set(payload.keys()) == {"deck_name", "weak_accuracy_percent", "mastery_streak", "cards"}
    assert set(payload["cards"][0].keys()) == {
        "local_card_id",
        "card_type",
        "term",
        "meaning",
        "aliases",
        "note",
        "situation_text",
        "question_text",
        "is_checked",
        "display_order",
    }


def test_canonical_json_is_key_sorted_and_stable():
    first = publish_snapshot_builder.canonical_json({"b": 1, "a": 2})
    second = publish_snapshot_builder.canonical_json({"a": 2, "b": 1})
    assert first == second == '{"a":2,"b":1}'
