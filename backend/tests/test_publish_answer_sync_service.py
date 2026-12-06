"""publish_answer_sync_service のテスト（開発Todo_Web公開_v1.0、ローカル解答実績のWeb同期拡張）。

D-03と同じ対象（単語帳由来のみ）であること、未アップロードの行だけを送ること、
`chosen_index`の再構成、`VocabAnswerLog`（別クイズモード）が絶対に混ざらないことを検証する。
"""

import datetime as dt

import pytest

from app.constants.enums import VocabQuizMode
from app.models.quiz import QuizAnswerLog
from app.models.vocab import VocabAnswerLog
from app.services import publish_answer_sync_service, publish_client_service
from tests.publish_local_helpers import (
    make_answer_log,
    make_goal,
    make_quiz_question,
    make_vocab_card,
    make_vocab_deck,
)

_SERVER_URL = "https://publish.example.test"
_TOKEN = "fake-api-token"
_TIMEOUT_SECONDS = 5


@pytest.fixture
def fake_upload(monkeypatch):
    calls = []
    monkeypatch.setattr(
        publish_client_service,
        "upload_quiz_answers",
        lambda *a: calls.append(a),
    )
    return calls


def test_sync_pending_answers_uploads_unsynced_logs(seeded_session, fake_upload):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    question = make_quiz_question(seeded_session, card, correct_choice_index=0)
    log = make_answer_log(seeded_session, question, is_correct=True)

    count = publish_answer_sync_service.sync_pending_answers(
        seeded_session, _SERVER_URL, _TOKEN, deck.id, _TIMEOUT_SECONDS
    )

    assert count == 1
    (base_url, token, deck_id, entries, timeout_seconds) = fake_upload[0]
    assert base_url == _SERVER_URL
    assert token == _TOKEN
    assert deck_id == deck.id
    assert timeout_seconds == _TIMEOUT_SECONDS
    assert entries == [
        {
            "local_question_id": question.id,
            "chosen_index": 0,
            "is_correct": True,
            "answered_at": "2026-01-01T09:00:00",
            "client_answer_uuid": log.client_answer_uuid,
        }
    ]
    seeded_session.refresh(log)
    assert log.uploaded_at is not None
    assert log.client_answer_uuid is not None


def test_sync_pending_answers_reconstructs_wrong_choice_index(seeded_session, fake_upload):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    question = make_quiz_question(seeded_session, card, correct_choice_index=0)
    make_answer_log(seeded_session, question, is_correct=False)

    publish_answer_sync_service.sync_pending_answers(
        seeded_session, _SERVER_URL, _TOKEN, deck.id, _TIMEOUT_SECONDS
    )

    entries = fake_upload[0][3]
    assert entries[0]["chosen_index"] == 1  # (0 + 1) % 4
    assert entries[0]["is_correct"] is False


def test_sync_pending_answers_reconstructs_wrong_choice_index_wraps_around_at_three(
    seeded_session, fake_upload
):
    """正解番号が選択肢の最後（index=3）の場合、不正解時の再構成が0へ折り返すこと
    （`_reconstruct_chosen_index`の`(correct_choice_index + 1) % 4`、境界値）。"""
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    question = make_quiz_question(seeded_session, card, correct_choice_index=3)
    make_answer_log(seeded_session, question, is_correct=False)

    publish_answer_sync_service.sync_pending_answers(
        seeded_session, _SERVER_URL, _TOKEN, deck.id, _TIMEOUT_SECONDS
    )

    entries = fake_upload[0][3]
    assert entries[0]["chosen_index"] == 0  # (3 + 1) % 4


def test_sync_pending_answers_skips_already_uploaded_logs(seeded_session, fake_upload):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    question = make_quiz_question(seeded_session, card)
    make_answer_log(seeded_session, question, uploaded=True)

    count = publish_answer_sync_service.sync_pending_answers(
        seeded_session, _SERVER_URL, _TOKEN, deck.id, _TIMEOUT_SECONDS
    )

    assert count == 0
    assert fake_upload == []


def test_sync_pending_answers_reuses_existing_uuid_on_retry(seeded_session, monkeypatch):
    """1回目の送信が成功した前提で既にuuidを持つ行が、再度未アップロードになった場合
    （実際には起きないが、冪等性の前提として同じuuidを再利用することを確認する）。
    """
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    question = make_quiz_question(seeded_session, card)
    log = QuizAnswerLog(
        vocab_card_id=card.id,
        question_id=question.id,
        is_correct=True,
        answered_at=dt.datetime(2026, 1, 1, 9, 0, 0),
        client_answer_uuid="already-assigned-uuid",
        uploaded_at=None,
    )
    seeded_session.add(log)
    seeded_session.flush()
    calls = []
    monkeypatch.setattr(publish_client_service, "upload_quiz_answers", lambda *a: calls.append(a))

    publish_answer_sync_service.sync_pending_answers(
        seeded_session, _SERVER_URL, _TOKEN, deck.id, _TIMEOUT_SECONDS
    )

    assert calls[0][3][0]["client_answer_uuid"] == "already-assigned-uuid"


def test_sync_pending_answers_returns_zero_when_deck_has_no_cards(seeded_session, fake_upload):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    count = publish_answer_sync_service.sync_pending_answers(
        seeded_session, _SERVER_URL, _TOKEN, deck.id, _TIMEOUT_SECONDS
    )
    assert count == 0
    assert fake_upload == []


def test_sync_pending_answers_returns_zero_when_cards_have_no_questions(
    seeded_session, fake_upload
):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    make_vocab_card(seeded_session, deck)  # 問題（QuizQuestion）を作らない
    count = publish_answer_sync_service.sync_pending_answers(
        seeded_session, _SERVER_URL, _TOKEN, deck.id, _TIMEOUT_SECONDS
    )
    assert count == 0
    assert fake_upload == []


def test_sync_pending_answers_never_includes_vocab_answer_log(seeded_session, fake_upload):
    """対象外データ（別のクイズモード`VocabAnswerLog`）が混ざらないことの明示的な検証。"""
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    question = make_quiz_question(seeded_session, card)
    make_answer_log(seeded_session, question, is_correct=True)
    seeded_session.add(
        VocabAnswerLog(
            card_id=card.id,
            mode=VocabQuizMode.CHOICE_TERM_TO_MEANING,
            is_correct=True,
            answered_at=dt.datetime(2026, 1, 1, 9, 0, 0),
        )
    )
    seeded_session.flush()

    publish_answer_sync_service.sync_pending_answers(
        seeded_session, _SERVER_URL, _TOKEN, deck.id, _TIMEOUT_SECONDS
    )

    entries = fake_upload[0][3]
    assert len(entries) == 1  # VocabAnswerLogの1件は含まれない
