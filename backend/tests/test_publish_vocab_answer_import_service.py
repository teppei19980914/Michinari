"""publish_vocab_answer_import_service のテスト（開発Todo_Web版問題集・ガント充実_v1.0
D-7、Web版問題集での回答履歴のワードノート成績への取込）。

二重取込防止（`client_answer_uuid`）、削除済みカードの個別スキップ（全体は失敗させない）、
通信失敗時に何も反映されないこと、`QuizAnswerLog`（別の「復習クイズ」機能、EXAM限定）が
絶対に混ざらないことを検証する。
"""

import pytest
from sqlalchemy import select

from app.constants.enums import VocabQuizMode
from app.models.quiz import QuizAnswerLog
from app.models.vocab import VocabAnswerLog
from app.services import publish_client_service, publish_vocab_answer_import_service
from tests.publish_local_helpers import make_goal, make_vocab_card, make_vocab_deck

_SERVER_URL = "https://publish.example.test"
_TOKEN = "fake-api-token"
_TIMEOUT_SECONDS = 5


def _remote_record(
    local_card_id: int,
    local_deck_id: int,
    *,
    is_correct: bool = True,
    answered_at: str = "2026-01-02T09:00:00+00:00",
    client_answer_uuid: str = "web-uuid-1",
) -> dict:
    return {
        "local_deck_id": local_deck_id,
        "local_card_id": local_card_id,
        "is_correct": is_correct,
        "answered_at": answered_at,
        "client_answer_uuid": client_answer_uuid,
    }


@pytest.fixture
def fake_fetch(monkeypatch):
    records: list[dict] = []
    monkeypatch.setattr(publish_client_service, "fetch_vocab_answers", lambda *a: records)
    return records


def test_import_remote_answers_creates_log_for_new_record(seeded_session, fake_fetch):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    fake_fetch.append(_remote_record(card.id, deck.id))

    result = publish_vocab_answer_import_service.import_remote_answers(
        seeded_session, _SERVER_URL, _TOKEN, _TIMEOUT_SECONDS
    )

    assert result.imported_count == 1
    assert result.skipped_count == 0
    log = seeded_session.scalar(
        select(VocabAnswerLog).where(VocabAnswerLog.client_answer_uuid == "web-uuid-1")
    )
    assert log is not None
    assert log.card_id == card.id
    assert log.mode == VocabQuizMode.CHOICE_WEB_PUBLISH
    assert log.is_correct is True


def test_import_remote_answers_skips_uuid_already_present_locally(seeded_session, fake_fetch):
    """自分が過去に取り込んだ回答が重複して返ってきても、二重に取り込まない。"""
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    fake_fetch.append(_remote_record(card.id, deck.id))
    publish_vocab_answer_import_service.import_remote_answers(
        seeded_session, _SERVER_URL, _TOKEN, _TIMEOUT_SECONDS
    )
    fake_fetch.clear()
    fake_fetch.append(_remote_record(card.id, deck.id))

    result = publish_vocab_answer_import_service.import_remote_answers(
        seeded_session, _SERVER_URL, _TOKEN, _TIMEOUT_SECONDS
    )

    assert result == publish_vocab_answer_import_service.ImportResult(
        imported_count=0, skipped_count=1
    )
    assert len(seeded_session.scalars(select(VocabAnswerLog)).all()) == 1


def test_import_remote_answers_skips_record_for_deleted_card(seeded_session, fake_fetch):
    """既にローカルで削除されたカードを指す回答は、その1件だけスキップし、取込自体は
    失敗させない。
    """
    fake_fetch.append(_remote_record(999999, 1))

    result = publish_vocab_answer_import_service.import_remote_answers(
        seeded_session, _SERVER_URL, _TOKEN, _TIMEOUT_SECONDS
    )

    assert result == publish_vocab_answer_import_service.ImportResult(
        imported_count=0, skipped_count=1
    )
    assert seeded_session.scalars(select(VocabAnswerLog)).all() == []


def test_import_remote_answers_skips_record_whose_local_deck_id_does_not_match_the_card(
    seeded_session, fake_fetch
):
    """`local_card_id`が存在していても、publish_serverが返す`local_deck_id`がそのカードの
    実際の所属デッキと一致しない場合は取り込まない（auth-reviewer指摘：カードID再利用や
    複数ローカルインストール運用での誤帰属対策、2026-12-27）。
    """
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    other_deck = make_vocab_deck(seeded_session, goal, name="別の単語帳")
    fake_fetch.append(_remote_record(card.id, other_deck.id))

    result = publish_vocab_answer_import_service.import_remote_answers(
        seeded_session, _SERVER_URL, _TOKEN, _TIMEOUT_SECONDS
    )

    assert result == publish_vocab_answer_import_service.ImportResult(
        imported_count=0, skipped_count=1
    )
    assert seeded_session.scalars(select(VocabAnswerLog)).all() == []


def test_import_remote_answers_returns_zero_when_no_records(seeded_session, fake_fetch):
    result = publish_vocab_answer_import_service.import_remote_answers(
        seeded_session, _SERVER_URL, _TOKEN, _TIMEOUT_SECONDS
    )

    assert result == publish_vocab_answer_import_service.ImportResult(
        imported_count=0, skipped_count=0
    )


def test_import_remote_answers_applies_nothing_when_fetch_fails(seeded_session, monkeypatch):
    """通信が途中で失敗した場合、部分的には反映されない（取得が例外になった時点でまだ何も
    ローカルへ反映していないため）。
    """
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    make_vocab_card(seeded_session, deck)

    def _raise(*_args):
        raise publish_client_service.PublishServerUnreachableError()

    monkeypatch.setattr(publish_client_service, "fetch_vocab_answers", _raise)

    with pytest.raises(publish_client_service.PublishServerUnreachableError):
        publish_vocab_answer_import_service.import_remote_answers(
            seeded_session, _SERVER_URL, _TOKEN, _TIMEOUT_SECONDS
        )

    assert seeded_session.scalars(select(VocabAnswerLog)).all() == []


def test_import_remote_answers_applies_multiple_records_for_the_same_card_together(
    seeded_session, fake_fetch
):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    fake_fetch.append(
        _remote_record(
            card.id, deck.id, answered_at="2026-01-02T18:00:00+00:00", client_answer_uuid="later"
        )
    )
    fake_fetch.append(
        _remote_record(
            card.id, deck.id, answered_at="2026-01-02T09:00:00+00:00", client_answer_uuid="earlier"
        )
    )

    result = publish_vocab_answer_import_service.import_remote_answers(
        seeded_session, _SERVER_URL, _TOKEN, _TIMEOUT_SECONDS
    )

    assert result.imported_count == 2
    assert result.skipped_count == 0
    logs = seeded_session.scalars(select(VocabAnswerLog).order_by(VocabAnswerLog.answered_at)).all()
    assert [log.client_answer_uuid for log in logs] == ["earlier", "later"]


def test_import_remote_answers_never_includes_quiz_answer_log(seeded_session, fake_fetch):
    """対象外データ（別のクイズ機能`QuizAnswerLog`、goal.category=EXAM限定の復習クイズ）が
    絶対に作られないことの明示的な検証（D-7）。
    """
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    fake_fetch.append(_remote_record(card.id, deck.id))

    publish_vocab_answer_import_service.import_remote_answers(
        seeded_session, _SERVER_URL, _TOKEN, _TIMEOUT_SECONDS
    )

    assert seeded_session.scalars(select(QuizAnswerLog)).all() == []
