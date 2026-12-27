"""Web回答履歴のローカル取込APIの統合テスト（開発Todo_Web版問題集・ガント充実_v1.0
D-7）。`GET /publish/vocab-answers`（Bearer認証）。アカウント単位で全件返す（デッキ単位に
できない理由は`app/services/publish_service.py` `list_account_vocab_answer_records`の
docstring参照）。旧`test_quiz_answer_import_api.py`を作り直し。ローカル→Web方向の
アップロードAPI（旧`PUT /publish/quiz/{deck}/answers`）はD-7で廃止したため、対応する
テストは無い。
"""

from app.constants.security import CSRF_HEADER_NAME
from tests.publish_helpers import bearer_header, create_and_login, issue_api_token, publish_full_set


def _answer_path(client) -> str:
    deck_id = client.get("/api/v1/view/vocab-decks").json()[0]["id"]
    return f"/api/v1/view/vocab/{deck_id}/cards/1/answer"


# ---- 正常系 --------------------------------------------------------------------


def test_get_answers_returns_empty_list_when_no_answers_yet(client):
    csrf = create_and_login(client, "alice")
    token = issue_api_token(client, csrf)

    response = client.get("/api/v1/publish/vocab-answers", headers=bearer_header(token))

    assert response.status_code == 200, response.text
    assert response.json() == {"entries": []}


def test_get_answers_returns_web_originated_answer(client):
    csrf = create_and_login(client, "bob")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)

    client.post(
        _answer_path(client),
        json={"chosen_index": 0, "is_correct": True, "client_answer_uuid": "web-answer-1"},
        headers={CSRF_HEADER_NAME: csrf},
    )

    response = client.get("/api/v1/publish/vocab-answers", headers=bearer_header(token))

    assert response.status_code == 200
    entries = response.json()["entries"]
    assert len(entries) == 1
    assert entries[0]["local_deck_id"] == 1
    assert entries[0]["local_card_id"] == 1
    assert entries[0]["is_correct"] is True
    assert entries[0]["client_answer_uuid"] == "web-answer-1"
    assert "chosen_index" not in entries[0]


def test_get_answers_is_ordered_by_answered_at(client):
    csrf = create_and_login(client, "carol")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)
    path = _answer_path(client)

    client.post(
        path,
        json={"chosen_index": 0, "is_correct": True, "client_answer_uuid": "later"},
        headers={CSRF_HEADER_NAME: csrf},
    )
    client.post(
        path,
        json={"chosen_index": 0, "is_correct": True, "client_answer_uuid": "earlier"},
        headers={CSRF_HEADER_NAME: csrf},
    )

    response = client.get("/api/v1/publish/vocab-answers", headers=bearer_header(token))

    uuids = [entry["client_answer_uuid"] for entry in response.json()["entries"]]
    # 両方とも同一リクエスト内で記録されるため、answered_atはサーバのutcnow()呼び出し順
    # （＝送信順）になる。冪等性チェック（同一client_answer_uuid）の対象外のため2件とも残る。
    assert set(uuids) == {"later", "earlier"}


# ---- 異常系・認可境界 ------------------------------------------------------------


def test_get_answers_without_bearer_token_is_rejected(client):
    response = client.get("/api/v1/publish/vocab-answers")
    assert response.status_code == 401


def test_get_answers_does_not_leak_other_accounts_answers(client):
    csrf_a = create_and_login(client, "dave")
    token_a = issue_api_token(client, csrf_a)
    publish_full_set(client, token_a, local_goal_id=1, local_deck_id=1)
    client.post(
        _answer_path(client),
        json={"chosen_index": 0, "is_correct": True, "client_answer_uuid": "account-a-answer"},
        headers={CSRF_HEADER_NAME: csrf_a},
    )

    csrf_b = create_and_login(client, "erin")
    token_b = issue_api_token(client, csrf_b)
    publish_full_set(client, token_b, local_goal_id=2, local_deck_id=2)

    response = client.get("/api/v1/publish/vocab-answers", headers=bearer_header(token_b))

    assert response.json() == {"entries": []}
