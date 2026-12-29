"""閲覧API（ガント・単語帳・問題集カード一覧）の統合テスト（開発Todo_Web公開_v1.0 単位2。
開発Todo_Web版問題集・ガント充実_v1.0 単位Bでカード一覧まわりを作り直し）。

認可境界（IDOR）・公開停止後の挙動・絞り込み（D-4）を中心に検証する。
"""

from app.constants.security import CSRF_HEADER_NAME
from tests.publish_helpers import (
    bearer_header,
    create_and_login,
    gantt_payload,
    issue_api_token,
    publish_full_set,
    vocab_card,
    vocab_payload,
)

# ---- 正常系 ------------------------------------------------------------------


def test_view_goals_and_gantt_detail_round_trips_uploaded_content(client):
    csrf = create_and_login(client, "alice")
    token = issue_api_token(client, csrf)
    client.put("/api/v1/publish/gantt/1", json=gantt_payload("資格A"), headers=bearer_header(token))

    goals = client.get("/api/v1/view/goals").json()
    assert len(goals) == 1
    assert goals[0]["goal_name"] == "資格A"

    detail = client.get(f"/api/v1/view/gantt/{goals[0]['id']}").json()
    assert detail["local_goal_id"] == 1
    assert detail["items"][0]["title"] == "第1章"
    assert detail["columns"][0]["name"] == "メモ"
    assert detail["cells"][0]["value"] == "進捗良好"


def test_view_gantt_detail_round_trips_holidays(client):
    """単位3：公開時に同梱した祝日の個別日付が、閲覧時にそのまま返ること。"""
    csrf = create_and_login(client, "alice2")
    token = issue_api_token(client, csrf)
    holidays = ["2026-01-01", "2026-01-12"]
    client.put(
        "/api/v1/publish/gantt/1",
        json=gantt_payload("資格A", holidays=holidays),
        headers=bearer_header(token),
    )

    snapshot_id = client.get("/api/v1/view/goals").json()[0]["id"]
    detail = client.get(f"/api/v1/view/gantt/{snapshot_id}").json()

    assert detail["holidays"] == holidays


def test_view_gantt_detail_defaults_holidays_to_empty_list_when_omitted(client):
    """既存ペイロード（`holidays`キー無し）が無改修で通り、既定値が空リストになること
    （単位2からの既存契約を壊さないことの回帰確認）。"""
    csrf = create_and_login(client, "alice3")
    token = issue_api_token(client, csrf)
    client.put("/api/v1/publish/gantt/1", json=gantt_payload("資格A"), headers=bearer_header(token))

    snapshot_id = client.get("/api/v1/view/goals").json()[0]["id"]
    detail = client.get(f"/api/v1/view/gantt/{snapshot_id}").json()

    assert detail["holidays"] == []


def test_view_vocab_decks_and_detail_round_trips_uploaded_content(client):
    csrf = create_and_login(client, "bob")
    token = issue_api_token(client, csrf)
    client.put(
        "/api/v1/publish/vocab/1", json=vocab_payload("英単語"), headers=bearer_header(token)
    )

    decks = client.get("/api/v1/view/vocab-decks").json()
    assert len(decks) == 1
    assert decks[0]["deck_name"] == "英単語"
    assert decks[0]["card_count"] == 1

    detail = client.get(f"/api/v1/view/vocab/{decks[0]['id']}").json()
    assert detail["cards"][0]["term"] == "apple"


def test_view_cards_with_stats_round_trips_uploaded_cards(client):
    csrf = create_and_login(client, "carol")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)
    deck_id = client.get("/api/v1/view/vocab-decks").json()[0]["id"]

    cards = client.get(f"/api/v1/view/vocab/{deck_id}/cards-with-stats").json()["cards"]

    assert len(cards) == 1
    assert cards[0]["term"] == "apple"
    assert cards[0]["answered_count"] == 0
    assert cards[0]["correct_count"] == 0


# ---- 絞り込み（開発Todo_Web版問題集・ガント充実_v1.0 D-4） --------------------


def test_cards_with_stats_checked_filter_only_returns_checked_cards(client):
    csrf = create_and_login(client, "dave")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)
    cards = [vocab_card(1, is_checked=True), vocab_card(2, is_checked=False)]
    client.put("/api/v1/publish/vocab/1", json=vocab_payload(cards=cards), headers=headers)
    deck_id = client.get("/api/v1/view/vocab-decks").json()[0]["id"]

    response = client.get(f"/api/v1/view/vocab/{deck_id}/cards-with-stats?filter=CHECKED")

    cards_out = response.json()["cards"]
    assert len(cards_out) == 1
    assert cards_out[0]["local_card_id"] == 1


def test_cards_with_stats_card_type_filter_only_returns_matching_cards(client):
    csrf = create_and_login(client, "dave2")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)
    cards = [
        vocab_card(1, card_type="TERM"),
        vocab_card(2, card_type="SITUATION", situation_text="状況"),
    ]
    client.put("/api/v1/publish/vocab/1", json=vocab_payload(cards=cards), headers=headers)
    deck_id = client.get("/api/v1/view/vocab-decks").json()[0]["id"]

    response = client.get(f"/api/v1/view/vocab/{deck_id}/cards-with-stats?card_type=SITUATION")

    cards_out = response.json()["cards"]
    assert len(cards_out) == 1
    assert cards_out[0]["local_card_id"] == 2


# ---- 分割保存の統合表示（D-42） ------------------------------------------------


def test_vocab_deck_split_into_chunks_is_shown_as_a_single_deck(client, monkeypatch):
    """D-42：カード数が上限を超えてチャンク分割保存されても、閲覧APIでは1つの単語帳として
    一覧・詳細・出題（cards-with-stats）に全カードが統合表示される。
    """
    csrf = create_and_login(client, "nina")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)
    monkeypatch.setenv("PUBLISH_MAX_VOCAB_CARDS", "1")
    cards = [
        vocab_card(1, term="apple"),
        vocab_card(2, term="banana"),
        vocab_card(3, term="cherry"),
    ]
    client.put("/api/v1/publish/vocab/1", json=vocab_payload(cards=cards), headers=headers)

    decks = client.get("/api/v1/view/vocab-decks").json()
    assert len(decks) == 1
    assert decks[0]["card_count"] == 3
    deck_id = decks[0]["id"]

    detail = client.get(f"/api/v1/view/vocab/{deck_id}").json()
    assert sorted(card["term"] for card in detail["cards"]) == ["apple", "banana", "cherry"]

    with_stats = client.get(f"/api/v1/view/vocab/{deck_id}/cards-with-stats").json()["cards"]
    assert len(with_stats) == 3


def test_answer_accuracy_is_aggregated_across_chunks_after_republish(client, monkeypatch):
    """D-43：正答率集計は`account_id + local_card_id`ベース。再公開でチャンク構成が変わり
    カードが別のチャンク行（`vocab_deck_snapshot_id`）へ移動しても、回答実績は保持される。
    """
    csrf = create_and_login(client, "oscar")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)

    # 1枚だけ公開して正答率を記録する（1チャンクのみ）。
    client.put(
        "/api/v1/publish/vocab/1",
        json=vocab_payload(cards=[vocab_card(1)]),
        headers=headers,
    )
    deck_id = client.get("/api/v1/view/vocab-decks").json()[0]["id"]
    client.post(
        f"/api/v1/view/vocab/{deck_id}/cards/1/answer",
        json={"chosen_index": 0, "is_correct": True, "client_answer_uuid": "uuid-before-split"},
        headers={CSRF_HEADER_NAME: csrf},
    )

    # 上限を1件にしてカード2枚で再公開すると、カード1は従来と別のチャンク行に入りうる。
    monkeypatch.setenv("PUBLISH_MAX_VOCAB_CARDS", "1")
    client.put(
        "/api/v1/publish/vocab/1",
        json=vocab_payload(cards=[vocab_card(1), vocab_card(2)]),
        headers=headers,
    )

    new_deck_id = client.get("/api/v1/view/vocab-decks").json()[0]["id"]
    with_stats = client.get(f"/api/v1/view/vocab/{new_deck_id}/cards-with-stats").json()["cards"]
    card_1_stats = next(card for card in with_stats if card["local_card_id"] == 1)
    assert card_1_stats["answered_count"] == 1
    assert card_1_stats["correct_count"] == 1


def test_cards_with_stats_unknown_filter_is_rejected(client):
    csrf = create_and_login(client, "dave3")
    token = issue_api_token(client, csrf)
    client.put("/api/v1/publish/vocab/1", json=vocab_payload(), headers=bearer_header(token))
    deck_id = client.get("/api/v1/view/vocab-decks").json()[0]["id"]

    response = client.get(f"/api/v1/view/vocab/{deck_id}/cards-with-stats?filter=BOGUS")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


# ---- 認可境界（D-21、IDOR） ---------------------------------------------------


def test_viewing_other_accounts_gantt_snapshot_is_rejected(client):
    csrf_a = create_and_login(client, "erin")
    token_a = issue_api_token(client, csrf_a)
    client.put("/api/v1/publish/gantt/1", json=gantt_payload(), headers=bearer_header(token_a))
    snapshot_id = client.get("/api/v1/view/goals").json()[0]["id"]

    create_and_login(client, "frank")

    response = client.get(f"/api/v1/view/gantt/{snapshot_id}")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_viewing_other_accounts_vocab_deck_is_rejected(client):
    csrf_a = create_and_login(client, "grace")
    token_a = issue_api_token(client, csrf_a)
    client.put("/api/v1/publish/vocab/1", json=vocab_payload(), headers=bearer_header(token_a))
    deck_id = client.get("/api/v1/view/vocab-decks").json()[0]["id"]

    create_and_login(client, "heidi")

    response = client.get(f"/api/v1/view/vocab/{deck_id}")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_viewing_other_accounts_cards_with_stats_is_rejected(client):
    csrf_a = create_and_login(client, "ivan")
    token_a = issue_api_token(client, csrf_a)
    publish_full_set(client, token_a)
    deck_id = client.get("/api/v1/view/vocab-decks").json()[0]["id"]

    create_and_login(client, "judy")

    response = client.get(f"/api/v1/view/vocab/{deck_id}/cards-with-stats")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


# ---- 公開停止後の挙動 ---------------------------------------------------------


def test_after_unpublish_gantt_view_returns_404(client):
    csrf = create_and_login(client, "karl")
    token = issue_api_token(client, csrf)
    client.put("/api/v1/publish/gantt/1", json=gantt_payload(), headers=bearer_header(token))
    snapshot_id = client.get("/api/v1/view/goals").json()[0]["id"]
    client.delete("/api/v1/publish/gantt/1", headers=bearer_header(token))

    response = client.get(f"/api/v1/view/gantt/{snapshot_id}")

    assert response.status_code == 404


def test_after_unpublish_vocab_view_returns_404(client):
    csrf = create_and_login(client, "leo")
    token = issue_api_token(client, csrf)
    client.put("/api/v1/publish/vocab/1", json=vocab_payload(), headers=bearer_header(token))
    deck_id = client.get("/api/v1/view/vocab-decks").json()[0]["id"]
    client.delete("/api/v1/publish/vocab/1", headers=bearer_header(token))

    response = client.get(f"/api/v1/view/vocab/{deck_id}")

    assert response.status_code == 404


# ---- 認証突破試行 -------------------------------------------------------------


def test_viewing_goals_without_session_is_rejected(client):
    response = client.get("/api/v1/view/goals")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "SESSION_REQUIRED"


def test_viewing_vocab_decks_without_session_is_rejected(client):
    response = client.get("/api/v1/view/vocab-decks")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "SESSION_REQUIRED"
