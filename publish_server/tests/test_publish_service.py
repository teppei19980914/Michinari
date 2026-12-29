"""`publish_service.upsert_vocab_deck`のロールバック安全性（D-44）をサービス層で直接
検証する（test-coverage-reviewer指摘：API経由のテストは正常系の分割動作のみで、
commit失敗時に何もコミットされないことを直接確認するテストが無かった）。

API経由（`client`フィクスチャ）だと、認証トークンの検証自体もリクエストごとにcommitする
ため、`Session.commit`を広く差し替えると失敗箇所が`upsert_vocab_deck`の外（トークン検証）
になりうる。そのため`db_session`フィクスチャで`publish_service`を直接呼び、対象の
セッションの`commit`だけを差し替えて検証する。
"""

import pytest

from app.models.account import PublishAccount
from app.schemas.vocab import VocabDeckUploadRequest
from app.services import publish_service
from tests.publish_helpers import vocab_payload


def test_upsert_vocab_deck_persists_nothing_when_commit_fails(db_session, monkeypatch):
    account = PublishAccount(username="rollback-test", password_hash="x")
    db_session.add(account)
    db_session.commit()

    monkeypatch.setenv("PUBLISH_MAX_VOCAB_CARDS", "1")
    body = VocabDeckUploadRequest(
        **vocab_payload(
            cards=[dict(vocab_payload()["cards"][0], local_card_id=i) for i in (1, 2, 3)]
        )
    )

    def failing_commit() -> None:
        raise RuntimeError("simulated commit failure")

    monkeypatch.setattr(db_session, "commit", failing_commit)

    with pytest.raises(RuntimeError, match="simulated commit failure"):
        publish_service.upsert_vocab_deck(db_session, account, local_deck_id=1, body=body)

    monkeypatch.undo()  # commitを本物に戻す
    db_session.rollback()  # flushされていない未コミットのadd/deleteを破棄する

    from app.models.snapshot_vocab import PublishedVocabDeck

    chunks = db_session.query(PublishedVocabDeck).filter_by(local_deck_id=1).all()
    assert chunks == []
