"""publish_client_service のテスト（開発Todo_Web公開_v1.0 単位4）。

実際のネットワーク接続は行わず、`httpx.request`/`httpx.get`をモックに差し替える
（publish_serverは別デプロイ単位のためASGI直結のTestClientは使わない、
`backend/app/*`からpublish_server側コードをimportしない方針〈D-12〉と同じ理由）。
"""

import httpx
import pytest

from app.services import publish_client_service as client_service
from app.services.publish_exceptions import (
    PublishAuthenticationFailedError,
    PublishServerError,
    PublishServerUnreachableError,
    PublishTokenInvalidError,
    PublishTooManyItemsError,
    PublishUsernameAlreadyExistsError,
    PublishValidationError,
)

_BASE_URL = "https://publish.example.test"
_TIMEOUT_SECONDS = 5


class _FakeResponse:
    def __init__(self, status_code: int, body: dict | None = None, cookies: dict | None = None):
        self.status_code = status_code
        self._body = body or {}
        self.cookies = cookies or {}

    def json(self) -> dict:
        return self._body


def _patch_request(monkeypatch, response: _FakeResponse, *, capture: dict | None = None):
    def _fake(method, url, **kwargs):
        if capture is not None:
            capture["method"] = method
            capture["url"] = url
            capture["kwargs"] = kwargs
        return response

    monkeypatch.setattr(httpx, "request", _fake)


def _patch_get(monkeypatch, response: _FakeResponse | Exception):
    def _fake(url, **kwargs):
        if isinstance(response, Exception):
            raise response
        return response

    monkeypatch.setattr(httpx, "get", _fake)


# ---- check_reachable -----------------------------------------------------------


def test_check_reachable_returns_true_on_200(monkeypatch):
    _patch_get(monkeypatch, _FakeResponse(200))
    assert client_service.check_reachable(_BASE_URL, _TIMEOUT_SECONDS) is True


def test_check_reachable_returns_false_on_request_error(monkeypatch):
    _patch_get(monkeypatch, httpx.RequestError("boom"))
    assert client_service.check_reachable(_BASE_URL, _TIMEOUT_SECONDS) is False


def test_check_reachable_returns_false_on_error_status(monkeypatch):
    _patch_get(monkeypatch, _FakeResponse(503))
    assert client_service.check_reachable(_BASE_URL, _TIMEOUT_SECONDS) is False


# ---- アカウント作成・ログイン・トークン発行 -------------------------------------


def test_create_account_success(monkeypatch):
    capture = {}
    _patch_request(monkeypatch, _FakeResponse(201), capture=capture)
    client_service.create_account(_BASE_URL, "alice", "password123", _TIMEOUT_SECONDS)
    assert capture["method"] == "POST"
    assert capture["url"] == f"{_BASE_URL}/api/v1/auth/account"
    assert capture["kwargs"]["json"] == {"username": "alice", "password": "password123"}


def test_create_account_username_taken_raises_domain_exception(monkeypatch):
    _patch_request(
        monkeypatch,
        _FakeResponse(400, {"error": {"code": "USERNAME_ALREADY_EXISTS", "message": "taken"}}),
    )
    with pytest.raises(PublishUsernameAlreadyExistsError):
        client_service.create_account(_BASE_URL, "alice", "password123", _TIMEOUT_SECONDS)


def test_login_success_returns_csrf_and_cookie(monkeypatch):
    _patch_request(
        monkeypatch,
        _FakeResponse(
            200,
            {"account": {"id": 1, "username": "alice"}, "csrf_token": "csrf-abc"},
            cookies={"publish_session": "session-xyz"},
        ),
    )
    result = client_service.login(_BASE_URL, "alice", "password123", _TIMEOUT_SECONDS)
    assert result.csrf_token == "csrf-abc"
    assert result.session_cookie == "session-xyz"


def test_login_invalid_credentials_raises_domain_exception(monkeypatch):
    _patch_request(
        monkeypatch,
        _FakeResponse(401, {"error": {"code": "INVALID_CREDENTIALS", "message": "nope"}}),
    )
    with pytest.raises(PublishAuthenticationFailedError):
        client_service.login(_BASE_URL, "alice", "wrong-password", _TIMEOUT_SECONDS)


def test_login_without_session_cookie_raises_server_error(monkeypatch):
    """セッションCookieが無い応答（想定外の形）はPublishServerErrorとして扱う。"""
    _patch_request(monkeypatch, _FakeResponse(200, {"csrf_token": "csrf-abc"}))
    with pytest.raises(PublishServerError):
        client_service.login(_BASE_URL, "alice", "password123", _TIMEOUT_SECONDS)


def test_issue_api_token_sends_cookie_and_csrf_header(monkeypatch):
    capture = {}
    _patch_request(
        monkeypatch, _FakeResponse(201, {"id": 1, "token": "raw-token-xyz"}), capture=capture
    )
    login_result = client_service.LoginResult(csrf_token="csrf-abc", session_cookie="session-xyz")

    token = client_service.issue_api_token(_BASE_URL, login_result, _TIMEOUT_SECONDS)

    assert token == "raw-token-xyz"
    assert capture["kwargs"]["cookies"] == {"publish_session": "session-xyz"}
    assert capture["kwargs"]["headers"] == {"X-CSRF-Token": "csrf-abc"}


# ---- アップロード・削除（Bearer認証） -------------------------------------------


def test_upload_gantt_sends_bearer_header_and_payload(monkeypatch):
    capture = {}
    _patch_request(monkeypatch, _FakeResponse(204), capture=capture)
    payload = {"goal_name": "資格A", "items": [], "columns": [], "cells": [], "holidays": []}

    client_service.upload_gantt(_BASE_URL, "api-token-1", 7, payload, _TIMEOUT_SECONDS)

    assert capture["method"] == "PUT"
    assert capture["url"] == f"{_BASE_URL}/api/v1/publish/gantt/7"
    assert capture["kwargs"]["json"] == payload
    assert capture["kwargs"]["headers"] == {"Authorization": "Bearer api-token-1"}


def test_upload_gantt_with_invalid_token_raises_token_invalid_error(monkeypatch):
    _patch_request(
        monkeypatch,
        _FakeResponse(401, {"error": {"code": "API_TOKEN_INVALID", "message": "invalid"}}),
    )
    with pytest.raises(PublishTokenInvalidError):
        client_service.upload_gantt(_BASE_URL, "bad-token", 7, {}, _TIMEOUT_SECONDS)


def test_delete_gantt_sends_bearer_header(monkeypatch):
    capture = {}
    _patch_request(monkeypatch, _FakeResponse(204), capture=capture)
    client_service.delete_gantt(_BASE_URL, "api-token-1", 7, _TIMEOUT_SECONDS)
    assert capture["method"] == "DELETE"
    assert capture["url"] == f"{_BASE_URL}/api/v1/publish/gantt/7"


def test_upload_vocab_and_delete_vocab(monkeypatch):
    capture = {}
    _patch_request(monkeypatch, _FakeResponse(204), capture=capture)
    client_service.upload_vocab(
        _BASE_URL, "api-token-1", 3, {"deck_name": "英単語", "cards": []}, _TIMEOUT_SECONDS
    )
    assert capture["url"] == f"{_BASE_URL}/api/v1/publish/vocab/3"

    client_service.delete_vocab(_BASE_URL, "api-token-1", 3, _TIMEOUT_SECONDS)
    assert capture["url"] == f"{_BASE_URL}/api/v1/publish/vocab/3"
    assert capture["method"] == "DELETE"


def test_upload_quiz_and_delete_quiz(monkeypatch):
    capture = {}
    _patch_request(monkeypatch, _FakeResponse(204), capture=capture)
    client_service.upload_quiz(
        _BASE_URL, "api-token-1", 3, {"questions": []}, _TIMEOUT_SECONDS
    )
    assert capture["url"] == f"{_BASE_URL}/api/v1/publish/quiz/3"

    client_service.delete_quiz(_BASE_URL, "api-token-1", 3, _TIMEOUT_SECONDS)
    assert capture["method"] == "DELETE"


def test_upload_quiz_answers_wraps_entries_and_hits_answers_path(monkeypatch):
    capture = {}
    _patch_request(
        monkeypatch, _FakeResponse(200, {"accepted_count": 1, "skipped_count": 0}), capture=capture
    )
    entries = [
        {
            "local_question_id": 1,
            "chosen_index": 0,
            "is_correct": True,
            "answered_at": "2026-01-01T09:00:00",
            "client_answer_uuid": "uuid-1",
        }
    ]

    client_service.upload_quiz_answers(_BASE_URL, "api-token-1", 3, entries, _TIMEOUT_SECONDS)

    assert capture["url"] == f"{_BASE_URL}/api/v1/publish/quiz/3/answers"
    assert capture["kwargs"]["json"] == {"entries": entries}


def test_fetch_quiz_answers_sends_bearer_header_and_returns_entries(monkeypatch):
    capture = {}
    entries = [
        {
            "local_question_id": 1,
            "is_correct": True,
            "answered_at": "2026-01-01T09:00:00+00:00",
            "client_answer_uuid": "uuid-1",
        }
    ]
    _patch_request(monkeypatch, _FakeResponse(200, {"entries": entries}), capture=capture)

    result = client_service.fetch_quiz_answers(_BASE_URL, "api-token-1", _TIMEOUT_SECONDS)

    assert result == entries
    assert capture["method"] == "GET"
    assert capture["url"] == f"{_BASE_URL}/api/v1/publish/quiz/answers"
    assert capture["kwargs"]["headers"] == {"Authorization": "Bearer api-token-1"}


def test_fetch_quiz_answers_with_invalid_token_raises_token_invalid_error(monkeypatch):
    _patch_request(monkeypatch, _FakeResponse(401, {"error": {"code": "API_TOKEN_INVALID"}}))
    with pytest.raises(PublishTokenInvalidError):
        client_service.fetch_quiz_answers(_BASE_URL, "bad-token", _TIMEOUT_SECONDS)


# ---- 通信エラー・想定外のエラー形 -------------------------------------------------


def test_request_error_raises_server_unreachable(monkeypatch):
    def _raise(method, url, **kwargs):
        raise httpx.RequestError("connection refused")

    monkeypatch.setattr(httpx, "request", _raise)
    with pytest.raises(PublishServerUnreachableError):
        client_service.create_account(_BASE_URL, "alice", "password123", _TIMEOUT_SECONDS)


def test_unmapped_error_code_raises_generic_server_error(monkeypatch):
    _patch_request(
        monkeypatch, _FakeResponse(500, {"error": {"code": "INTERNAL_ERROR", "message": "oops"}})
    )
    with pytest.raises(PublishServerError):
        client_service.create_account(_BASE_URL, "alice", "password123", _TIMEOUT_SECONDS)


def test_upload_vocab_exceeding_card_count_raises_too_many_items_with_counts(monkeypatch):
    """publish_serverのTOO_MANY_ITEMS＋details（actual_count/max_count）を、利用者へ
    具体的な件数を案内できる専用例外へ変換する（ログ`michinari.log`で確認した
    553件/上限500件の公開失敗、2026-12-04の調査対応）。"""
    _patch_request(
        monkeypatch,
        _FakeResponse(
            400,
            {
                "error": {
                    "code": "TOO_MANY_ITEMS",
                    "message": "Number of vocab cards (553) exceeds the limit of 500",
                    "details": {"actual_count": 553, "max_count": 500},
                }
            },
        ),
    )
    with pytest.raises(PublishTooManyItemsError) as exc_info:
        client_service.upload_vocab(
            _BASE_URL, "api-token-1", 2, {"deck_name": "PMP", "cards": []}, _TIMEOUT_SECONDS
        )
    assert exc_info.value.actual_count == 553
    assert exc_info.value.max_count == 500


def test_too_many_items_without_usable_details_falls_back_to_validation_error(monkeypatch):
    """detailsが想定外の形（欠落・非整数）の場合は、既存の汎用エラーへフォールバックする。"""
    _patch_request(
        monkeypatch,
        _FakeResponse(400, {"error": {"code": "TOO_MANY_ITEMS", "message": "too many"}}),
    )
    with pytest.raises(PublishValidationError):
        client_service.upload_vocab(
            _BASE_URL, "api-token-1", 2, {"deck_name": "PMP", "cards": []}, _TIMEOUT_SECONDS
        )


def test_upload_vocab_exceeding_card_count_raises_too_many_items_with_counts(monkeypatch):
    """publish_serverのTOO_MANY_ITEMS＋details（actual_count/max_count）を、利用者へ
    具体的な件数を案内できる専用例外へ変換する（ログ`michinari.log`で確認した
    553件/上限500件の公開失敗、2026-12-04の調査対応）。"""
    _patch_request(
        monkeypatch,
        _FakeResponse(
            400,
            {
                "error": {
                    "code": "TOO_MANY_ITEMS",
                    "message": "Number of vocab cards (553) exceeds the limit of 500",
                    "details": {"actual_count": 553, "max_count": 500},
                }
            },
        ),
    )
    with pytest.raises(PublishTooManyItemsError) as exc_info:
        client_service.upload_vocab(_BASE_URL, "api-token-1", 2, {"deck_name": "PMP", "cards": []})
    assert exc_info.value.actual_count == 553
    assert exc_info.value.max_count == 500


def test_too_many_items_without_usable_details_falls_back_to_validation_error(monkeypatch):
    """detailsが想定外の形（欠落・非整数）の場合は、既存の汎用エラーへフォールバックする。"""
    _patch_request(
        monkeypatch,
        _FakeResponse(400, {"error": {"code": "TOO_MANY_ITEMS", "message": "too many"}}),
    )
    with pytest.raises(PublishValidationError):
        client_service.upload_vocab(_BASE_URL, "api-token-1", 2, {"deck_name": "PMP", "cards": []})


def test_non_json_error_body_is_treated_as_validation_error_for_400(monkeypatch):
    """413（本文サイズ超過）等、JSON形式でない応答のケース（body_size_limitミドルウェアの
    既知の仕様、`publish_server/app/middleware/body_size_limit.py`docstring参照）。"""

    class _NonJsonResponse(_FakeResponse):
        def json(self):
            raise ValueError("not json")

    _patch_request(monkeypatch, _NonJsonResponse(413, {}))
    with pytest.raises(PublishValidationError):
        client_service.upload_gantt(_BASE_URL, "api-token-1", 7, {}, _TIMEOUT_SECONDS)
