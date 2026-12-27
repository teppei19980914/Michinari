"""単語帳カードへの回答APIの統合テスト（開発Todo_Web版問題集・ガント充実_v1.0 単位B、
D-2・D-3・D-7・D-18・D-21）。

冪等性・集計の更新・CSRF・認可境界を検証する（旧`test_quiz_answer_api.py`を作り直し。
正誤はビューア側で既に判定済みの値をそのまま受け取る設計のため、旧テストにあった
「情報漏洩チェック（正解番号・解説を含めない）」は対象外、`app/schemas/vocab_quiz.py`の
docstring参照）。
"""

from app.constants.security import CSRF_HEADER_NAME
from tests.publish_helpers import bearer_header, create_and_login, issue_api_token, publish_full_set


def _answer_path(client) -> str:
    deck_id = client.get("/api/v1/view/vocab-decks").json()[0]["id"]
    return f"/api/v1/view/vocab/{deck_id}/cards/1/answer"


# ---- 正常系 --------------------------------------------------------------------


def test_answering_correctly_updates_stats(client):
    csrf = create_and_login(client, "alice")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)

    response = client.post(
        _answer_path(client),
        json={"chosen_index": 0, "is_correct": True, "client_answer_uuid": "uuid-correct-1"},
        headers={CSRF_HEADER_NAME: csrf},
    )

    assert response.status_code == 200, response.text
    assert response.json() == {"answered_count": 1, "correct_count": 1}


def test_answering_incorrectly_updates_stats(client):
    csrf = create_and_login(client, "bob")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)

    response = client.post(
        _answer_path(client),
        json={"chosen_index": 1, "is_correct": False, "client_answer_uuid": "uuid-wrong-1"},
        headers={CSRF_HEADER_NAME: csrf},
    )

    assert response.status_code == 200
    assert response.json() == {"answered_count": 1, "correct_count": 0}


def test_answering_twice_with_same_client_uuid_is_idempotent(client):
    csrf = create_and_login(client, "carol")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)
    body = {"chosen_index": 0, "is_correct": True, "client_answer_uuid": "uuid-retry-1"}

    first = client.post(_answer_path(client), json=body, headers={CSRF_HEADER_NAME: csrf})
    second = client.post(_answer_path(client), json=body, headers={CSRF_HEADER_NAME: csrf})

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json() == {"answered_count": 1, "correct_count": 1}

    from app.database import session_scope
    from app.models.published_vocab_answer_record import PublishedVocabAnswerRecord

    with session_scope() as session:
        count = (
            session.query(PublishedVocabAnswerRecord)
            .filter(PublishedVocabAnswerRecord.client_answer_uuid == "uuid-retry-1")
            .count()
        )
    assert count == 1


def test_multiple_answers_for_the_same_card_accumulate(client):
    csrf = create_and_login(client, "dave")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)
    path = _answer_path(client)

    client.post(
        path,
        json={"chosen_index": 0, "is_correct": True, "client_answer_uuid": "uuid-1"},
        headers={CSRF_HEADER_NAME: csrf},
    )
    response = client.post(
        path,
        json={"chosen_index": 1, "is_correct": False, "client_answer_uuid": "uuid-2"},
        headers={CSRF_HEADER_NAME: csrf},
    )

    assert response.json() == {"answered_count": 2, "correct_count": 1}


# ---- 異常系・不正入力 ---------------------------------------------------------


def test_answering_nonexistent_card_is_rejected(client):
    csrf = create_and_login(client, "erin")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)
    deck_id = client.get("/api/v1/view/vocab-decks").json()[0]["id"]

    response = client.post(
        f"/api/v1/view/vocab/{deck_id}/cards/999999/answer",
        json={"chosen_index": 0, "is_correct": True, "client_answer_uuid": "uuid-nonexistent"},
        headers={CSRF_HEADER_NAME: csrf},
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_answering_nonexistent_deck_is_rejected(client):
    csrf = create_and_login(client, "frank")

    response = client.post(
        "/api/v1/view/vocab/999999/cards/1/answer",
        json={"chosen_index": 0, "is_correct": True, "client_answer_uuid": "uuid-no-deck"},
        headers={CSRF_HEADER_NAME: csrf},
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_answering_with_out_of_range_chosen_index_is_rejected(client):
    csrf = create_and_login(client, "grace")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)

    response = client.post(
        _answer_path(client),
        json={"chosen_index": 9, "is_correct": True, "client_answer_uuid": "uuid-out-of-range"},
        headers={CSRF_HEADER_NAME: csrf},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_answering_after_unpublish_vocab_is_rejected(client):
    csrf = create_and_login(client, "heidi")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)
    path = _answer_path(client)

    client.delete("/api/v1/publish/vocab/1", headers=bearer_header(token))

    response = client.post(
        path,
        json={"chosen_index": 0, "is_correct": True, "client_answer_uuid": "uuid-after-unpublish"},
        headers={CSRF_HEADER_NAME: csrf},
    )

    assert response.status_code == 404


# ---- 認可境界（D-21、IDOR） ---------------------------------------------------


def test_answering_other_accounts_deck_is_rejected(client):
    csrf_a = create_and_login(client, "ivan")
    token_a = issue_api_token(client, csrf_a)
    publish_full_set(client, token_a)
    path = _answer_path(client)

    csrf_b = create_and_login(client, "judy")

    response = client.post(
        path,
        json={"chosen_index": 0, "is_correct": True, "client_answer_uuid": "uuid-cross-account"},
        headers={CSRF_HEADER_NAME: csrf_b},
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_answering_with_client_answer_uuid_already_used_by_other_account_is_rejected(client):
    csrf_a = create_and_login(client, "karl")
    token_a = issue_api_token(client, csrf_a)
    publish_full_set(client, token_a, local_goal_id=1, local_deck_id=1)
    path_a = _answer_path(client)
    client.post(
        path_a,
        json={
            "chosen_index": 0,
            "is_correct": True,
            "client_answer_uuid": "uuid-shared-across-accounts",
        },
        headers={CSRF_HEADER_NAME: csrf_a},
    )

    csrf_b = create_and_login(client, "leo")
    token_b = issue_api_token(client, csrf_b)
    publish_full_set(client, token_b, local_goal_id=2, local_deck_id=2)
    path_b = _answer_path(client)

    response = client.post(
        path_b,
        json={
            "chosen_index": 0,
            "is_correct": True,
            "client_answer_uuid": "uuid-shared-across-accounts",
        },
        headers={CSRF_HEADER_NAME: csrf_b},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "DUPLICATE_CLIENT_ANSWER_UUID"


# ---- 認証突破試行（セッション・CSRF） -----------------------------------------


def test_answering_without_session_is_rejected(client):
    response = client.post(
        "/api/v1/view/vocab/1/cards/1/answer",
        json={"chosen_index": 0, "is_correct": True, "client_answer_uuid": "uuid-no-session"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "SESSION_REQUIRED"


def test_answering_without_csrf_header_is_rejected(client):
    csrf = create_and_login(client, "mia")
    token = issue_api_token(client, csrf)
    publish_full_set(client, token)

    response = client.post(
        _answer_path(client),
        json={"chosen_index": 0, "is_correct": True, "client_answer_uuid": "uuid-no-csrf"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "CSRF_TOKEN_INVALID"
