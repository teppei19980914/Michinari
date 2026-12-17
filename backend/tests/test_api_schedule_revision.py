"""AIによるスケジュール修正案のAPIテスト（開発Todo_スケジュール・ガントチャート_v1.1
13.7・13.10、単位5）。

検証ルールの分岐・AI呼び出し自体はtest_schedule_revision_service.pyで検証済みのため、
ここではAPI層の配線（ステータスコード・エラーコード・認可境界）を中心に確認する。
実際のAI基盤へは接続せず、`tests.ai_chat_fakes.FakeAi`で差し替える。
"""

import datetime as dt

import pytest

from app.ai import rate_limiter
from app.constants.enums import GoalStatus
from app.models.goal import Goal
from tests import schedule_helpers
from tests.ai_chat_fakes import FakeAi

_TODAY_ISO = "2026-11-25"

# 固定の日付リテラルは、実際のカレンダー日付がそこへ追いついた時点で「過去日」に化けて
# 失敗する（過去の同種の不具合〈PR #148〉と同じ原因。D-41で再発を確認し、同じ対策＝
# 実行時の`dt.date.today()`基準の動的な日付へ統一する）。
_ITEM_START = dt.date.today() + dt.timedelta(days=365)
_ITEM_END = _ITEM_START + dt.timedelta(days=9)
_ITEM_START_ISO = _ITEM_START.isoformat()
_ITEM_END_ISO = _ITEM_END.isoformat()
_PROPOSED_START_ISO = (_ITEM_START + dt.timedelta(days=4)).isoformat()
_PROPOSED_END_ISO = (_ITEM_START + dt.timedelta(days=14)).isoformat()
_STALE_END_ISO = (_ITEM_START + dt.timedelta(days=19)).isoformat()


@pytest.fixture(autouse=True)
def _no_rate_limit_sleep(monkeypatch):
    monkeypatch.setattr(rate_limiter, "wait_for_interval", lambda *args, **kwargs: None)


def _create_goal(client, name: str = "目標A") -> dict:
    return client.post("/api/v1/goals", json={"name": name, "start_date": "2026-01-01"}).json()


def _create_item(client, goal_id: int, *, start: str, end: str) -> dict:
    response = client.put(
        f"/api/v1/goals/{goal_id}/schedule",
        json={
            "revision": 0,
            "items": [
                {
                    "title": "作業項目A",
                    "planned_start_date": start,
                    "planned_end_date": end,
                    "status": "NOT_STARTED",
                }
            ],
        },
    )
    assert response.status_code == 200, response.text
    return response.json()["items"][0]


def _change_block(item_id: int, start: str, end: str, reason: str = "遅れています") -> str:
    return f"種類: 変更\n行ID: {item_id}\n予定開始日: {start}\n予定終了日: {end}\n理由: {reason}"


def test_generate_endpoint_returns_a_proposal_for_manual_trigger(client, monkeypatch):
    goal = _create_goal(client)
    item = _create_item(client, goal["id"], start=_ITEM_START_ISO, end=_ITEM_END_ISO)
    FakeAi(monkeypatch, (_change_block(item["id"], _PROPOSED_START_ISO, _PROPOSED_END_ISO),))

    response = client.post(
        f"/api/v1/goals/{goal['id']}/schedule/revision-proposals",
        json={"trigger": "MANUAL"},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["proposal"] is not None
    assert body["proposal"]["status"] == "PENDING"
    assert body["proposal"]["items"][0]["is_stale"] is False
    assert body["proposal"]["items"][0]["proposed_planned_start_date"] == _PROPOSED_START_ISO


def test_generate_endpoint_requires_record_date_for_auto_trigger(client):
    goal = _create_goal(client)
    _create_item(client, goal["id"], start="2026-01-01", end="2026-01-05")

    response = client.post(
        f"/api/v1/goals/{goal['id']}/schedule/revision-proposals",
        json={"trigger": "AUTO"},
    )

    assert response.status_code == 400, response.text
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_generate_endpoint_returns_null_proposal_when_auto_has_no_delay(client, monkeypatch):
    """「遅れなし」はサーバが解決する実際の論理日（`goal_service.resolve_today`）を基準に
    判定される（`record_date`はあくまで記録用のメタデータで、遅れ判定には使われない、
    `app/api/schedule_revision.py`参照）。そのため行の予定開始日は、実行時点の実際の日付を
    基準に未来側へ固定日数ずらして組み立てる必要がある（2026-11-25等の日付リテラルを
    ハードコードすると、実際のカレンダー日付がそこへ追いついた時点で「遅れあり」に
    化けて失敗する。過去の同種の不具合〈PR #148〉と同じ原因のため、同じ対策＝実行時の
    `dt.date.today()`基準の動的な日付に倣う）。"""
    future_start = dt.date.today() + dt.timedelta(days=365)
    future_end = future_start + dt.timedelta(days=9)
    goal = _create_goal(client)
    _create_item(client, goal["id"], start=future_start.isoformat(), end=future_end.isoformat())
    fake = FakeAi(monkeypatch, ("総評: 対象なし",))

    response = client.post(
        f"/api/v1/goals/{goal['id']}/schedule/revision-proposals",
        json={"trigger": "AUTO", "record_date": _TODAY_ISO},
    )

    assert response.status_code == 200, response.text
    assert response.json()["proposal"] is None
    assert fake.sent == []


def test_generate_endpoint_rejects_closed_goal(seeded_session, client):
    goal = schedule_helpers.make_goal(seeded_session, status=GoalStatus.CLOSED_WITH_RESULT)

    response = client.post(
        f"/api/v1/goals/{goal.id}/schedule/revision-proposals",
        json={"trigger": "MANUAL"},
    )

    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "INVALID_STATE_TRANSITION"


def test_decide_endpoint_rejects_closed_goal(seeded_session, client, monkeypatch):
    goal = _create_goal(client)
    item = _create_item(client, goal["id"], start=_ITEM_START_ISO, end=_ITEM_END_ISO)
    FakeAi(monkeypatch, (_change_block(item["id"], _PROPOSED_START_ISO, _PROPOSED_END_ISO),))
    generated = client.post(
        f"/api/v1/goals/{goal['id']}/schedule/revision-proposals",
        json={"trigger": "MANUAL"},
    ).json()
    proposal_id = generated["proposal"]["id"]
    proposal_item_id = generated["proposal"]["items"][0]["id"]

    # 修正案の生成後に目標がクローズされた場合（D-54/D-58のガードは生成時点のみ、13.7）。
    goal_row = seeded_session.get(Goal, goal["id"])
    goal_row.status = GoalStatus.CLOSED_WITH_RESULT
    seeded_session.flush()

    response = client.post(
        f"/api/v1/goals/{goal['id']}/schedule/revision-proposals/{proposal_id}/decisions",
        json={"decisions": [{"proposal_item_id": proposal_item_id, "decision": "APPROVED"}]},
    )

    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "INVALID_STATE_TRANSITION"


def test_decide_endpoint_approves_a_change_and_bumps_the_revision(client, monkeypatch):
    goal = _create_goal(client)
    item = _create_item(client, goal["id"], start=_ITEM_START_ISO, end=_ITEM_END_ISO)
    FakeAi(monkeypatch, (_change_block(item["id"], _PROPOSED_START_ISO, _PROPOSED_END_ISO),))
    generated = client.post(
        f"/api/v1/goals/{goal['id']}/schedule/revision-proposals",
        json={"trigger": "MANUAL"},
    ).json()
    proposal_id = generated["proposal"]["id"]
    proposal_item_id = generated["proposal"]["items"][0]["id"]

    response = client.post(
        f"/api/v1/goals/{goal['id']}/schedule/revision-proposals/{proposal_id}/decisions",
        json={"decisions": [{"proposal_item_id": proposal_item_id, "decision": "APPROVED"}]},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["outcomes"] == [
        {"proposal_item_id": proposal_item_id, "applied": True, "blocked_reason": None}
    ]
    assert body["proposal"]["status"] == "RESOLVED"

    schedule = client.get(f"/api/v1/goals/{goal['id']}/schedule").json()
    assert schedule["items"][0]["planned_start_date"] == _PROPOSED_START_ISO
    assert schedule["items"][0]["planned_end_date"] == _PROPOSED_END_ISO
    assert schedule["revision"] == 2  # 保存(1)→承認(2)


def test_decide_endpoint_marks_a_stale_row_without_applying_it(client, monkeypatch):
    goal = _create_goal(client)
    item = _create_item(client, goal["id"], start=_ITEM_START_ISO, end=_ITEM_END_ISO)
    FakeAi(monkeypatch, (_change_block(item["id"], _PROPOSED_START_ISO, _PROPOSED_END_ISO),))
    generated = client.post(
        f"/api/v1/goals/{goal['id']}/schedule/revision-proposals",
        json={"trigger": "MANUAL"},
    ).json()
    proposal_id = generated["proposal"]["id"]
    proposal_item_id = generated["proposal"]["items"][0]["id"]

    # スケジュール画面で既に編集済み（before値と現在値が一致しない状態、D-59）。
    client.put(
        f"/api/v1/goals/{goal['id']}/schedule",
        json={
            "revision": 1,
            "items": [
                {
                    "id": item["id"],
                    "title": "作業項目A",
                    "planned_start_date": _ITEM_START_ISO,
                    "planned_end_date": _STALE_END_ISO,
                    "status": "NOT_STARTED",
                }
            ],
        },
    )

    response = client.post(
        f"/api/v1/goals/{goal['id']}/schedule/revision-proposals/{proposal_id}/decisions",
        json={"decisions": [{"proposal_item_id": proposal_item_id, "decision": "APPROVED"}]},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["outcomes"] == [
        {
            "proposal_item_id": proposal_item_id,
            "applied": False,
            "blocked_reason": "STALE_BEFORE_VALUE",
        }
    ]
    assert body["proposal"]["items"][0]["decision"] == "PENDING"
    assert body["proposal"]["items"][0]["is_stale"] is True
    assert body["proposal"]["status"] == "PENDING"


def test_decide_endpoint_marks_an_invalid_override_without_applying_it(client, monkeypatch):
    """開発Todo_スケジュール・ガントチャート_検証修正_v1.0.md 修正1：13.5の制約に反する
    上書き（進行中の行の予定開始日変更）は、STALEと同じく行単位の結果
    （`INVALID_PLANNED_DATE`）で返り、未判断のまま残る。
    """
    goal = _create_goal(client)
    put_response = client.put(
        f"/api/v1/goals/{goal['id']}/schedule",
        json={
            "revision": 0,
            "items": [
                {
                    "title": "作業項目A",
                    "planned_start_date": _ITEM_START_ISO,
                    "planned_end_date": _ITEM_END_ISO,
                    "status": "IN_PROGRESS",
                    "actual_start_date": dt.date.today().isoformat(),
                }
            ],
        },
    )
    assert put_response.status_code == 200, put_response.text
    item = put_response.json()["items"][0]
    FakeAi(monkeypatch, (_change_block(item["id"], _ITEM_START_ISO, _PROPOSED_END_ISO),))
    generated = client.post(
        f"/api/v1/goals/{goal['id']}/schedule/revision-proposals",
        json={"trigger": "MANUAL"},
    ).json()
    proposal_id = generated["proposal"]["id"]
    proposal_item_id = generated["proposal"]["items"][0]["id"]

    response = client.post(
        f"/api/v1/goals/{goal['id']}/schedule/revision-proposals/{proposal_id}/decisions",
        json={
            "decisions": [
                {
                    "proposal_item_id": proposal_item_id,
                    "decision": "APPROVED",
                    "planned_start_date": _PROPOSED_START_ISO,
                }
            ]
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["outcomes"] == [
        {
            "proposal_item_id": proposal_item_id,
            "applied": False,
            "blocked_reason": "INVALID_PLANNED_DATE",
        }
    ]
    assert body["proposal"]["items"][0]["decision"] == "PENDING"
    assert body["proposal"]["status"] == "PENDING"


def test_decide_endpoint_rejects_a_proposal_that_is_not_pending(client, monkeypatch):
    goal = _create_goal(client)
    item = _create_item(client, goal["id"], start=_ITEM_START_ISO, end=_ITEM_END_ISO)
    FakeAi(monkeypatch, (_change_block(item["id"], _PROPOSED_START_ISO, _PROPOSED_END_ISO),))
    generated = client.post(
        f"/api/v1/goals/{goal['id']}/schedule/revision-proposals",
        json={"trigger": "MANUAL"},
    ).json()
    proposal_id = generated["proposal"]["id"]
    proposal_item_id = generated["proposal"]["items"][0]["id"]
    client.post(
        f"/api/v1/goals/{goal['id']}/schedule/revision-proposals/{proposal_id}/decisions",
        json={"decisions": [{"proposal_item_id": proposal_item_id, "decision": "REJECTED"}]},
    )

    response = client.post(
        f"/api/v1/goals/{goal['id']}/schedule/revision-proposals/{proposal_id}/decisions",
        json={"decisions": [{"proposal_item_id": proposal_item_id, "decision": "APPROVED"}]},
    )

    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "SCHEDULE_REVISION_PROPOSAL_NOT_PENDING"


def test_decide_endpoint_returns_not_found_for_an_unknown_proposal(client):
    goal = _create_goal(client)

    response = client.post(
        f"/api/v1/goals/{goal['id']}/schedule/revision-proposals/999999/decisions",
        json={"decisions": []},
    )

    assert response.status_code == 404, response.text
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_decide_endpoint_returns_not_found_when_proposal_belongs_to_another_goal(
    client, monkeypatch
):
    goal_a = _create_goal(client, "目標A")
    goal_b = _create_goal(client, "目標B")
    item = _create_item(client, goal_a["id"], start=_ITEM_START_ISO, end=_ITEM_END_ISO)
    FakeAi(monkeypatch, (_change_block(item["id"], _PROPOSED_START_ISO, _PROPOSED_END_ISO),))
    generated = client.post(
        f"/api/v1/goals/{goal_a['id']}/schedule/revision-proposals",
        json={"trigger": "MANUAL"},
    ).json()
    proposal_id = generated["proposal"]["id"]

    response = client.post(
        f"/api/v1/goals/{goal_b['id']}/schedule/revision-proposals/{proposal_id}/decisions",
        json={"decisions": []},
    )

    assert response.status_code == 404, response.text
    assert response.json()["error"]["code"] == "NOT_FOUND"
