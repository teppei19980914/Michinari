"""ローカル解答実績のWeb同期APIの統合テスト（開発Todo_Web公開_v1.0 単位4拡張、このセッション
中に追加確定した要件）。`PUT /publish/quiz/{local_deck_id}/answers`（Bearer認証）と、
`GET /view/vocab/{deck_id}/quiz`の`answered_count`・`correct_count`集計を検証する。
"""

import uuid

from app.constants.security import CSRF_HEADER_NAME
from tests.publish_helpers import (
    bearer_header,
    create_and_login,
    issue_api_token,
    publish_full_set,
)


def _published_question(client) -> dict:
    deck_id = client.get("/api/v1/view/vocab-decks").json()[0]["id"]
    return client.get(f"/api/v1/view/vocab/{deck_id}/quiz").json()[0]


def _answer_entry(
    local_question_id: int = 1,
    chosen_index: int = 0,
    is_correct: bool = True,
    client_answer_uuid: str | None = None,
) -> dict:
    return {
        "local_question_id": local_question_id,
        "chosen_index": chosen_index,
        "is_correct": is_correct,
        "answered_at": "2026-11-29T09:00:00",
        "client_answer_uuid": client_answer_uuid or str(uuid.uuid4()),
    }


# ---- 正常系 --------------------------------------------------------------------


def test_uploading_local_answers_updates_stats(client):
    csrf = create_and_login(client, "alice")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)  # correct_choice_index=0 (quiz_payload既定値)
    headers = bearer_header(token)

    entries = [
        _answer_entry(is_correct=True),
        _answer_entry(chosen_index=1, is_correct=False),
    ]
    response = client.put(
        "/api/v1/publish/quiz/1/answers", json={"entries": entries}, headers=headers
    )
    assert response.status_code == 200, response.text
    assert response.json() == {"accepted_count": 2, "skipped_count": 0}

    question = _published_question(client)
    assert question["answered_count"] == 2
    assert question["correct_count"] == 1
    # D-07：ここでも正解番号・解説が含まれないことを確認する（この拡張で崩していないか）。
    assert "correct_choice_index" not in question
    assert "explanation" not in question


def test_local_and_web_answers_are_counted_together(client):
    csrf = create_and_login(client, "bob")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)
    question_id = _published_question(client)["id"]

    client.post(
        f"/api/v1/view/quiz/{question_id}/answer",
        json={"chosen_index": 0, "client_answer_uuid": "web-answer-1"},
        headers={CSRF_HEADER_NAME: csrf},
    )
    client.put(
        "/api/v1/publish/quiz/1/answers",
        json={"entries": [_answer_entry(is_correct=True)]},
        headers=bearer_header(token),
    )

    question = _published_question(client)
    assert question["answered_count"] == 2
    assert question["correct_count"] == 2


def test_uploading_same_client_uuid_twice_is_skipped_the_second_time(client):
    csrf = create_and_login(client, "carol")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)
    headers = bearer_header(token)
    entry = _answer_entry(client_answer_uuid="repeat-uuid-1")

    first = client.put("/api/v1/publish/quiz/1/answers", json={"entries": [entry]}, headers=headers)
    second = client.put(
        "/api/v1/publish/quiz/1/answers", json={"entries": [entry]}, headers=headers
    )

    assert first.json() == {"accepted_count": 1, "skipped_count": 0}
    assert second.json() == {"accepted_count": 0, "skipped_count": 1}
    assert _published_question(client)["answered_count"] == 1


def test_entry_for_unpublished_local_question_id_is_skipped_not_rejected(client):
    """差し替え済み・存在しない`local_question_id`は、全体を失敗させずそのentryだけ
    スキップする（一括アップロードの性質上、部分的な陳腐化は正常なケース）。
    """
    csrf = create_and_login(client, "dave")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)
    headers = bearer_header(token)

    entries = [
        _answer_entry(local_question_id=1, is_correct=True),
        _answer_entry(local_question_id=999, is_correct=True),
    ]
    response = client.put(
        "/api/v1/publish/quiz/1/answers", json={"entries": entries}, headers=headers
    )

    assert response.status_code == 200
    assert response.json() == {"accepted_count": 1, "skipped_count": 1}


# ---- 異常系 --------------------------------------------------------------------


def test_uploading_answers_for_unpublished_deck_is_rejected(client):
    csrf = create_and_login(client, "erin")
    token = issue_api_token(client, csrf)
    headers = bearer_header(token)

    response = client.put(
        "/api/v1/publish/quiz/999/answers",
        json={"entries": [_answer_entry()]},
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VOCAB_DECK_NOT_PUBLISHED"


def test_uploading_answers_without_bearer_token_is_rejected(client):
    response = client.put("/api/v1/publish/quiz/1/answers", json={"entries": [_answer_entry()]})
    assert response.status_code == 401


def test_uploading_answer_with_uuid_already_used_by_another_account_is_skipped(client):
    """`client_answer_uuid`はDB全体でUNIQUE。別アカウントが先に同じ値を使っていた場合、
    事前チェック（自アカウント内のみ検索）では検出できずDB側の一意制約違反
    （`IntegrityError`）で検出する経路（`answer_service.answer_question`と同じ理由）。
    """
    csrf_a = create_and_login(client, "grace")
    token_a = issue_api_token(client, csrf_a)
    publish_full_set(client, token_a, local_goal_id=1, local_deck_id=1)
    client.put(
        "/api/v1/publish/quiz/1/answers",
        json={"entries": [_answer_entry(client_answer_uuid="shared-across-accounts")]},
        headers=bearer_header(token_a),
    )

    csrf_b = create_and_login(client, "heidi")
    token_b = issue_api_token(client, csrf_b)
    publish_full_set(client, token_b, local_goal_id=2, local_deck_id=2)
    response = client.put(
        "/api/v1/publish/quiz/2/answers",
        json={"entries": [_answer_entry(client_answer_uuid="shared-across-accounts")]},
        headers=bearer_header(token_b),
    )

    assert response.status_code == 200
    assert response.json() == {"accepted_count": 0, "skipped_count": 1}


def test_uploading_too_many_answer_entries_is_rejected(client, monkeypatch):
    csrf = create_and_login(client, "frank")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)
    headers = bearer_header(token)

    monkeypatch.setenv("PUBLISH_MAX_ANSWER_UPLOAD_BATCH_SIZE", "1")

    entries = [_answer_entry(), _answer_entry()]
    response = client.put(
        "/api/v1/publish/quiz/1/answers", json={"entries": entries}, headers=headers
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "TOO_MANY_ITEMS"
