"""publish_serverへのHTTPクライアント（開発Todo_Web公開_v1.0 単位4）。

既存のpublish_server API（単位1・2、`publish_server/app/api/auth.py`・`publish.py`）を
素直に呼ぶ薄いラッパー。publish_serverのエラー形`{"error": {"code", "message"}}`を
`app/services/publish_exceptions.py`のドメイン例外へ変換する。

**切断時にサーバ側のAPIトークンを失効させない理由**: トークンの失効
（`DELETE /auth/tokens/{id}`）はセッションCookie＋CSRFが必要だが、本アプリは
パスワードを保存しない（D-19）ためアプリ再起動後は再ログインなしにセッションを
得られない。切断操作にパスワード再入力を要求するとUIが複雑になるため、切断は
ローカル側のトークン破棄のみとする（利用者が同じ認証情報で再接続すれば同じ
アカウントを使い続けられるため実害は小さい）。

**メッセージについて**: 例外メッセージは固定文言のみ（`publish_exceptions.py`参照）。
publish_serverが返す`message`（自由文字列）やURL等の利用者入力はログ・応答に
含めない（`app/api/errors.py`の既存方針と同じ）。
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import httpx

from app.services.publish_exceptions import (
    PublishAuthenticationFailedError,
    PublishServerError,
    PublishServerUnreachableError,
    PublishTokenInvalidError,
    PublishTooManyItemsError,
    PublishUsernameAlreadyExistsError,
    PublishValidationError,
)

_logger = logging.getLogger(__name__)

_CSRF_HEADER = "X-CSRF-Token"
_SESSION_COOKIE_NAME = "publish_session"

#: publish_serverのエラーコード→ローカルドメイン例外（`publish_server/app/api/errors.py`参照）。
_CODE_TO_EXCEPTION: dict[str, type[Exception]] = {
    "INVALID_CREDENTIALS": PublishAuthenticationFailedError,
    "USERNAME_ALREADY_EXISTS": PublishUsernameAlreadyExistsError,
    "API_TOKEN_INVALID": PublishTokenInvalidError,
    "SESSION_REQUIRED": PublishAuthenticationFailedError,
    "CSRF_TOKEN_INVALID": PublishAuthenticationFailedError,
}


@dataclass(frozen=True)
class LoginResult:
    csrf_token: str
    session_cookie: str


def _request(method: str, url: str, *, timeout_seconds: float, **kwargs: object) -> httpx.Response:
    """`timeout_seconds`は呼び出し元が`app_setting`（`PUBLISH_HTTP_TIMEOUT_SECONDS`）から
    読んで渡す（CLAUDE.md「ソースコードへの閾値の直接記述」禁止。このモジュールは`session`を
    持たない純粋なHTTPラッパーのため、ここではハードコードせず引数で受け取る）。
    """
    try:
        return httpx.request(method, url, timeout=timeout_seconds, **kwargs)
    except httpx.RequestError as exc:
        _logger.warning("publish_serverへの接続に失敗しました（type=%s）", type(exc).__name__)
        raise PublishServerUnreachableError() from exc


def _raise_for_error(response: httpx.Response) -> None:
    if response.status_code < 400:
        return
    error: dict = {}
    try:
        error = response.json().get("error", {})
    except ValueError:
        pass
    code = error.get("code")
    if code == "TOO_MANY_ITEMS":
        details = error.get("details") or {}
        actual_count = details.get("actual_count")
        max_count = details.get("max_count")
        if isinstance(actual_count, int) and isinstance(max_count, int):
            raise PublishTooManyItemsError(actual_count, max_count)
    exc_cls = _CODE_TO_EXCEPTION.get(code)
    if exc_cls is not None:
        raise exc_cls()
    if response.status_code in (400, 413):
        raise PublishValidationError()
    raise PublishServerError()


def check_reachable(base_url: str, timeout_seconds: float) -> bool:
    try:
        response = httpx.get(f"{base_url}/health", timeout=timeout_seconds)
    except httpx.RequestError:
        return False
    return response.status_code < 400


def create_account(base_url: str, username: str, password: str, timeout_seconds: float) -> None:
    response = _request(
        "POST",
        f"{base_url}/api/v1/auth/account",
        timeout_seconds=timeout_seconds,
        json={"username": username, "password": password},
    )
    _raise_for_error(response)


def login(base_url: str, username: str, password: str, timeout_seconds: float) -> LoginResult:
    response = _request(
        "POST",
        f"{base_url}/api/v1/auth/login",
        timeout_seconds=timeout_seconds,
        json={"username": username, "password": password},
    )
    _raise_for_error(response)
    cookie = response.cookies.get(_SESSION_COOKIE_NAME)
    if not cookie:
        raise PublishServerError()
    return LoginResult(csrf_token=response.json()["csrf_token"], session_cookie=cookie)


def issue_api_token(base_url: str, login_result: LoginResult, timeout_seconds: float) -> str:
    response = _request(
        "POST",
        f"{base_url}/api/v1/auth/tokens",
        timeout_seconds=timeout_seconds,
        cookies={_SESSION_COOKIE_NAME: login_result.session_cookie},
        headers={_CSRF_HEADER: login_result.csrf_token},
    )
    _raise_for_error(response)
    return response.json()["token"]


def _bearer_headers(api_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {api_token}"}


def upload_gantt(
    base_url: str, api_token: str, local_goal_id: int, payload: dict, timeout_seconds: float
) -> None:
    response = _request(
        "PUT",
        f"{base_url}/api/v1/publish/gantt/{local_goal_id}",
        timeout_seconds=timeout_seconds,
        json=payload,
        headers=_bearer_headers(api_token),
    )
    _raise_for_error(response)


def delete_gantt(
    base_url: str, api_token: str, local_goal_id: int, timeout_seconds: float
) -> None:
    response = _request(
        "DELETE",
        f"{base_url}/api/v1/publish/gantt/{local_goal_id}",
        timeout_seconds=timeout_seconds,
        headers=_bearer_headers(api_token),
    )
    _raise_for_error(response)


def upload_vocab(
    base_url: str, api_token: str, local_deck_id: int, payload: dict, timeout_seconds: float
) -> None:
    response = _request(
        "PUT",
        f"{base_url}/api/v1/publish/vocab/{local_deck_id}",
        timeout_seconds=timeout_seconds,
        json=payload,
        headers=_bearer_headers(api_token),
    )
    _raise_for_error(response)


def delete_vocab(
    base_url: str, api_token: str, local_deck_id: int, timeout_seconds: float
) -> None:
    response = _request(
        "DELETE",
        f"{base_url}/api/v1/publish/vocab/{local_deck_id}",
        timeout_seconds=timeout_seconds,
        headers=_bearer_headers(api_token),
    )
    _raise_for_error(response)


def upload_quiz(
    base_url: str, api_token: str, local_deck_id: int, payload: dict, timeout_seconds: float
) -> None:
    response = _request(
        "PUT",
        f"{base_url}/api/v1/publish/quiz/{local_deck_id}",
        timeout_seconds=timeout_seconds,
        json=payload,
        headers=_bearer_headers(api_token),
    )
    _raise_for_error(response)


def delete_quiz(
    base_url: str, api_token: str, local_deck_id: int, timeout_seconds: float
) -> None:
    response = _request(
        "DELETE",
        f"{base_url}/api/v1/publish/quiz/{local_deck_id}",
        timeout_seconds=timeout_seconds,
        headers=_bearer_headers(api_token),
    )
    _raise_for_error(response)


def upload_quiz_answers(
    base_url: str,
    api_token: str,
    local_deck_id: int,
    entries: list[dict],
    timeout_seconds: float,
) -> None:
    """ローカルの解答実績をアップロードする（ローカル解答実績のWeb同期、単位4拡張）。"""
    response = _request(
        "PUT",
        f"{base_url}/api/v1/publish/quiz/{local_deck_id}/answers",
        timeout_seconds=timeout_seconds,
        json={"entries": entries},
        headers=_bearer_headers(api_token),
    )
    _raise_for_error(response)


def fetch_quiz_answers(base_url: str, api_token: str, timeout_seconds: float) -> list[dict]:
    """Web回答履歴を取得する（Webでの回答履歴のローカルへの取込、単位5）。

    アカウント単位で全件返る（`publish_server/app/services/publish_service.py`
    `list_account_answer_records`のdocstring参照）。通信が途中で失敗した場合は
    ここで例外になり、呼び出し元（`publish_answer_import_service`）はまだ何も
    ローカルへ反映していないため、部分的に反映されることはない。
    """
    response = _request(
        "GET",
        f"{base_url}/api/v1/publish/quiz/answers",
        timeout_seconds=timeout_seconds,
        headers=_bearer_headers(api_token),
    )
    _raise_for_error(response)
    return response.json()["entries"]
