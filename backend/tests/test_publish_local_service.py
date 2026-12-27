"""publish_local_service のテスト（開発Todo_Web公開_v1.0 単位4、D-27・ローカル解答実績の
Web同期拡張）。`publish_client_service`は実際のHTTP通信を行わないようモックに差し替える。
"""

import pytest

from app.constants.enums import (
    GoalCategory,
    GoalStatus,
    PublishTargetType,
    PublishUnpublishReason,
)
from app.models.publish import PublishTarget, PublishUnpublishHistory
from app.services import (
    publish_client_service,
    publish_local_service,
    publish_token_storage,
    publish_url_validation,
    settings_service,
)
from app.services.exceptions import NotFoundError, ValidationError
from app.services.publish_exceptions import (
    PublishNotConnectedError,
    PublishServerUnreachableError,
    PublishTargetNotEligibleError,
)
from tests.publish_local_helpers import (
    make_goal,
    make_schedule,
    make_vocab_card,
    make_vocab_deck,
    mock_public_dns,
)

_SERVER_URL = "https://publish.example.test"


class _RecordingClient:
    """`publish_client_service`の各関数を差し替え、呼び出しを記録する。"""

    def __init__(self):
        self.calls: list[tuple[str, tuple]] = []
        self.fail_on: set[str] = set()

    def _call(self, name: str, *args):
        self.calls.append((name, args))
        if name in self.fail_on:
            raise PublishServerUnreachableError()


@pytest.fixture
def fake_client(monkeypatch):
    recorder = _RecordingClient()
    for name in (
        "upload_gantt",
        "delete_gantt",
        "upload_vocab",
        "delete_vocab",
        "fetch_vocab_answers",
    ):

        def _make(name):
            def _fn(*args):
                return recorder._call(name, *args)

            return _fn

        monkeypatch.setattr(publish_client_service, name, _make(name))
    return recorder


@pytest.fixture
def connected(seeded_session, monkeypatch):
    """接続済み状態にする（トークンファイルへは触れない、実機DPAPIテストと分離する）。"""
    settings_service.set_publish_connection_state(
        seeded_session, server_url=_SERVER_URL, username="alice", connected=True
    )
    monkeypatch.setattr(publish_token_storage, "load_token", lambda: "fake-api-token")
    seeded_session.flush()


# ---- list_publish_targets -------------------------------------------------------


def test_list_publish_targets_marks_not_published_by_default(seeded_session):
    goal = make_goal(seeded_session)
    views = publish_local_service.list_publish_targets(seeded_session)
    gantt_views = [v for v in views if v.target_type == PublishTargetType.GANTT]
    assert len(gantt_views) == 1
    assert gantt_views[0].goal_id == goal.id
    assert gantt_views[0].is_published is False
    assert gantt_views[0].is_stale is False


def test_list_publish_targets_excludes_work_goal(seeded_session):
    """D-04改訂：仕事目標は候補にすら含めない（公開機能はEXAM限定）。"""
    make_goal(seeded_session, name="業務A", category=GoalCategory.WORK, status=GoalStatus.ACTIVE)
    views = publish_local_service.list_publish_targets(seeded_session)
    assert views == []


def test_list_publish_targets_excludes_reading_goal(seeded_session):
    make_goal(seeded_session, name="読書A", category=GoalCategory.READING, status=GoalStatus.ACTIVE)
    views = publish_local_service.list_publish_targets(seeded_session)
    assert views == []


def test_list_publish_targets_excludes_non_active_exam_goal(seeded_session):
    """D-27改訂：一時停止・完了・中断・下書きのEXAM目標は候補に含めない（ACTIVE限定）。"""
    for status in (
        GoalStatus.DRAFT,
        GoalStatus.PAUSED,
        GoalStatus.CLOSED_WITH_RESULT,
        GoalStatus.CLOSED_WITHOUT_RESULT,
    ):
        make_goal(seeded_session, name=f"目標_{status}", status=status)
    views = publish_local_service.list_publish_targets(seeded_session)
    assert views == []


def test_list_publish_targets_includes_vocab_decks(seeded_session):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal, name="英単語")
    views = publish_local_service.list_publish_targets(seeded_session)
    vocab_view = next(v for v in views if v.target_type == PublishTargetType.VOCAB)
    assert vocab_view.local_id == deck.id
    assert vocab_view.label == "英単語"


# ---- publish_targets -------------------------------------------------------------


def test_publish_targets_requires_connection(seeded_session):
    make_goal(seeded_session)
    with pytest.raises(PublishNotConnectedError):
        publish_local_service.publish_targets(seeded_session, [(PublishTargetType.GANTT, 1)])


def test_publish_targets_uploads_gantt_and_marks_published(seeded_session, connected, fake_client):
    goal = make_goal(seeded_session)
    make_schedule(seeded_session, goal)

    views = publish_local_service.publish_targets(
        seeded_session, [(PublishTargetType.GANTT, goal.id)]
    )

    assert fake_client.calls[0][0] == "upload_gantt"
    view = next(v for v in views if v.target_type == PublishTargetType.GANTT)
    assert view.is_published is True
    assert view.is_stale is False
    assert view.last_published_at is not None


def test_publish_targets_rejects_non_exam_goal(seeded_session, connected, fake_client):
    goal = make_goal(seeded_session, category=GoalCategory.WORK)
    make_schedule(seeded_session, goal)

    with pytest.raises(PublishTargetNotEligibleError):
        publish_local_service.publish_targets(seeded_session, [(PublishTargetType.GANTT, goal.id)])
    assert fake_client.calls == []


def test_publish_targets_rejects_non_active_exam_goal(seeded_session, connected, fake_client):
    goal = make_goal(seeded_session, status=GoalStatus.PAUSED)
    make_schedule(seeded_session, goal)

    with pytest.raises(PublishTargetNotEligibleError):
        publish_local_service.publish_targets(seeded_session, [(PublishTargetType.GANTT, goal.id)])
    assert fake_client.calls == []


def test_publish_targets_vocab_uploads_vocab_only(seeded_session, connected, fake_client):
    """開発Todo_Web版問題集・ガント充実_v1.0 D-1：単語帳デッキは`cards_json`にカードを
    内包するため、別立ての問題集アップロードは発生しない。"""
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    make_vocab_card(seeded_session, deck)

    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.VOCAB, deck.id)])

    call_names = [name for name, _args in fake_client.calls]
    assert call_names == ["upload_vocab"]


def test_publish_targets_called_twice_updates_the_same_row(seeded_session, connected, fake_client):
    """2回目はupsert（既存行の更新）になり、新しい行は増えないことを検証する。"""
    goal = make_goal(seeded_session)
    make_schedule(seeded_session, goal)

    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.GANTT, goal.id)])
    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.GANTT, goal.id)])

    assert seeded_session.query(PublishTarget).count() == 1


def test_publish_targets_becomes_stale_after_local_edit(seeded_session, connected, fake_client):
    goal = make_goal(seeded_session)
    item, _column = make_schedule(seeded_session, goal)
    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.GANTT, goal.id)])

    item.title = "第1章（改訂）"
    seeded_session.flush()
    views = publish_local_service.list_publish_targets(seeded_session)

    view = next(v for v in views if v.target_type == PublishTargetType.GANTT)
    assert view.is_stale is True


# ---- unpublish_target（手動停止） -------------------------------------------------


def test_unpublish_target_not_found_when_never_published(seeded_session, connected):
    make_goal(seeded_session)
    with pytest.raises(NotFoundError):
        publish_local_service.unpublish_target(seeded_session, PublishTargetType.GANTT, 1)


def test_unpublish_target_records_history_and_clears_state(seeded_session, connected, fake_client):
    goal = make_goal(seeded_session, name="資格A")
    make_schedule(seeded_session, goal)
    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.GANTT, goal.id)])

    publish_local_service.unpublish_target(seeded_session, PublishTargetType.GANTT, goal.id)

    row = seeded_session.get(PublishTarget, 1)
    assert row.enabled is False
    assert row.last_published_snapshot_json is None
    history = seeded_session.query(PublishUnpublishHistory).one()
    assert history.reason == PublishUnpublishReason.MANUAL_UNPUBLISH
    assert history.goal_name == "資格A"


def test_unpublish_target_vocab_calls_delete_vocab(seeded_session, connected, fake_client):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    make_vocab_card(seeded_session, deck)
    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.VOCAB, deck.id)])
    fake_client.calls.clear()

    publish_local_service.unpublish_target(seeded_session, PublishTargetType.VOCAB, deck.id)

    assert fake_client.calls == [("delete_vocab", (_SERVER_URL, "fake-api-token", deck.id, 60))]


def test_unpublish_target_propagates_remote_failure_and_keeps_state(
    seeded_session, connected, fake_client
):
    goal = make_goal(seeded_session)
    make_schedule(seeded_session, goal)
    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.GANTT, goal.id)])
    fake_client.fail_on.add("delete_gantt")

    with pytest.raises(PublishServerUnreachableError):
        publish_local_service.unpublish_target(seeded_session, PublishTargetType.GANTT, goal.id)

    row = seeded_session.get(PublishTarget, 1)
    assert row.enabled is True  # 失敗時はローカル状態を変更しない


# ---- unpublish_goal_targets_best_effort（完了・中断） ------------------------------


def test_unpublish_goal_targets_best_effort_clears_state_despite_network_failure(
    seeded_session, connected, fake_client
):
    goal = make_goal(seeded_session, name="資格B")
    make_schedule(seeded_session, goal)
    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.GANTT, goal.id)])
    fake_client.fail_on.add("delete_gantt")

    publish_local_service.unpublish_goal_targets_best_effort(
        seeded_session, goal.id, PublishUnpublishReason.GOAL_COMPLETED
    )

    row = seeded_session.get(PublishTarget, 1)
    assert row.enabled is False
    history = seeded_session.query(PublishUnpublishHistory).one()
    assert history.reason == PublishUnpublishReason.GOAL_COMPLETED


def test_unpublish_goal_targets_best_effort_noop_without_connection(seeded_session):
    goal = make_goal(seeded_session)
    make_schedule(seeded_session, goal)
    # 接続無しで公開済み状態を直接作る（接続が切れた後も有効なtargetが残るケースの再現）。
    seeded_session.add(
        PublishTarget(
            target_type=PublishTargetType.GANTT, local_id=goal.id, goal_id=goal.id, enabled=True
        )
    )
    seeded_session.flush()

    publish_local_service.unpublish_goal_targets_best_effort(
        seeded_session, goal.id, PublishUnpublishReason.GOAL_ABANDONED
    )

    row = seeded_session.get(PublishTarget, 1)
    assert row.enabled is False
    assert seeded_session.query(PublishUnpublishHistory).count() == 1


def test_unpublish_goal_targets_best_effort_noop_when_nothing_published(seeded_session):
    goal = make_goal(seeded_session)
    publish_local_service.unpublish_goal_targets_best_effort(
        seeded_session, goal.id, PublishUnpublishReason.GOAL_COMPLETED
    )
    assert seeded_session.query(PublishUnpublishHistory).count() == 0


# ---- find_enabled_targets_for_goal / delete_remote_targets_silently（物理削除） -----


def test_delete_remote_targets_silently_records_no_history(seeded_session, connected, fake_client):
    goal = make_goal(seeded_session)
    make_schedule(seeded_session, goal)
    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.GANTT, goal.id)])

    targets = publish_local_service.find_enabled_targets_for_goal(seeded_session, goal.id)
    assert targets == [(PublishTargetType.GANTT, goal.id)]

    publish_local_service.delete_remote_targets_silently(seeded_session, targets)

    assert fake_client.calls[-1][0] == "delete_gantt"
    assert seeded_session.query(PublishUnpublishHistory).count() == 0  # D-27：履歴を残さない


def test_delete_remote_targets_silently_survives_network_failure(
    seeded_session, connected, fake_client
):
    fake_client.fail_on.add("delete_gantt")
    targets = [(PublishTargetType.GANTT, 1)]
    publish_local_service.delete_remote_targets_silently(seeded_session, targets)  # 例外にならない


def test_delete_remote_targets_silently_noop_with_empty_target_list(seeded_session):
    publish_local_service.delete_remote_targets_silently(seeded_session, [])  # 例外にならない


def test_delete_remote_targets_silently_noop_without_connection(seeded_session):
    publish_local_service.delete_remote_targets_silently(
        seeded_session, [(PublishTargetType.GANTT, 1)]
    )  # 例外にならない


def test_find_enabled_targets_for_goal_empty_when_nothing_published(seeded_session):
    goal = make_goal(seeded_session)
    assert publish_local_service.find_enabled_targets_for_goal(seeded_session, goal.id) == []


# ---- 単語帳デッキ単体の削除（目標は削除しない、孤立防止の後処理） -------------------


def test_has_published_target_for_vocab_deck_true_after_publish(
    seeded_session, connected, fake_client
):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    make_vocab_card(seeded_session, deck)
    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.VOCAB, deck.id)])
    assert (
        publish_local_service.has_published_target_for_vocab_deck(seeded_session, deck.id) is True
    )


def test_has_published_target_for_vocab_deck_false_when_never_published(seeded_session):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    assert (
        publish_local_service.has_published_target_for_vocab_deck(seeded_session, deck.id) is False
    )


def test_delete_vocab_deck_target_silently_removes_row_and_calls_delete_vocab(
    seeded_session, connected, fake_client
):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    make_vocab_card(seeded_session, deck)
    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.VOCAB, deck.id)])
    fake_client.calls.clear()

    publish_local_service.delete_vocab_deck_target_silently(seeded_session, deck.id)

    assert seeded_session.query(PublishTarget).count() == 0
    assert fake_client.calls == [("delete_vocab", (_SERVER_URL, "fake-api-token", deck.id, 60))]
    assert seeded_session.query(PublishUnpublishHistory).count() == 0  # 物理削除は履歴を残さない


def test_delete_vocab_deck_target_silently_noop_when_never_published(seeded_session):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    publish_local_service.delete_vocab_deck_target_silently(
        seeded_session, deck.id
    )  # 例外にならない


def test_delete_vocab_deck_target_silently_removes_disabled_row_without_remote_call(
    seeded_session,
):
    """一度も有効化されていない行（公開済みではない）は、リモート呼び出し無しで削除する。"""
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    seeded_session.add(
        PublishTarget(
            target_type=PublishTargetType.VOCAB, local_id=deck.id, goal_id=goal.id, enabled=False
        )
    )
    seeded_session.flush()

    publish_local_service.delete_vocab_deck_target_silently(seeded_session, deck.id)

    assert seeded_session.query(PublishTarget).count() == 0


def test_delete_vocab_deck_target_silently_skips_remote_call_without_connection(seeded_session):
    """接続されていない状態でも、有効なtarget行は例外にならず削除できる。"""
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    seeded_session.add(
        PublishTarget(
            target_type=PublishTargetType.VOCAB, local_id=deck.id, goal_id=goal.id, enabled=True
        )
    )
    seeded_session.flush()

    publish_local_service.delete_vocab_deck_target_silently(seeded_session, deck.id)
    assert seeded_session.query(PublishTarget).count() == 0


def test_has_published_targets_for_goal_true_after_publish(seeded_session, connected, fake_client):
    goal = make_goal(seeded_session)
    make_schedule(seeded_session, goal)
    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.GANTT, goal.id)])
    assert publish_local_service.has_published_targets_for_goal(seeded_session, goal.id) is True


def test_delete_vocab_deck_target_silently_survives_network_failure(
    seeded_session, connected, fake_client
):
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    make_vocab_card(seeded_session, deck)
    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.VOCAB, deck.id)])
    fake_client.fail_on.add("delete_vocab")

    publish_local_service.delete_vocab_deck_target_silently(
        seeded_session, deck.id
    )  # 例外にならない
    assert seeded_session.query(PublishTarget).count() == 0


# ---- sync_all_published（ローカル解答実績のWeb同期拡張） ---------------------------


def test_sync_all_published_requires_connection(seeded_session):
    with pytest.raises(PublishNotConnectedError):
        publish_local_service.sync_all_published(seeded_session)


def test_sync_all_published_skips_upload_when_not_stale(seeded_session, connected, fake_client):
    goal = make_goal(seeded_session)
    make_schedule(seeded_session, goal)
    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.GANTT, goal.id)])
    fake_client.calls.clear()

    publish_local_service.sync_all_published(seeded_session)

    assert fake_client.calls == []  # 内容が変わっていないため再アップロードしない


def test_sync_all_published_reuploads_stale_content(seeded_session, connected, fake_client):
    goal = make_goal(seeded_session)
    item, _column = make_schedule(seeded_session, goal)
    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.GANTT, goal.id)])
    fake_client.calls.clear()
    item.title = "改訂後"
    seeded_session.flush()

    views = publish_local_service.sync_all_published(seeded_session)

    assert fake_client.calls[0][0] == "upload_gantt"
    view = next(v for v in views if v.target_type == PublishTargetType.GANTT)
    assert view.is_stale is False
    assert view.last_sync_error is False


def test_sync_all_published_continues_after_one_target_fails(
    seeded_session, connected, fake_client
):
    """GANTT対象（アップロードが失敗する）とVOCAB対象（アップロードが成功する）が
    混在する状態で、GANTT側の1件の失敗がVOCAB側の同期を妨げないこと（test-coverage-reviewer
    レビュー2026-11-29：従来は両対象とも`upload_gantt`を使うため実質「両方失敗」になって
    おり、混在ケースを検証できていなかった不具合を修正）。
    """
    goal_a = make_goal(seeded_session, name="資格A")
    item_a, _ = make_schedule(seeded_session, goal_a)
    goal_b = make_goal(seeded_session, name="資格B")
    deck_b = make_vocab_deck(seeded_session, goal_b)
    card_b = make_vocab_card(seeded_session, deck_b)
    publish_local_service.publish_targets(
        seeded_session,
        [(PublishTargetType.GANTT, goal_a.id), (PublishTargetType.VOCAB, deck_b.id)],
    )
    item_a.title = "改訂A"
    card_b.term = "改訂B"
    seeded_session.flush()
    fake_client.fail_on.add("upload_gantt")

    views = publish_local_service.sync_all_published(seeded_session)

    errored = {(v.target_type, v.local_id) for v in views if v.last_sync_error}
    assert errored == {(PublishTargetType.GANTT, goal_a.id)}
    vocab_view = next(v for v in views if v.target_type == PublishTargetType.VOCAB)
    assert vocab_view.last_sync_error is False
    assert vocab_view.is_stale is False  # 正常に再アップロードされ最新化された
    uploaded_names = {name for name, _args in fake_client.calls}
    assert "upload_vocab" in uploaded_names


# ---- connect_with_new_account / connect_with_existing_account / disconnect ---------


def test_validate_server_url_rejects_non_http_scheme(seeded_session):
    with pytest.raises(ValidationError):
        publish_local_service.connect_with_new_account(
            seeded_session, "ftp://example.test", "alice", "password123"
        )


def test_validate_server_url_rejects_missing_hostname(seeded_session):
    with pytest.raises(ValidationError):
        publish_local_service.connect_with_new_account(
            seeded_session, "https:///path", "alice", "password123"
        )


def test_validate_server_url_accepts_public_ip_literal(seeded_session, monkeypatch):
    """リテラルの公開IPアドレスは、プライベート/ループバック等のいずれにも該当しないため
    受理されること（`publish_url_validation.validate_server_url`の内部アドレス判定分岐の
    正常系）。"""
    monkeypatch.setattr(publish_client_service, "create_account", lambda *a: None)
    monkeypatch.setattr(
        publish_client_service,
        "login",
        lambda *a: publish_client_service.LoginResult(csrf_token="csrf", session_cookie="cookie"),
    )
    monkeypatch.setattr(publish_client_service, "issue_api_token", lambda *a: "issued-token")
    monkeypatch.setattr(publish_token_storage, "save_token", lambda t: None)

    publish_local_service.connect_with_new_account(
        seeded_session, "http://8.8.8.8", "alice", "password123"
    )


@pytest.mark.parametrize(
    "server_url",
    [
        "http://localhost:8200",
        "http://LOCALHOST",
        "http://127.0.0.1",
        "http://[::1]",
        "http://10.0.0.5",
        "http://192.168.1.10",
        "http://169.254.1.1",
        "http://169.254.169.254",  # クラウドのメタデータサービス相当アドレス
        "http://224.0.0.1",
        "http://0.0.0.0",
    ],
)
def test_validate_server_url_rejects_internal_addresses(seeded_session, server_url):
    with pytest.raises(ValidationError):
        publish_local_service.connect_with_new_account(
            seeded_session, server_url, "alice", "password123"
        )


@pytest.mark.parametrize(
    "server_url",
    [
        "http://localhost:8200",
        "http://127.0.0.1",
        "http://10.0.0.5",
        "http://169.254.169.254",
    ],
)
def test_connect_with_existing_account_rejects_internal_addresses(seeded_session, server_url):
    """`connect_with_new_account`と対になる拒否系テスト（単位6、test-coverage-reviewer
    レビュー2026-12-02、HIGH：`connect_with_existing_account`の失敗系がゼロ件だった）。"""
    with pytest.raises(ValidationError):
        publish_local_service.connect_with_existing_account(
            seeded_session, server_url, "alice", "password123"
        )


def test_validate_server_url_rejects_hostname_resolving_to_an_internal_address(
    seeded_session, monkeypatch
):
    """ホスト名がIPリテラルでなくても、DNS解決後のアドレスで内部アドレス判定すること
    （単位6、injection-reviewerレビュー2026-12-01、HIGH：`127.0.0.1.nip.io`のような、
    ループバック等へ解決する公開ドメイン名で単位4時点の実装は検証を素通りしていた）。"""
    monkeypatch.setattr(
        publish_url_validation.socket,
        "getaddrinfo",
        lambda *a, **k: [(2, 1, 6, "", ("127.0.0.1", 0))],
    )
    with pytest.raises(ValidationError):
        publish_local_service.connect_with_new_account(
            seeded_session, "http://attacker-controlled.example", "alice", "password123"
        )


def test_validate_server_url_accepts_hostname_resolving_to_a_public_address(
    seeded_session, monkeypatch
):
    mock_public_dns(monkeypatch)
    monkeypatch.setattr(publish_client_service, "create_account", lambda *a: None)
    monkeypatch.setattr(
        publish_client_service,
        "login",
        lambda *a: publish_client_service.LoginResult(csrf_token="csrf", session_cookie="cookie"),
    )
    monkeypatch.setattr(publish_client_service, "issue_api_token", lambda *a: "issued-token")
    monkeypatch.setattr(publish_token_storage, "save_token", lambda t: None)

    publish_local_service.connect_with_new_account(
        seeded_session, _SERVER_URL, "alice", "password123"
    )


def test_validate_server_url_rejects_unresolvable_hostname(seeded_session, monkeypatch):
    import socket

    def _raise_gaierror(*_args, **_kwargs):
        raise socket.gaierror("Name or service not known")

    monkeypatch.setattr(publish_url_validation.socket, "getaddrinfo", _raise_gaierror)

    with pytest.raises(ValidationError):
        publish_local_service.connect_with_new_account(
            seeded_session, "http://does-not-resolve.invalid", "alice", "password123"
        )


def test_validate_server_url_rejects_trailing_dot_localhost(seeded_session):
    """`localhost.`（末尾ドット付きFQDN表記）も`localhost`と同じ扱いで拒否すること
    （単位6、injection-reviewerレビュー2026-12-01、HIGH。完全一致判定のみでは迂回できた）。"""
    with pytest.raises(ValidationError):
        publish_local_service.connect_with_new_account(
            seeded_session, "http://localhost.", "alice", "password123"
        )


def test_connect_with_new_account_creates_and_logs_in(seeded_session, monkeypatch):
    mock_public_dns(monkeypatch)
    calls = []
    monkeypatch.setattr(
        publish_client_service, "create_account", lambda *a: calls.append(("create_account", a))
    )
    monkeypatch.setattr(
        publish_client_service,
        "login",
        lambda *a: publish_client_service.LoginResult(csrf_token="csrf", session_cookie="cookie"),
    )
    monkeypatch.setattr(publish_client_service, "issue_api_token", lambda *a: "issued-token")
    saved_tokens = []
    monkeypatch.setattr(publish_token_storage, "save_token", lambda t: saved_tokens.append(t))

    publish_local_service.connect_with_new_account(
        seeded_session, _SERVER_URL, "alice", "password123"
    )

    assert calls[0] == ("create_account", (_SERVER_URL, "alice", "password123", 60))
    assert saved_tokens == ["issued-token"]
    settings = settings_service.get_app_settings(seeded_session)
    assert settings.publish_connection.connected is True
    assert settings.publish_connection.username == "alice"


def test_disconnect_clears_token_and_connection_state(seeded_session, connected, monkeypatch):
    cleared = []
    monkeypatch.setattr(publish_token_storage, "clear_token", lambda: cleared.append(True))

    publish_local_service.disconnect(seeded_session)

    assert cleared == [True]
    settings = settings_service.get_app_settings(seeded_session)
    assert settings.publish_connection.connected is False
    assert settings.publish_connection.username == ""
    assert settings.publish_connection.server_url == _SERVER_URL  # URLは残す


def test_connect_with_existing_account_skips_create_account(seeded_session, monkeypatch):
    mock_public_dns(monkeypatch)
    create_calls = []
    monkeypatch.setattr(publish_client_service, "create_account", lambda *a: create_calls.append(a))
    monkeypatch.setattr(
        publish_client_service,
        "login",
        lambda *a: publish_client_service.LoginResult(csrf_token="csrf", session_cookie="cookie"),
    )
    monkeypatch.setattr(publish_client_service, "issue_api_token", lambda *a: "issued-token")
    monkeypatch.setattr(publish_token_storage, "save_token", lambda t: None)

    publish_local_service.connect_with_existing_account(
        seeded_session, _SERVER_URL, "alice", "password123"
    )

    assert create_calls == []  # 既存アカウントへの再接続はアカウント作成APIを呼ばない
    settings = settings_service.get_app_settings(seeded_session)
    assert settings.publish_connection.connected is True


# ---- list_history -----------------------------------------------------------------


def test_list_history_returns_newest_first(seeded_session, connected, fake_client):
    goal = make_goal(seeded_session, name="資格A")
    make_schedule(seeded_session, goal)
    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.GANTT, goal.id)])
    publish_local_service.unpublish_target(seeded_session, PublishTargetType.GANTT, goal.id)
    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.GANTT, goal.id)])
    publish_local_service.unpublish_target(seeded_session, PublishTargetType.GANTT, goal.id)

    history = publish_local_service.list_history(seeded_session)

    assert len(history) == 2
    assert all(h.reason == PublishUnpublishReason.MANUAL_UNPUBLISH for h in history)


def test_record_history_falls_back_to_empty_label_when_deck_already_gone(
    seeded_session, connected, fake_client
):
    """防御的分岐：`local_id`にFK制約が無いため、理論上はデッキが既に存在しない
    `PublishTarget`行を扱うことがありうる（`vocab_service.get_deck`がNotFoundError）。
    """
    goal = make_goal(seeded_session, name="資格A")
    seeded_session.add(
        PublishTarget(
            target_type=PublishTargetType.VOCAB, local_id=999999, goal_id=goal.id, enabled=True
        )
    )
    seeded_session.flush()

    publish_local_service.unpublish_goal_targets_best_effort(
        seeded_session, goal.id, PublishUnpublishReason.GOAL_COMPLETED
    )

    history = seeded_session.query(PublishUnpublishHistory).one()
    assert history.target_label == ""


# ---- sync_all_published: VOCABターゲットの解答実績アップロード ----------------------


def test_sync_all_published_syncs_pending_answers_for_vocab_target(
    seeded_session, connected, fake_client
):
    """開発Todo_Web版問題集・ガント充実_v1.0 D-7：ローカル→Webの解答アップロードは
    廃止（片方向のみ）。内容に変化が無ければVOCABターゲットも再アップロードしない。"""
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    make_vocab_card(seeded_session, deck)
    publish_local_service.publish_targets(seeded_session, [(PublishTargetType.VOCAB, deck.id)])
    fake_client.calls.clear()

    publish_local_service.sync_all_published(seeded_session)

    call_names = [name for name, _args in fake_client.calls]
    assert call_names == []


# ---- import_remote_answers（開発Todo_Web版問題集・ガント充実_v1.0 D-7） -----------


def test_import_remote_answers_requires_connection(seeded_session):
    with pytest.raises(PublishNotConnectedError):
        publish_local_service.import_remote_answers(seeded_session)


def test_import_remote_answers_delegates_and_returns_result(seeded_session, connected, monkeypatch):
    """Web版問題集での回答はワードノートの成績（`vocab_answer_log`）へ取り込まれる。"""
    goal = make_goal(seeded_session)
    deck = make_vocab_deck(seeded_session, goal)
    card = make_vocab_card(seeded_session, deck)
    monkeypatch.setattr(
        publish_client_service,
        "fetch_vocab_answers",
        lambda *a: [
            {
                "local_deck_id": deck.id,
                "local_card_id": card.id,
                "is_correct": True,
                "answered_at": "2026-01-02T09:00:00+00:00",
                "client_answer_uuid": "web-uuid-1",
            }
        ],
    )

    result = publish_local_service.import_remote_answers(seeded_session)

    assert result.imported_count == 1
    assert result.skipped_count == 0
