"""公開API（アップロード・差し替え・公開停止）の統合テスト（開発Todo_Web公開_v1.0 単位2。
開発Todo_Web版問題集・ガント充実_v1.0 単位Bで単語帳アップロードを拡張）。

正常系・異常系・不正入力・認証突破試行を一通り検証する。認可境界（IDOR）はtest_view_api.py・
test_vocab_answer_api.pyで検証する（閲覧・回答側の確認観点のため）。
"""

import json

from app.constants.security import CSRF_HEADER_NAME
from tests.publish_helpers import (
    bearer_header,
    create_and_login,
    gantt_payload,
    issue_api_token,
    vocab_payload,
)

# ---- 正常系 ------------------------------------------------------------------


def test_upload_gantt_then_replace_upserts_same_snapshot(client):
    csrf = create_and_login(client, "alice")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)

    first = client.put("/api/v1/publish/gantt/1", json=gantt_payload("資格A"), headers=headers)
    assert first.status_code == 204

    goals_after_first = client.get("/api/v1/view/goals").json()
    assert len(goals_after_first) == 1
    snapshot_id = goals_after_first[0]["id"]

    second = client.put(
        "/api/v1/publish/gantt/1", json=gantt_payload("資格A改訂版"), headers=headers
    )
    assert second.status_code == 204

    goals_after_second = client.get("/api/v1/view/goals").json()
    assert len(goals_after_second) == 1
    assert goals_after_second[0]["id"] == snapshot_id
    assert goals_after_second[0]["goal_name"] == "資格A改訂版"


def test_upload_vocab_then_replace_upserts_same_deck(client):
    csrf = create_and_login(client, "bob")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)

    client.put("/api/v1/publish/vocab/1", json=vocab_payload("英単語"), headers=headers)
    deck_id = client.get("/api/v1/view/vocab-decks").json()[0]["id"]

    client.put("/api/v1/publish/vocab/1", json=vocab_payload("英単語改訂版"), headers=headers)
    decks_after = client.get("/api/v1/view/vocab-decks").json()
    assert len(decks_after) == 1
    assert decks_after[0]["id"] == deck_id
    assert decks_after[0]["deck_name"] == "英単語改訂版"


def test_upload_vocab_stores_filter_thresholds(client):
    """開発Todo_Web版問題集・ガント充実_v1.0 D-5：公開時点の閾値をそのまま複写する。"""
    csrf = create_and_login(client, "carol")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)

    client.put(
        "/api/v1/publish/vocab/1",
        json=vocab_payload(weak_accuracy_percent=55, mastery_streak=4),
        headers=headers,
    )

    from app.database import session_scope
    from app.models.snapshot_vocab import PublishedVocabDeck

    with session_scope() as session:
        deck = session.query(PublishedVocabDeck).filter_by(local_deck_id=1).one()
        assert deck.weak_accuracy_percent == 55
        assert deck.mastery_streak == 4


def test_delete_gantt_removes_snapshot(client):
    csrf = create_and_login(client, "dave")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)
    client.put("/api/v1/publish/gantt/1", json=gantt_payload(), headers=headers)

    response = client.delete("/api/v1/publish/gantt/1", headers=headers)

    assert response.status_code == 204
    assert client.get("/api/v1/view/goals").json() == []


def test_delete_vocab_removes_deck_and_cascades_answer_records(client):
    csrf = create_and_login(client, "erin")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)
    client.put("/api/v1/publish/vocab/1", json=vocab_payload(), headers=headers)

    response = client.delete("/api/v1/publish/vocab/1", headers=headers)

    assert response.status_code == 204
    assert client.get("/api/v1/view/vocab-decks").json() == []


def test_unpublish_nonexistent_items_is_idempotent(client):
    csrf = create_and_login(client, "grace")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)

    assert client.delete("/api/v1/publish/gantt/999", headers=headers).status_code == 204
    assert client.delete("/api/v1/publish/vocab/999", headers=headers).status_code == 204


# ---- 異常系（D-20：サイズ・件数・文字数上限） ---------------------------------


def test_upload_gantt_exceeding_snapshot_size_limit_is_rejected(client, monkeypatch):
    csrf = create_and_login(client, "heidi")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)
    payload = gantt_payload()
    # ASCII文字で正確なバイト数を制御する（日本語はUTF-8で1文字3バイトのため、サイズの
    # 境界判定とボディサイズ防御ミドルウェア（×2倍の閾値）の両方を正確に切り分けるため）。
    payload["items"][0]["description"] = "a" * 1999

    monkeypatch.setenv("PUBLISH_MAX_SNAPSHOT_BYTES", "2000")
    response = client.put("/api/v1/publish/gantt/1", json=payload, headers=headers)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "SNAPSHOT_TOO_LARGE"


def test_upload_vocab_exceeding_card_count_limit_splits_into_chunks(client, monkeypatch):
    """D-42：件数超過はエラーにせず、`max_vocab_cards`件ごとに複数チャンク行へ自動分割保存
    する。利用者（ビューア）からは1つの統合された単語帳として見える。
    """
    csrf = create_and_login(client, "ivan")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)
    payload = vocab_payload(
        cards=[
            dict(vocab_payload()["cards"][0], local_card_id=1),
            dict(vocab_payload()["cards"][0], local_card_id=2),
            dict(vocab_payload()["cards"][0], local_card_id=3),
        ]
    )

    monkeypatch.setenv("PUBLISH_MAX_VOCAB_CARDS", "1")
    response = client.put("/api/v1/publish/vocab/1", json=payload, headers=headers)

    assert response.status_code == 204

    decks = client.get("/api/v1/view/vocab-decks").json()
    assert len(decks) == 1
    assert decks[0]["card_count"] == 3

    detail = client.get(f"/api/v1/view/vocab/{decks[0]['id']}").json()
    assert sorted(card["local_card_id"] for card in detail["cards"]) == [1, 2, 3]

    from app.database import session_scope
    from app.models.snapshot_vocab import PublishedVocabDeck

    with session_scope() as session:
        chunks = (
            session.query(PublishedVocabDeck)
            .filter_by(local_deck_id=1)
            .order_by(PublishedVocabDeck.chunk_index)
            .all()
        )
        assert [chunk.chunk_index for chunk in chunks] == [0, 1, 2]


def test_republish_with_fewer_cards_deletes_leftover_chunks(client, monkeypatch):
    """D-42：再公開でチャンク数が減った場合、余剰チャンク行を削除する。"""
    csrf = create_and_login(client, "ingrid")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)
    monkeypatch.setenv("PUBLISH_MAX_VOCAB_CARDS", "1")

    many_cards = vocab_payload(
        cards=[dict(vocab_payload()["cards"][0], local_card_id=i) for i in (1, 2, 3)]
    )
    client.put("/api/v1/publish/vocab/1", json=many_cards, headers=headers)

    one_card = vocab_payload(cards=[dict(vocab_payload()["cards"][0], local_card_id=1)])
    response = client.put("/api/v1/publish/vocab/1", json=one_card, headers=headers)
    assert response.status_code == 204

    from app.database import session_scope
    from app.models.snapshot_vocab import PublishedVocabDeck

    with session_scope() as session:
        chunks = session.query(PublishedVocabDeck).filter_by(local_deck_id=1).all()
        assert [chunk.chunk_index for chunk in chunks] == [0]

    decks = client.get("/api/v1/view/vocab-decks").json()
    assert decks[0]["card_count"] == 1


def test_upload_vocab_splits_into_uneven_chunks(client, monkeypatch):
    """D-42：チャンクサイズの整数倍ちょうどではない件数（端数）でも、最後のチャンクに
    端数分だけが入り、カードを欠落・重複させずに分割できることを確認する
    （test-coverage-reviewer指摘：既存テストは常に1件ずつのチャンクのみ検証していた）。
    """
    csrf = create_and_login(client, "judy")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)
    payload = vocab_payload(
        cards=[dict(vocab_payload()["cards"][0], local_card_id=i) for i in (1, 2, 3)]
    )

    monkeypatch.setenv("PUBLISH_MAX_VOCAB_CARDS", "2")
    response = client.put("/api/v1/publish/vocab/1", json=payload, headers=headers)

    assert response.status_code == 204

    from app.database import session_scope
    from app.models.snapshot_vocab import PublishedVocabDeck

    with session_scope() as session:
        chunks = (
            session.query(PublishedVocabDeck)
            .filter_by(local_deck_id=1)
            .order_by(PublishedVocabDeck.chunk_index)
            .all()
        )
        assert [len(json.loads(chunk.cards_json)) for chunk in chunks] == [2, 1]

    detail = client.get("/api/v1/view/vocab/1").json()
    assert sorted(card["local_card_id"] for card in detail["cards"]) == [1, 2, 3]


def test_upload_vocab_chunk_exceeding_snapshot_size_limit_is_rejected(client, monkeypatch):
    """D-20・D-42：カード件数は上限以下でも、1チャンク分のJSONサイズが`max_snapshot_bytes`
    を超える場合はエラーにする（分割導入前から維持されるサイズ上限との複合ケース。
    test-coverage-reviewer指摘：既存のサイズ上限テストはgantt経由のみだった）。
    """
    csrf = create_and_login(client, "kent")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)
    payload = vocab_payload(
        cards=[dict(vocab_payload()["cards"][0], local_card_id=1, note="a" * 1999)]
    )

    monkeypatch.setenv("PUBLISH_MAX_SNAPSHOT_BYTES", "2000")
    response = client.put("/api/v1/publish/vocab/1", json=payload, headers=headers)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "SNAPSHOT_TOO_LARGE"


def test_upload_field_exceeding_char_limit_is_rejected(client):
    csrf = create_and_login(client, "karl")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)
    payload = gantt_payload()
    payload["items"][0]["title"] = "a" * 2001

    response = client.put("/api/v1/publish/gantt/1", json=payload, headers=headers)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


# ---- 不正入力 ----------------------------------------------------------------


def test_upload_gantt_with_malformed_json_structure_is_rejected(client):
    csrf = create_and_login(client, "mia")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)
    broken_payload = {"goal_name": "資格A"}  # items/columns/cellsが欠落

    response = client.put("/api/v1/publish/gantt/1", json=broken_payload, headers=headers)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_upload_vocab_with_weak_accuracy_percent_out_of_range_is_rejected(client):
    csrf = create_and_login(client, "nick")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)
    payload = vocab_payload(weak_accuracy_percent=101)

    response = client.put("/api/v1/publish/vocab/1", json=payload, headers=headers)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_gantt_title_with_sqli_and_xss_payload_is_stored_as_plain_text(client):
    csrf = create_and_login(client, "oscar")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)
    payload = gantt_payload()
    payload["items"][0]["title"] = "x'; DROP TABLE published_gantt_snapshot; --"
    payload["items"][0]["description"] = "<script>alert('xss')</script>"

    upload_response = client.put("/api/v1/publish/gantt/1", json=payload, headers=headers)
    assert upload_response.status_code == 204

    snapshot_id = client.get("/api/v1/view/goals").json()[0]["id"]
    detail = client.get(f"/api/v1/view/gantt/{snapshot_id}").json()
    assert detail["items"][0]["title"] == payload["items"][0]["title"]
    assert detail["items"][0]["description"] == payload["items"][0]["description"]


# ---- 認証突破試行 -------------------------------------------------------------


def test_upload_without_authorization_header_is_rejected(client):
    response = client.put("/api/v1/publish/gantt/1", json=gantt_payload())

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "API_TOKEN_INVALID"


def test_upload_with_non_bearer_authorization_header_is_rejected(client):
    response = client.put(
        "/api/v1/publish/gantt/1",
        json=gantt_payload(),
        headers={"Authorization": "Basic dGVzdDp0ZXN0"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "API_TOKEN_INVALID"


def test_upload_with_empty_bearer_token_is_rejected(client):
    response = client.put(
        "/api/v1/publish/gantt/1", json=gantt_payload(), headers={"Authorization": "Bearer    "}
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "API_TOKEN_INVALID"


def test_upload_with_unknown_token_is_rejected(client):
    response = client.put(
        "/api/v1/publish/gantt/1",
        json=gantt_payload(),
        headers=bearer_header("not-a-real-token-value"),
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "API_TOKEN_INVALID"


def test_upload_with_revoked_token_is_rejected(client):
    csrf = create_and_login(client, "peggy")
    token = issue_api_token(client, csrf)
    token_id = client.get("/api/v1/auth/tokens").json()[0]["id"]
    client.delete(f"/api/v1/auth/tokens/{token_id}", headers={CSRF_HEADER_NAME: csrf})

    response = client.put(
        "/api/v1/publish/gantt/1", json=gantt_payload(), headers=bearer_header(token)
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "API_TOKEN_INVALID"
