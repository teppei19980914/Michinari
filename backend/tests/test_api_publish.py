"""Web公開機能・ローカル側APIの統合テスト（開発Todo_Web公開_v1.0 単位4）。

`app/api/publish_settings.py`の全エンドポイント、および`goals.py`・`vocab.py`との連携
（自動公開停止、単語帳デッキ削除の後処理）を検証する。
"""

import datetime as dt

import pytest

from app.constants.enums import ExamDateType, ExamResultType, GoalCategory, GoalStatus
from app.models.goal import ExamSubject
from app.models.publish import PublishTarget, PublishUnpublishHistory
from app.models.record import ExamResult
from app.services import publish_client_service, publish_token_storage
from tests.publish_local_helpers import (
    make_goal,
    make_quiz_question,
    make_schedule,
    make_vocab_card,
    make_vocab_deck,
    mock_public_dns,
)

_SERVER_URL = "https://publish.example.test"


@pytest.fixture
def fake_client(monkeypatch):
    calls = []
    for name in (
        "upload_gantt",
        "delete_gantt",
        "upload_vocab",
        "delete_vocab",
        "upload_quiz",
        "delete_quiz",
        "upload_quiz_answers",
    ):

        def _make(name):
            def _fn(*args):
                calls.append((name, args))

            return _fn

        monkeypatch.setattr(publish_client_service, name, _make(name))
    monkeypatch.setattr(publish_client_service, "fetch_quiz_answers", lambda *a: [])
    return calls


@pytest.fixture
def connected(seeded_session, client, monkeypatch):
    mock_public_dns(monkeypatch)
    monkeypatch.setattr(publish_client_service, "create_account", lambda *a: None)
    monkeypatch.setattr(
        publish_client_service,
        "login",
        lambda *a: publish_client_service.LoginResult(csrf_token="csrf", session_cookie="cookie"),
    )
    monkeypatch.setattr(publish_client_service, "issue_api_token", lambda *a: "issued-token")
    monkeypatch.setattr(publish_token_storage, "save_token", lambda t: None)
    monkeypatch.setattr(publish_token_storage, "load_token", lambda: "fake-api-token")
    response = client.post(
        "/api/v1/publish/connection/account",
        json={"server_url": _SERVER_URL, "username": "alice", "password": "password123"},
    )
    assert response.status_code == 201, response.text


# ---- 接続設定 ----------------------------------------------------------------------


def test_get_connection_initial_state_is_disconnected(client):
    response = client.get("/api/v1/publish/connection")
    assert response.status_code == 200
    body = response.json()
    assert body == {"server_url": "", "username": "", "connected": False}


def test_create_account_rejects_non_http_scheme(client):
    response = client.post(
        "/api/v1/publish/connection/account",
        json={"server_url": "ftp://example.test", "username": "alice", "password": "password123"},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_login_rejects_internal_address(client):
    """`/connection/account`と対になる拒否系テスト（単位6、test-coverage-reviewer
    レビュー2026-12-02、HIGH：`/connection/login`経由のSSRF拒否がAPI層で一度も
    検証されていなかった）。"""
    response = client.post(
        "/api/v1/publish/connection/login",
        json={"server_url": "http://169.254.169.254", "username": "bob", "password": "password123"},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_create_account_success_sets_connected_state(client, connected):
    response = client.get("/api/v1/publish/connection")
    assert response.json() == {
        "server_url": _SERVER_URL,
        "username": "alice",
        "connected": True,
    }


def test_login_to_existing_account(client, monkeypatch):
    mock_public_dns(monkeypatch)
    monkeypatch.setattr(
        publish_client_service,
        "login",
        lambda *a: publish_client_service.LoginResult(csrf_token="csrf", session_cookie="cookie"),
    )
    monkeypatch.setattr(publish_client_service, "issue_api_token", lambda *a: "issued-token")
    monkeypatch.setattr(publish_token_storage, "save_token", lambda t: None)

    response = client.post(
        "/api/v1/publish/connection/login",
        json={"server_url": _SERVER_URL, "username": "bob", "password": "password123"},
    )

    assert response.status_code == 200
    assert response.json()["username"] == "bob"


def test_disconnect_clears_connected_state(client, connected, monkeypatch):
    monkeypatch.setattr(publish_token_storage, "clear_token", lambda: None)
    response = client.delete("/api/v1/publish/connection")
    assert response.status_code == 204
    assert client.get("/api/v1/publish/connection").json()["connected"] is False


# ---- トークンが応答に一切出ないこと（セキュリティ必須項目） --------------------------


def test_issued_token_never_appears_in_connection_response(client, connected):
    response = client.get("/api/v1/publish/connection")
    assert "issued-token" not in response.text
    assert "token" not in response.json()


def test_issued_token_never_appears_in_targets_response(
    seeded_session, client, connected, fake_client
):
    goal = make_goal(seeded_session, name="資格A")
    make_schedule(seeded_session, goal)
    response = client.post(
        "/api/v1/publish/targets/publish",
        json={"selections": [{"target_type": "GANTT", "local_id": goal.id}]},
    )
    assert "issued-token" not in response.text
    assert "fake-api-token" not in response.text


# ---- 公開対象の一覧・選択・公開・停止 -----------------------------------------------


def test_list_targets_includes_gantt_and_vocab(seeded_session, client):
    goal = make_goal(seeded_session)
    make_vocab_deck(seeded_session, goal, name="英単語")
    response = client.get("/api/v1/publish/targets")
    assert response.status_code == 200
    target_types = {row["target_type"] for row in response.json()}
    assert target_types == {"GANTT", "VOCAB"}


def test_publish_targets_without_connection_returns_409(seeded_session, client):
    goal = make_goal(seeded_session)
    response = client.post(
        "/api/v1/publish/targets/publish",
        json={"selections": [{"target_type": "GANTT", "local_id": goal.id}]},
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "PUBLISH_NOT_CONNECTED"


def test_publish_and_unpublish_target_round_trip(seeded_session, client, connected, fake_client):
    goal = make_goal(seeded_session)
    make_schedule(seeded_session, goal)

    publish_response = client.post(
        "/api/v1/publish/targets/publish",
        json={"selections": [{"target_type": "GANTT", "local_id": goal.id}]},
    )
    assert publish_response.status_code == 200
    gantt_view = next(
        r
        for r in publish_response.json()
        if r["target_type"] == "GANTT" and r["local_id"] == goal.id
    )
    assert gantt_view["is_published"] is True

    unpublish_response = client.delete(f"/api/v1/publish/targets/GANTT/{goal.id}")
    assert unpublish_response.status_code == 204
    assert seeded_session.query(PublishTarget).filter_by(enabled=True).count() == 0


def test_unpublish_unknown_target_returns_404(client, connected):
    response = client.delete("/api/v1/publish/targets/GANTT/999")
    assert response.status_code == 404


def test_publish_vocab_exceeding_server_card_limit_reports_counts(
    seeded_session, client, connected, monkeypatch
):
    """publish_serverのTOO_MANY_ITEMS（単語帳カード数の上限超過）を、利用者が実際の件数と
    上限を確認できる形でAPI応答へ伝える（`michinari.log`で確認した553件/上限500件の
    公開失敗、2026-12-04の調査対応）。"""
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)

    def _raise(*args):
        raise publish_client_service.PublishTooManyItemsError(actual_count=553, max_count=500)

    monkeypatch.setattr(publish_client_service, "upload_vocab", _raise)

    response = client.post(
        "/api/v1/publish/targets/publish",
        json={"selections": [{"target_type": "VOCAB", "local_id": deck.id}]},
    )

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "PUBLISH_VALIDATION_ERROR"
    assert body["error"]["details"] == [
        {"reason": "PUBLISH_TOO_MANY_ITEMS", "actual_count": 553, "max_count": 500}
    ]


def test_sync_endpoint_reports_per_target_errors(
    seeded_session, client, connected, fake_client, monkeypatch
):
    goal = make_goal(seeded_session)
    item, _column = make_schedule(seeded_session, goal)
    client.post(
        "/api/v1/publish/targets/publish",
        json={"selections": [{"target_type": "GANTT", "local_id": goal.id}]},
    )
    item.title = "改訂後"
    seeded_session.flush()

    def _raise(*args):
        raise publish_client_service.PublishServerUnreachableError()

    monkeypatch.setattr(publish_client_service, "upload_gantt", _raise)

    response = client.post("/api/v1/publish/sync")

    assert response.status_code == 200
    view = next(r for r in response.json() if r["target_type"] == "GANTT")
    assert view["last_sync_error"] is True


# ---- import-answers（開発Todo_Web公開_v1.0 単位5） --------------------------------


def test_import_answers_without_connection_returns_409(client):
    response = client.post("/api/v1/publish/import-answers")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "PUBLISH_NOT_CONNECTED"


def test_import_answers_endpoint_returns_counts(
    seeded_session, client, connected, fake_client, monkeypatch
):
    deck = make_vocab_deck(seeded_session, make_goal(seeded_session))
    card = make_vocab_card(seeded_session, deck)
    question = make_quiz_question(seeded_session, card)
    monkeypatch.setattr(
        publish_client_service,
        "fetch_quiz_answers",
        lambda *a: [
            {
                "local_question_id": question.id,
                "is_correct": True,
                "answered_at": "2026-01-02T09:00:00+00:00",
                "client_answer_uuid": "web-uuid-1",
            }
        ],
    )

    response = client.post("/api/v1/publish/import-answers")

    assert response.status_code == 200, response.text
    assert response.json() == {"imported_count": 1, "skipped_count": 0}


# ---- 目標削除・完了・中断との連携 ---------------------------------------------------


def test_deleting_goal_unpublishes_without_history(seeded_session, client, connected, fake_client):
    """D-04改訂で公開機能はEXAM×ACTIVE限定になったため、PAUSED到達時点（一時停止も
    D-27改訂で自動公開停止の対象）で本来はenabled=Falseになる。本テストはdelete_goal側の
    連動削除コードが、万一有効な公開対象が残っていた場合にも機能することを確認する
    防御的なテストのため、通常の遷移（一時停止API）を経ずに直接PAUSED状態へ書き換える。
    """
    goal = make_goal(seeded_session, name="資格A")
    make_schedule(seeded_session, goal)
    client.post(
        "/api/v1/publish/targets/publish",
        json={"selections": [{"target_type": "GANTT", "local_id": goal.id}]},
    )
    goal.status = GoalStatus.PAUSED
    seeded_session.flush()

    response = client.delete(f"/api/v1/goals/{goal.id}")

    assert response.status_code == 204
    assert ("delete_gantt", (_SERVER_URL, "fake-api-token", goal.id, 60)) in fake_client
    assert seeded_session.query(PublishTarget).count() == 0
    assert seeded_session.query(PublishUnpublishHistory).count() == 0


def test_completing_goal_unpublishes_with_history(seeded_session, client, connected, fake_client):
    """D-04改訂で公開機能はEXAM目標限定になったため、完了させるEXAM目標として
    全科目の合否登録（complete_goalの前提）を満たしてから検証する。"""
    goal = make_goal(seeded_session, name="資格A")
    make_schedule(seeded_session, goal)
    subject = ExamSubject(
        goal_id=goal.id,
        name="科目1",
        exam_date_type=ExamDateType.FIXED,
        exam_date_fixed=dt.date(2026, 3, 1),
        display_order=1,
    )
    seeded_session.add(subject)
    seeded_session.flush()
    seeded_session.add(
        ExamResult(
            subject_id=subject.id, taken_date=dt.date(2026, 3, 1), result=ExamResultType.PASS
        )
    )
    seeded_session.flush()
    client.post(
        "/api/v1/publish/targets/publish",
        json={"selections": [{"target_type": "GANTT", "local_id": goal.id}]},
    )

    response = client.post(f"/api/v1/goals/{goal.id}/complete")

    assert response.status_code == 200
    row = seeded_session.query(PublishTarget).one()
    assert row.enabled is False
    history = seeded_session.query(PublishUnpublishHistory).one()
    assert history.reason == "GOAL_COMPLETED"


def test_abandoning_goal_unpublishes_with_history(seeded_session, client, connected, fake_client):
    goal = make_goal(seeded_session, name="資格A")
    make_schedule(seeded_session, goal)
    client.post(
        "/api/v1/publish/targets/publish",
        json={"selections": [{"target_type": "GANTT", "local_id": goal.id}]},
    )

    response = client.post(f"/api/v1/goals/{goal.id}/abandon")

    assert response.status_code == 200
    history = seeded_session.query(PublishUnpublishHistory).one()
    assert history.reason == "GOAL_ABANDONED"


def test_pausing_goal_unpublishes_with_history(seeded_session, client, connected, fake_client):
    """D-27改訂：一時停止も完了・中断と同様に自動公開停止の対象（目標一覧をACTIVE限定に
    絞り込んでも、一時停止した目標の公開対象が候補一覧から消えたまま公開され続けることが
    無いようにするため）。"""
    goal = make_goal(seeded_session, name="資格A")
    make_schedule(seeded_session, goal)
    client.post(
        "/api/v1/publish/targets/publish",
        json={"selections": [{"target_type": "GANTT", "local_id": goal.id}]},
    )

    response = client.post(f"/api/v1/goals/{goal.id}/pause")

    assert response.status_code == 200
    row = seeded_session.query(PublishTarget).one()
    assert row.enabled is False
    history = seeded_session.query(PublishUnpublishHistory).one()
    assert history.reason == "GOAL_PAUSED"


def test_publishing_non_exam_goal_is_rejected(seeded_session, client, connected, fake_client):
    """D-04改訂：公開機能はEXAM目標限定。候補一覧に出ない対象をAPIへ直接送っても拒否する。"""
    goal = make_goal(seeded_session, name="読書A", category=GoalCategory.READING)
    make_schedule(seeded_session, goal)

    response = client.post(
        "/api/v1/publish/targets/publish",
        json={"selections": [{"target_type": "GANTT", "local_id": goal.id}]},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "PUBLISH_TARGET_NOT_ELIGIBLE"


def test_publishing_non_active_exam_goal_is_rejected(
    seeded_session, client, connected, fake_client
):
    goal = make_goal(seeded_session, name="資格A", status=GoalStatus.PAUSED)
    make_schedule(seeded_session, goal)

    response = client.post(
        "/api/v1/publish/targets/publish",
        json={"selections": [{"target_type": "GANTT", "local_id": goal.id}]},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "PUBLISH_TARGET_NOT_ELIGIBLE"


def test_has_published_targets_for_goal_endpoint(seeded_session, client, connected, fake_client):
    goal = make_goal(seeded_session)
    make_schedule(seeded_session, goal)
    assert client.get(f"/api/v1/publish/targets/for-goal/{goal.id}").json() == {
        "has_published_targets": False
    }
    client.post(
        "/api/v1/publish/targets/publish",
        json={"selections": [{"target_type": "GANTT", "local_id": goal.id}]},
    )
    assert client.get(f"/api/v1/publish/targets/for-goal/{goal.id}").json() == {
        "has_published_targets": True
    }


# ---- 単語帳デッキ単体の削除との連携 -------------------------------------------------


def test_deleting_vocab_deck_removes_orphaned_publish_target(
    seeded_session, client, connected, fake_client
):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    make_vocab_card(seeded_session, deck)
    client.post(
        "/api/v1/publish/targets/publish",
        json={"selections": [{"target_type": "VOCAB", "local_id": deck.id}]},
    )
    assert client.get(f"/api/v1/publish/targets/for-deck/{deck.id}").json() == {
        "has_published_targets": True
    }

    response = client.delete(f"/api/v1/vocab-decks/{deck.id}")

    assert response.status_code == 200
    assert seeded_session.query(PublishTarget).count() == 0
    assert ("delete_vocab", (_SERVER_URL, "fake-api-token", deck.id, 60)) in fake_client


# ---- 履歴 --------------------------------------------------------------------------


def test_list_history_endpoint(seeded_session, client, connected, fake_client):
    goal = make_goal(seeded_session)
    make_schedule(seeded_session, goal)
    client.post(
        "/api/v1/publish/targets/publish",
        json={"selections": [{"target_type": "GANTT", "local_id": goal.id}]},
    )
    client.delete(f"/api/v1/publish/targets/GANTT/{goal.id}")

    response = client.get("/api/v1/publish/history")

    assert response.status_code == 200
    assert response.json()[0]["reason"] == "MANUAL_UNPUBLISH"
