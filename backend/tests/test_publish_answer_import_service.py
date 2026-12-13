"""publish_answer_import_service のテスト（開発Todo_Web公開_v1.0 単位5、
Webでの回答履歴のローカルへの取込）。

二重取込防止（`client_answer_uuid`）、削除済み問題の個別スキップ（全体は失敗させない）、
通信失敗時に何も反映されないこと、`VocabAnswerLog`（別クイズモード）が絶対に混ざらないこと
を検証する。
"""

import pytest
from sqlalchemy import select

from app.models.quiz import QuizAnswerLog
from app.models.vocab import VocabAnswerLog
from app.services import publish_answer_import_service, publish_client_service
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


def _remote_record(
    local_question_id: int,
    *,
    is_correct: bool = True,
    answered_at: str = "2026-01-02T09:00:00+00:00",
    client_answer_uuid: str = "web-uuid-1",
) -> dict:
    return {
        "local_question_id": local_question_id,
        "is_correct": is_correct,
        "answered_at": answered_at,
        "client_answer_uuid": client_answer_uuid,
    }


@pytest.fixture
def fake_fetch(monkeypatch):
    records: list[dict] = []
    monkeypatch.setattr(publish_client_service, "fetch_quiz_answers", lambda *a: records)
    return records


def test_import_remote_answers_creates_log_for_new_record(seeded_session, fake_fetch):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    question = make_quiz_question(seeded_session, card, correct_choice_index=0)
    fake_fetch.append(_remote_record(question.id))

    result = publish_answer_import_service.import_remote_answers(
        seeded_session, _SERVER_URL, _TOKEN, _TIMEOUT_SECONDS
    )

    assert result.imported_count == 1
    assert result.skipped_count == 0
    log = seeded_session.scalar(
        select(QuizAnswerLog).where(QuizAnswerLog.client_answer_uuid == "web-uuid-1")
    )
    assert log is not None
    assert log.vocab_card_id == card.id
    assert log.uploaded_at is not None  # 取込と同時に「アップロード不要」の印をつける


def test_import_remote_answers_skips_uuid_already_present_locally(seeded_session, fake_fetch):
    """自分がアップロードした行がそのままWebから返ってきても、二重に取り込まない
    （ローカルは既に同じuuidで保存済みのため自然に除外される）。
    """
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    question = make_quiz_question(seeded_session, card)
    existing = make_answer_log(seeded_session, question, uploaded=True)
    fake_fetch.append(_remote_record(question.id, client_answer_uuid=existing.client_answer_uuid))

    result = publish_answer_import_service.import_remote_answers(
        seeded_session, _SERVER_URL, _TOKEN, _TIMEOUT_SECONDS
    )

    assert result == publish_answer_import_service.ImportResult(imported_count=0, skipped_count=1)
    assert seeded_session.scalars(select(QuizAnswerLog)).all() == [existing]


def test_import_remote_answers_skips_record_for_deleted_question(seeded_session, fake_fetch):
    """既にローカルで削除された問題（カード編集で作り直された等）を指す回答は、その1件だけ
    スキップし、取込自体は失敗させない（開発Todo_Web公開_v1.0 単位5、本セッションで決定・
    記録した方針）。
    """
    fake_fetch.append(_remote_record(999999))

    result = publish_answer_import_service.import_remote_answers(
        seeded_session, _SERVER_URL, _TOKEN, _TIMEOUT_SECONDS
    )

    assert result == publish_answer_import_service.ImportResult(imported_count=0, skipped_count=1)
    assert seeded_session.scalars(select(QuizAnswerLog)).all() == []


def test_import_remote_answers_returns_zero_when_no_records(seeded_session, fake_fetch):
    result = publish_answer_import_service.import_remote_answers(
        seeded_session, _SERVER_URL, _TOKEN, _TIMEOUT_SECONDS
    )

    assert result == publish_answer_import_service.ImportResult(imported_count=0, skipped_count=0)


def test_import_remote_answers_applies_nothing_when_fetch_fails(seeded_session, monkeypatch):
    """通信が途中で失敗した場合、部分的には反映されない（取得が例外になった時点でまだ何も
    ローカルへ反映していないため）。
    """
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    make_quiz_question(seeded_session, card)

    def _raise(*_args):
        raise publish_client_service.PublishServerUnreachableError()

    monkeypatch.setattr(publish_client_service, "fetch_quiz_answers", _raise)

    with pytest.raises(publish_client_service.PublishServerUnreachableError):
        publish_answer_import_service.import_remote_answers(
            seeded_session, _SERVER_URL, _TOKEN, _TIMEOUT_SECONDS
        )

    assert seeded_session.scalars(select(QuizAnswerLog)).all() == []


def test_import_remote_answers_applies_multiple_records_for_the_same_question_together(
    seeded_session, fake_fetch
):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    question = make_quiz_question(seeded_session, card)
    fake_fetch.append(
        _remote_record(
            question.id, answered_at="2026-01-02T18:00:00+00:00", client_answer_uuid="later"
        )
    )
    fake_fetch.append(
        _remote_record(
            question.id, answered_at="2026-01-02T09:00:00+00:00", client_answer_uuid="earlier"
        )
    )

    result = publish_answer_import_service.import_remote_answers(
        seeded_session, _SERVER_URL, _TOKEN, _TIMEOUT_SECONDS
    )

    assert result.imported_count == 2
    assert result.skipped_count == 0
    logs = seeded_session.scalars(select(QuizAnswerLog).order_by(QuizAnswerLog.answered_at)).all()
    assert [log.client_answer_uuid for log in logs] == ["earlier", "later"]


def test_import_remote_answers_never_includes_vocab_answer_log(seeded_session, fake_fetch):
    """対象外データ（別のクイズモード`VocabAnswerLog`）が絶対に作られないことの明示的な検証
    （`publish_answer_sync_service`側の既存テストと対称、D-29と同じ対象）。
    """
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    question = make_quiz_question(seeded_session, card)
    fake_fetch.append(_remote_record(question.id))

    publish_answer_import_service.import_remote_answers(
        seeded_session, _SERVER_URL, _TOKEN, _TIMEOUT_SECONDS
    )

    assert seeded_session.scalars(select(VocabAnswerLog)).all() == []
