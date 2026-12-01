"""Web回答履歴のローカル取込APIの統合テスト（開発Todo_Web公開_v1.0 単位5）。

`GET /publish/quiz/answers`（Bearer認証）。アカウント単位で全件返す（デッキ単位にできない
理由は`app/services/publish_service.py` `list_account_answer_records`のdocstring参照）。
"""

from app.constants.security import CSRF_HEADER_NAME
from tests.publish_helpers import (
    bearer_header,
    create_and_login,
    issue_api_token,
    publish_full_set,
    quiz_payload,
)


def _published_question_id(client) -> int:
    deck_id = client.get("/api/v1/view/vocab-decks").json()[0]["id"]
    return client.get(f"/api/v1/view/vocab/{deck_id}/quiz").json()[0]["id"]


# ---- 正常系 --------------------------------------------------------------------


def test_get_answers_returns_empty_list_when_no_answers_yet(client):
    csrf = create_and_login(client, "alice")
    token = issue_api_token(client, csrf)

    response = client.get("/api/v1/publish/quiz/answers", headers=bearer_header(token))

    assert response.status_code == 200, response.text
    assert response.json() == {"entries": []}


def test_get_answers_returns_web_originated_answer(client):
    csrf = create_and_login(client, "bob")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)
    question_id = _published_question_id(client)

    client.post(
        f"/api/v1/view/quiz/{question_id}/answer",
        json={"chosen_index": 0, "client_answer_uuid": "web-answer-1"},
        headers={CSRF_HEADER_NAME: csrf},
    )

    response = client.get("/api/v1/publish/quiz/answers", headers=bearer_header(token))

    assert response.status_code == 200
    entries = response.json()["entries"]
    assert len(entries) == 1
    assert entries[0]["local_question_id"] == 1
    assert entries[0]["is_correct"] is True
    assert entries[0]["client_answer_uuid"] == "web-answer-1"
    assert "chosen_index" not in entries[0]


def test_get_answers_also_returns_locally_uploaded_answers(client):
    """ローカル側がアップロードした行（`PUT .../answers`）も、同じ`quiz_answer_record`
    テーブルから区別せず返る。ローカル側は既に同じuuidで保存済みのため自然に除外する
    （`publish_answer_import_service.py`のdocstring参照、本APIの責務ではない）。
    """
    csrf = create_and_login(client, "carol")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)
    client.put(
        "/api/v1/publish/quiz/1/answers",
        json={
            "entries": [
                {
                    "local_question_id": 1,
                    "chosen_index": 0,
                    "is_correct": True,
                    "answered_at": "2026-11-29T09:00:00",
                    "client_answer_uuid": "local-upload-1",
                }
            ]
        },
        headers=bearer_header(token),
    )

    response = client.get("/api/v1/publish/quiz/answers", headers=bearer_header(token))

    entries = response.json()["entries"]
    assert len(entries) == 1
    assert entries[0]["client_answer_uuid"] == "local-upload-1"


def test_get_answers_is_ordered_by_answered_at(client):
    csrf = create_and_login(client, "dave")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)
    headers = bearer_header(token)
    client.put(
        "/api/v1/publish/quiz/1/answers",
        json={
            "entries": [
                {
                    "local_question_id": 1,
                    "chosen_index": 0,
                    "is_correct": True,
                    "answered_at": "2026-11-29T12:00:00",
                    "client_answer_uuid": "later",
                },
                {
                    "local_question_id": 1,
                    "chosen_index": 0,
                    "is_correct": True,
                    "answered_at": "2026-11-29T09:00:00",
                    "client_answer_uuid": "earlier",
                },
            ]
        },
        headers=headers,
    )

    response = client.get("/api/v1/publish/quiz/answers", headers=headers)

    uuids = [entry["client_answer_uuid"] for entry in response.json()["entries"]]
    assert uuids == ["earlier", "later"]


def test_get_answers_for_replaced_question_still_returns_history(client):
    """差し替え（`PUT /publish/quiz/{deck_id}`の再送）で`published_quiz_question`が
    消え`question_id`がSET NULLされても、`local_question_id`で履歴自体は返せる
    （`QuizAnswerRecord`モデルのdocstring参照）。
    """
    csrf = create_and_login(client, "erin")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)
    question_id = _published_question_id(client)
    client.post(
        f"/api/v1/view/quiz/{question_id}/answer",
        json={"chosen_index": 0, "client_answer_uuid": "before-replace"},
        headers={CSRF_HEADER_NAME: csrf},
    )

    # 同じ単語帳デッキ・同じlocal_question_idで問題を差し替える（単位2設計：削除＋再作成）。
    client.put(
        "/api/v1/publish/quiz/1",
        json=quiz_payload(local_question_id=1),
        headers=bearer_header(token),
    )

    response = client.get("/api/v1/publish/quiz/answers", headers=bearer_header(token))

    entries = response.json()["entries"]
    assert len(entries) == 1
    assert entries[0]["client_answer_uuid"] == "before-replace"
    assert entries[0]["local_question_id"] == 1


# ---- 異常系・認可境界 ------------------------------------------------------------


def test_get_answers_without_bearer_token_is_rejected(client):
    response = client.get("/api/v1/publish/quiz/answers")
    assert response.status_code == 401


def test_get_answers_does_not_leak_other_accounts_answers(client):
    csrf_a = create_and_login(client, "frank")
    token_a = issue_api_token(client, csrf_a)
    publish_full_set(client, token_a, local_goal_id=1, local_deck_id=1)
    question_id_a = _published_question_id(client)
    client.post(
        f"/api/v1/view/quiz/{question_id_a}/answer",
        json={"chosen_index": 0, "client_answer_uuid": "account-a-answer"},
        headers={CSRF_HEADER_NAME: csrf_a},
    )

    csrf_b = create_and_login(client, "grace")
    token_b = issue_api_token(client, csrf_b)
    publish_full_set(client, token_b, local_goal_id=2, local_deck_id=2)

    response = client.get("/api/v1/publish/quiz/answers", headers=bearer_header(token_b))

    assert response.json() == {"entries": []}
