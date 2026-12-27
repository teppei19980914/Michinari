"""ai/auth のテスト（ロジック・プロンプト編16.2、データ構造編5.8）。"""

import time

from app.ai import auth as ai_auth
from app.ai import client as ai_client
from app.constants.app_setting_keys import (
    AI_ASSISTANT_UID_GOAL_RETROSPECTIVE_WORK_MONTHLY,
    AI_ASSISTANT_UID_PREFIX,
)
from app.models.setting import AppSetting


def _set_setting(session, key: str, value: str) -> None:
    session.query(AppSetting).filter_by(key=key).update({"value": value})


def _set_all_assistant_uids(session, value: str) -> None:
    """既定で投入済みの用途別アシスタントUID設定を全て揃える（初期データの個々のUUID
    （実機確認済みの既定値）がテストの固定アサーションと無関係に不一致を起こさないため）。
    """
    session.query(AppSetting).filter(AppSetting.key.like(f"{AI_ASSISTANT_UID_PREFIX}%")).update(
        {"value": value}, synchronize_session=False
    )


def test_get_status_when_unauthenticated_skips_connectivity_check(seeded_session, monkeypatch):
    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: False)

    def _fail(session):
        raise AssertionError("未認証時は疎通確認・モデル稼働状況を取得しないはず")

    monkeypatch.setattr(ai_client, "get_assistants", _fail)
    monkeypatch.setattr(ai_client, "get_model_status", _fail)

    snapshot = ai_auth.get_status(seeded_session)

    assert snapshot.authenticated is False
    assert snapshot.model_status == {}
    assert snapshot.login_in_progress is False


def test_get_status_when_authenticated_includes_model_status(seeded_session, monkeypatch):
    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: True)
    monkeypatch.setattr(ai_client, "get_assistants", lambda session: [])
    monkeypatch.setattr(ai_client, "get_model_status", lambda session: {"gpt-5": True})

    snapshot = ai_auth.get_status(seeded_session)

    assert snapshot.authenticated is True
    assert snapshot.model_status == {"gpt-5": True}


def test_get_status_reports_unavailable_assistant_fields(seeded_session, monkeypatch):
    """設定中のアシスタントUIDのうち、現在のアシスタント一覧に存在しないものを検知する
    （2026-12-27、NewtonX側のアシスタント廃止を実機確認。設定画面への早期警告の材料）。
    """
    _set_all_assistant_uids(seeded_session, "available-uid")
    _set_setting(seeded_session, AI_ASSISTANT_UID_GOAL_RETROSPECTIVE_WORK_MONTHLY, "removed-uid")
    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: True)
    monkeypatch.setattr(
        ai_client, "get_assistants", lambda session: [{"uid": "available-uid", "name": "A"}]
    )
    monkeypatch.setattr(ai_client, "get_model_status", lambda session: {})

    snapshot = ai_auth.get_status(seeded_session)

    assert snapshot.authenticated is True
    assert snapshot.unavailable_assistant_fields == [
        "assistant_uid_goal_retrospective_work_monthly"
    ]


def test_get_status_reports_no_unavailable_fields_when_all_assistants_exist(
    seeded_session, monkeypatch
):
    _set_all_assistant_uids(seeded_session, "available-uid")
    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: True)
    monkeypatch.setattr(
        ai_client, "get_assistants", lambda session: [{"uid": "available-uid", "name": "A"}]
    )
    monkeypatch.setattr(ai_client, "get_model_status", lambda session: {})

    snapshot = ai_auth.get_status(seeded_session)

    assert snapshot.unavailable_assistant_fields == []


def test_get_status_swallows_model_status_error(seeded_session, monkeypatch):
    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: True)
    monkeypatch.setattr(ai_client, "get_assistants", lambda session: [])

    def _raise(session):
        raise RuntimeError("接続失敗")

    monkeypatch.setattr(ai_client, "get_model_status", _raise)

    snapshot = ai_auth.get_status(seeded_session)

    assert snapshot.authenticated is True
    assert snapshot.model_status == {}


def test_get_status_reports_unauthenticated_when_connectivity_check_fails(
    seeded_session, monkeypatch
):
    """2026-10-14の実機障害の回帰テスト：PATはローカルに残っている（is_authenticated=True）が
    サーバ側では失効しているケースで、`authenticated`が実態どおりFalseになること。
    `get_model_status`は呼ばれない（非2xxを握りつぶす設計のため疎通確認には使えない、
    newtonx_adk/client.py参照）ことも併せて確認する。"""
    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: True)

    def _raise(session):
        raise RuntimeError("フォルダ一覧取得エラー: フォルダ一覧取得に失敗: 401")

    monkeypatch.setattr(ai_client, "get_assistants", _raise)

    def _fail(session):
        raise AssertionError("疎通確認に失敗した場合はモデル稼働状況を取得しないはず")

    monkeypatch.setattr(ai_client, "get_model_status", _fail)

    snapshot = ai_auth.get_status(seeded_session)

    assert snapshot.authenticated is False
    assert snapshot.model_status == {}


def test_register_pat_without_host_keeps_existing_host(seeded_session, monkeypatch):
    applied = {}

    class _FakeConfigManager:
        pass

    class _FakeAuthManager:
        def __init__(self, config_manager):
            pass

        def is_authenticated(self):
            return False

    monkeypatch.setattr(ai_auth, "ConfigManager", _FakeConfigManager)
    monkeypatch.setattr(ai_auth, "AuthManager", _FakeAuthManager)
    monkeypatch.setattr(
        ai_client,
        "apply_config_snapshot",
        lambda config_manager, snapshot: applied.update(snapshot),
    )

    def _fail_get_assistants(session):
        raise AssertionError("ローカル判定がFalseの場合は疎通確認を行わないはず")

    monkeypatch.setattr(ai_client, "get_assistants", _fail_get_assistants)

    result = ai_auth.register_pat(seeded_session, host=None, personal_access_token="123|abc")

    assert result is False
    assert "host" not in applied
    assert applied["personal_access_token"] == "123|abc"


def test_register_pat_returns_true_when_local_check_and_connectivity_both_succeed(
    seeded_session, monkeypatch
):
    """S-5 5-2: ローカル判定（PATの形式）だけでなく、アシスタント一覧取得（実通信）にも
    成功した場合のみTrueを返すこと。"""
    applied = {}

    class _FakeConfigManager:
        pass

    class _FakeAuthManager:
        def __init__(self, config_manager):
            pass

        def is_authenticated(self):
            return True

    monkeypatch.setattr(ai_auth, "ConfigManager", _FakeConfigManager)
    monkeypatch.setattr(ai_auth, "AuthManager", _FakeAuthManager)
    monkeypatch.setattr(
        ai_client,
        "apply_config_snapshot",
        lambda config_manager, snapshot: applied.update(snapshot),
    )
    monkeypatch.setattr(ai_client, "get_assistants", lambda session: [])

    result = ai_auth.register_pat(
        seeded_session, host="example.newton-x.net", personal_access_token="123|abc"
    )

    assert result is True
    assert applied["host"] == "example.newton-x.net"
    assert applied["personal_access_token"] == "123|abc"


def test_register_pat_returns_false_when_connectivity_check_fails(seeded_session, monkeypatch):
    """S-5 5-2: ローカル判定（PATの形式）が通っても、実際の疎通確認（アシスタント一覧取得）に
    失敗すれば「接続できました」と誤表示しないこと（誤ったPAT・Hostの形式ミスの検出）。"""

    class _FakeConfigManager:
        pass

    class _FakeAuthManager:
        def __init__(self, config_manager):
            pass

        def is_authenticated(self):
            return True

    monkeypatch.setattr(ai_auth, "ConfigManager", _FakeConfigManager)
    monkeypatch.setattr(ai_auth, "AuthManager", _FakeAuthManager)
    monkeypatch.setattr(ai_client, "apply_config_snapshot", lambda config_manager, snapshot: None)

    def _raise(session):
        raise RuntimeError("接続失敗")

    monkeypatch.setattr(ai_client, "get_assistants", _raise)

    result = ai_auth.register_pat(
        seeded_session, host="example.newton-x.net", personal_access_token="123|abc"
    )

    assert result is False


def test_start_fallback_login_runs_in_background_and_updates_progress_flag(
    seeded_session, monkeypatch
):
    calls = []
    ai_auth._state.in_progress = False

    def _fake_start_browser_login(snapshot):
        calls.append(snapshot)
        return True

    monkeypatch.setattr(ai_client, "start_browser_login", _fake_start_browser_login)

    started = ai_auth.start_fallback_login(seeded_session)
    assert started is True

    deadline = time.monotonic() + 2
    while ai_auth._state.in_progress and time.monotonic() < deadline:
        time.sleep(0.01)

    assert ai_auth._state.in_progress is False
    assert len(calls) == 1


def test_start_fallback_login_clears_progress_flag_even_when_thread_raises(
    seeded_session, monkeypatch
):
    ai_auth._state.in_progress = False

    def _raising_start_browser_login(snapshot):
        raise RuntimeError("ブラウザ起動に失敗")

    monkeypatch.setattr(ai_client, "start_browser_login", _raising_start_browser_login)

    ai_auth.start_fallback_login(seeded_session)

    deadline = time.monotonic() + 2
    while ai_auth._state.in_progress and time.monotonic() < deadline:
        time.sleep(0.01)

    assert ai_auth._state.in_progress is False


def test_start_fallback_login_is_noop_when_already_in_progress(seeded_session):
    ai_auth._state.in_progress = True
    try:
        started = ai_auth.start_fallback_login(seeded_session)
        assert started is False
    finally:
        ai_auth._state.in_progress = False


def test_logout_delegates_to_ai_client(seeded_session, monkeypatch):
    calls = []
    monkeypatch.setattr(ai_client, "logout", lambda session: calls.append(session))

    ai_auth.logout(seeded_session)

    assert calls == [seeded_session]
