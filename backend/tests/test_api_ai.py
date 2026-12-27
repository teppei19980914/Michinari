"""AI連携APIのテスト（データ構造編6.2、実装フェーズ分割計画書Phase5）。

実際のAI基盤へは接続せず、app.ai.client / app.ai.auth をモックして検証する。
"""

import pytest

from app.ai import auth as ai_auth
from app.ai import client as ai_client
from app.ai import rate_limiter


@pytest.fixture(autouse=True)
def _no_rate_limit_sleep(monkeypatch):
    monkeypatch.setattr(rate_limiter, "wait_for_interval", lambda *args, **kwargs: None)


# --- GET /ai/status ---


def test_get_ai_status_returns_authenticated_state(client, monkeypatch):
    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: True)
    monkeypatch.setattr(ai_client, "get_assistants", lambda session: [])
    monkeypatch.setattr(ai_client, "get_model_status", lambda session: {"gpt-5": True})

    response = client.get("/api/v1/ai/status")

    assert response.status_code == 200
    body = response.json()
    # unavailable_assistant_fields は初期データの用途別アシスタントUID個々の値に依存するため
    # ここでは検証しない（ai/auth のテストで網羅済み）。
    assert body["authenticated"] is True
    assert body["model_status"] == {"gpt-5": True}
    assert body["login_in_progress"] is False


def test_get_ai_status_when_unauthenticated(client, monkeypatch):
    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: False)

    response = client.get("/api/v1/ai/status")

    assert response.status_code == 200
    body = response.json()
    assert body["authenticated"] is False
    assert body["model_status"] == {}


def test_get_ai_status_when_pat_present_locally_but_revoked_server_side(client, monkeypatch):
    """2026-10-14の実機障害の回帰テスト：PATはローカルに残っているが、NewtonX側で失効して
    いる場合、`authenticated`は実態どおりFalseになること（従来は`get_model_status`の
    握りつぶし設計により誤ってTrueを返していた）。"""
    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: True)

    def _raise(session):
        raise RuntimeError("フォルダ一覧取得エラー: フォルダ一覧取得に失敗: 401")

    monkeypatch.setattr(ai_client, "get_assistants", _raise)

    response = client.get("/api/v1/ai/status")

    assert response.status_code == 200
    body = response.json()
    assert body["authenticated"] is False
    assert body["model_status"] == {}


# --- POST /ai/login ---


def test_login_with_pat_registers_and_returns_authenticated(client, monkeypatch):
    monkeypatch.setattr(
        ai_auth, "register_pat", lambda session, *, host, personal_access_token: True
    )

    response = client.post(
        "/api/v1/ai/login",
        json={"host": "example.newton-x.net", "personal_access_token": "1|abcdef"},
    )

    assert response.status_code == 200
    assert response.json() == {"status": "AUTHENTICATED", "authenticated": True}


def test_login_without_pat_starts_fallback_login(client, monkeypatch):
    calls = []
    monkeypatch.setattr(
        ai_auth, "start_fallback_login", lambda session: calls.append(session) or True
    )

    response = client.post("/api/v1/ai/login", json={})

    assert response.status_code == 200
    assert response.json() == {"status": "PENDING", "authenticated": False}
    assert len(calls) == 1


def test_login_with_host_persists_it_to_settings(client, monkeypatch):
    """再認証時に入力したHostが設定画面（GET /settings）にも反映されること（保存されない
    ように見える挙動の修正）。"""
    monkeypatch.setattr(
        ai_auth, "register_pat", lambda session, *, host, personal_access_token: True
    )

    response = client.post(
        "/api/v1/ai/login",
        json={"host": "example.newton-x.net", "personal_access_token": "1|abcdef"},
    )

    assert response.status_code == 200
    settings = client.get("/api/v1/settings").json()
    assert settings["ai_connection"]["host"] == "example.newton-x.net"


def test_login_without_host_does_not_touch_settings(client, monkeypatch):
    monkeypatch.setattr(
        ai_auth, "register_pat", lambda session, *, host, personal_access_token: True
    )
    before = client.get("/api/v1/settings").json()["ai_connection"]["host"]

    response = client.post("/api/v1/ai/login", json={"personal_access_token": "1|abcdef"})

    assert response.status_code == 200
    after = client.get("/api/v1/settings").json()["ai_connection"]["host"]
    assert after == before


# --- POST /ai/logout ---


def test_logout_calls_ai_auth_logout(client, monkeypatch):
    calls = []
    monkeypatch.setattr(ai_auth, "logout", lambda session: calls.append(session))

    response = client.post("/api/v1/ai/logout")

    assert response.status_code == 204
    assert len(calls) == 1


# --- GET /ai/assistants ---


def test_get_assistants_returns_extracted_fields(client, monkeypatch):
    monkeypatch.setattr(
        ai_client,
        "get_assistants",
        lambda session: [
            {"uid": "a1", "name": "アシスタントA", "description": "説明A", "extra": "無視される"},
            {"uid": "a2", "name": "アシスタントB"},
        ],
    )

    response = client.get("/api/v1/ai/assistants")

    assert response.status_code == 200
    body = response.json()
    assert body == [
        {"uid": "a1", "name": "アシスタントA", "description": "説明A"},
        {"uid": "a2", "name": "アシスタントB", "description": None},
    ]


# --- GET /daily-message ---


def test_get_daily_message_generates_on_first_call(client, monkeypatch):
    calls = []
    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: True)

    def _fake_send_message(session, *, chat_uid, message):
        calls.append(message)
        return ai_client.SendResult(response_text="今日も一歩前進しましょう", latency_ms=10)

    monkeypatch.setattr(ai_client, "send_message", _fake_send_message)
    monkeypatch.setattr(
        ai_client,
        "create_chat_in_folder_by_name",
        lambda session, *, assistant_uid, folder_name, title: "chat-uid-msg",
    )

    response = client.get("/api/v1/daily-message")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["body"] == "今日も一歩前進しましょう"
    assert body[0]["goal_id"] is None
    assert body[0]["is_fallback"] is False
    assert len(calls) == 1


def test_get_daily_message_does_not_regenerate_same_day(client, monkeypatch):
    call_count = {"n": 0}
    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: True)

    def _fake_send_message(session, *, chat_uid, message):
        call_count["n"] += 1
        return ai_client.SendResult(response_text="一言", latency_ms=10)

    monkeypatch.setattr(ai_client, "send_message", _fake_send_message)
    monkeypatch.setattr(
        ai_client,
        "create_chat_in_folder_by_name",
        lambda session, *, assistant_uid, folder_name, title: "chat-uid-msg",
    )

    first = client.get("/api/v1/daily-message")
    second = client.get("/api/v1/daily-message")

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()[0]["generated_at"] == second.json()[0]["generated_at"]
    assert call_count["n"] == 1


def test_get_daily_message_returns_fallback_when_ai_unconfigured(client, monkeypatch):
    """AI未設定時は401にせず、固定文言のフォールバックを200で返す（S-4 4-1）。"""
    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: False)

    response = client.get("/api/v1/daily-message")

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["is_fallback"] is True
    assert body[0]["body"] == ""
    assert body[0]["goal_id"] is None
