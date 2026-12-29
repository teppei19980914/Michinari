"""vocab_card_filter_service の単体テスト（開発Todo_Web版問題集・ガント充実_v1.0 D-4）。

`backend/app/services/vocab_service.py`の`filter_cards`等と同一の判定結果になることを
保証する（モジュールdocstring参照）。`fetch_answer_logs_by_card`のみDBが必要なため、
`db_session`フィクスチャ（`published_vocab_answer_record`への直接INSERT）を使う。
"""

from datetime import datetime

import pytest

from app.models.account import PublishAccount
from app.models.published_vocab_answer_record import PublishedVocabAnswerRecord
from app.models.snapshot_vocab import PublishedVocabDeck
from app.services import vocab_card_filter_service as svc
from app.services.exceptions import ValidationError


def _card(local_card_id: int, *, card_type: str = "TERM", is_checked: bool = False) -> dict:
    return {"local_card_id": local_card_id, "card_type": card_type, "is_checked": is_checked}


# ---- fetch_answer_logs_by_card（DBが必要） -------------------------------------


def _make_deck(db_session) -> PublishedVocabDeck:
    account = PublishAccount(username="filter_user", password_hash="x")
    db_session.add(account)
    db_session.commit()
    deck = PublishedVocabDeck(
        account_id=account.id, local_deck_id=1, deck_name="d", cards_json="[]"
    )
    db_session.add(deck)
    db_session.commit()
    return deck


def test_fetch_answer_logs_by_card_groups_by_card_and_orders_by_answered_at(db_session):
    deck = _make_deck(db_session)
    db_session.add_all(
        [
            PublishedVocabAnswerRecord(
                account_id=deck.account_id,
                vocab_deck_snapshot_id=deck.id,
                local_card_id=1,
                chosen_index=0,
                is_correct=False,
                answered_at=datetime(2026, 1, 2),
                client_answer_uuid="u-later",
            ),
            PublishedVocabAnswerRecord(
                account_id=deck.account_id,
                vocab_deck_snapshot_id=deck.id,
                local_card_id=1,
                chosen_index=0,
                is_correct=True,
                answered_at=datetime(2026, 1, 1),
                client_answer_uuid="u-earlier",
            ),
        ]
    )
    db_session.commit()

    grouped = svc.fetch_answer_logs_by_card(db_session, deck.account_id, [1])

    assert [is_correct for is_correct, _ in grouped[1]] == [True, False]


def test_fetch_answer_logs_by_card_excludes_card_ids_not_requested(db_session):
    """D-43：集計キーは`account_id + local_card_id`。再公開でカードが別チャンク行
    （`vocab_deck_snapshot_id`）に移動しても、`local_card_ids`に含まれていれば集計される。
    ここでは「要求していないカードID」が結果に混ざらないことを確認する。
    """
    deck = _make_deck(db_session)
    db_session.add(
        PublishedVocabAnswerRecord(
            account_id=deck.account_id,
            vocab_deck_snapshot_id=deck.id,
            local_card_id=2,
            chosen_index=0,
            is_correct=True,
            answered_at=datetime(2026, 1, 1),
            client_answer_uuid="u-not-requested",
        )
    )
    db_session.commit()

    grouped = svc.fetch_answer_logs_by_card(db_session, deck.account_id, [1])

    assert grouped == {}


def test_fetch_answer_logs_by_card_excludes_other_accounts(db_session):
    """D-42脅威分析「I 情報漏洩」対策：`local_card_id`が同じでも他アカウントの回答は
    混入しない（別のローカルインストールで同じID番号が偶然一致するケース）。
    """
    deck = _make_deck(db_session)
    other_account = PublishAccount(username="other_filter_user", password_hash="x")
    db_session.add(other_account)
    db_session.commit()
    other_deck = PublishedVocabDeck(
        account_id=other_account.id, local_deck_id=1, deck_name="other", cards_json="[]"
    )
    db_session.add(other_deck)
    db_session.commit()
    db_session.add(
        PublishedVocabAnswerRecord(
            account_id=other_account.id,
            vocab_deck_snapshot_id=other_deck.id,
            local_card_id=1,
            chosen_index=0,
            is_correct=True,
            answered_at=datetime(2026, 1, 1),
            client_answer_uuid="u-other-account",
        )
    )
    db_session.commit()

    grouped = svc.fetch_answer_logs_by_card(db_session, deck.account_id, [1])

    assert grouped == {}


def test_fetch_answer_logs_by_card_returns_empty_dict_for_empty_ids(db_session):
    deck = _make_deck(db_session)

    assert svc.fetch_answer_logs_by_card(db_session, deck.account_id, []) == {}


# ---- stats_from_logs -----------------------------------------------------------


def test_stats_from_logs_returns_empty_stats_for_card_with_no_logs():
    stats = svc.stats_from_logs([1], {})

    assert stats[1] == svc._EMPTY_STATS


def test_stats_from_logs_computes_counts_accuracy_and_consecutive_incorrect_streak():
    grouped = {
        1: [
            (True, datetime(2026, 1, 1)),
            (False, datetime(2026, 1, 2)),
            (False, datetime(2026, 1, 3)),
        ]
    }

    stats = svc.stats_from_logs([1], grouped)

    assert stats[1].correct_count == 1
    assert stats[1].incorrect_count == 2
    assert stats[1].accuracy_percent == pytest.approx(100 / 3)
    assert stats[1].consecutive_incorrect == 2


def test_stats_from_logs_streak_resets_after_a_correct_answer():
    grouped = {1: [(False, datetime(2026, 1, 1)), (True, datetime(2026, 1, 2))]}

    stats = svc.stats_from_logs([1], grouped)

    assert stats[1].consecutive_incorrect == 0


def test_stats_from_logs_streak_equals_total_when_every_answer_is_incorrect():
    grouped = {1: [(False, datetime(2026, 1, 1)), (False, datetime(2026, 1, 2))]}

    stats = svc.stats_from_logs([1], grouped)

    assert stats[1].consecutive_incorrect == 2


# ---- mastered_card_ids ----------------------------------------------------------


def test_mastered_card_ids_returns_empty_set_when_mastery_streak_is_zero():
    grouped = {1: [(True, datetime(2026, 1, 1))]}

    assert svc.compute_mastered_card_ids(grouped, 0) == set()


def test_mastered_card_ids_requires_at_least_mastery_streak_answers():
    grouped = {1: [(True, datetime(2026, 1, 1))]}

    assert svc.compute_mastered_card_ids(grouped, 2) == set()


def test_mastered_card_ids_detects_recent_streak_of_correct_answers():
    grouped = {
        1: [
            (False, datetime(2026, 1, 1)),
            (True, datetime(2026, 1, 2)),
            (True, datetime(2026, 1, 3)),
        ]
    }

    assert svc.compute_mastered_card_ids(grouped, 2) == {1}


# ---- filter_cards_by_type -------------------------------------------------------


def test_filter_cards_by_type_rejects_unknown_type():
    with pytest.raises(ValidationError):
        svc.filter_cards_by_type([_card(1)], "BOGUS")


def test_filter_cards_by_type_all_returns_all_cards():
    cards = [_card(1, card_type="TERM"), _card(2, card_type="SITUATION")]

    assert svc.filter_cards_by_type(cards, "ALL") == cards


def test_filter_cards_by_type_filters_by_exact_type():
    cards = [_card(1, card_type="TERM"), _card(2, card_type="SITUATION")]

    result = svc.filter_cards_by_type(cards, "SITUATION")

    assert [card["local_card_id"] for card in result] == [2]


# ---- filter_cards -----------------------------------------------------------------


def _stats(**overrides) -> svc.CardStats:
    base = {
        "correct_count": 0,
        "incorrect_count": 0,
        "accuracy_percent": None,
        "consecutive_incorrect": 0,
    }
    base.update(overrides)
    return svc.CardStats(**base)


def test_filter_cards_rejects_unknown_filter():
    with pytest.raises(ValidationError):
        svc.filter_cards(
            [_card(1)],
            {1: _stats()},
            filter_key="BOGUS",
            weak_accuracy_percent=70,
            mastered_card_ids=frozenset(),
        )


def test_filter_cards_all_returns_every_card():
    cards = [_card(1), _card(2)]

    result = svc.filter_cards(
        cards, {}, filter_key="ALL", weak_accuracy_percent=70, mastered_card_ids=frozenset()
    )

    assert result == cards


def test_filter_cards_checked_only_returns_checked_cards():
    cards = [_card(1, is_checked=True), _card(2, is_checked=False)]

    result = svc.filter_cards(
        cards, {}, filter_key="CHECKED", weak_accuracy_percent=70, mastered_card_ids=frozenset()
    )

    assert [card["local_card_id"] for card in result] == [1]


def test_filter_cards_ever_wrong_requires_at_least_one_incorrect_answer():
    cards = [_card(1), _card(2)]
    stats = {1: _stats(incorrect_count=1), 2: _stats(incorrect_count=0)}

    result = svc.filter_cards(
        cards,
        stats,
        filter_key="EVER_WRONG",
        weak_accuracy_percent=70,
        mastered_card_ids=frozenset(),
    )

    assert [card["local_card_id"] for card in result] == [1]


def test_filter_cards_consecutive_wrong_requires_current_streak():
    cards = [_card(1), _card(2)]
    stats = {1: _stats(consecutive_incorrect=1), 2: _stats(consecutive_incorrect=0)}

    result = svc.filter_cards(
        cards,
        stats,
        filter_key="CONSECUTIVE_WRONG",
        weak_accuracy_percent=70,
        mastered_card_ids=frozenset(),
    )

    assert [card["local_card_id"] for card in result] == [1]


def test_filter_cards_weak_excludes_cards_with_no_answers():
    cards = [_card(1), _card(2)]
    stats = {1: _stats(accuracy_percent=50.0), 2: _stats(accuracy_percent=None)}

    result = svc.filter_cards(
        cards, stats, filter_key="WEAK", weak_accuracy_percent=70, mastered_card_ids=frozenset()
    )

    assert [card["local_card_id"] for card in result] == [1]


def test_filter_cards_weak_excludes_cards_at_or_above_threshold():
    cards = [_card(1), _card(2)]
    stats = {1: _stats(accuracy_percent=69.9), 2: _stats(accuracy_percent=70.0)}

    result = svc.filter_cards(
        cards, stats, filter_key="WEAK", weak_accuracy_percent=70, mastered_card_ids=frozenset()
    )

    assert [card["local_card_id"] for card in result] == [1]


def test_filter_cards_unmastered_excludes_mastered_card_ids():
    cards = [_card(1), _card(2)]

    result = svc.filter_cards(
        cards,
        {},
        filter_key="UNMASTERED",
        weak_accuracy_percent=70,
        mastered_card_ids=frozenset({1}),
    )

    assert [card["local_card_id"] for card in result] == [2]


def test_filter_cards_unanswered_requires_zero_total_answers():
    cards = [_card(1), _card(2)]
    stats = {
        1: _stats(correct_count=0, incorrect_count=0),
        2: _stats(correct_count=1, incorrect_count=0),
    }

    result = svc.filter_cards(
        cards,
        stats,
        filter_key="UNANSWERED",
        weak_accuracy_percent=70,
        mastered_card_ids=frozenset(),
    )

    assert [card["local_card_id"] for card in result] == [1]
