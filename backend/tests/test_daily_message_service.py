"""daily_message_service のテスト（データ構造編5.5・6.2 GET /daily-message、
ロジック・プロンプト編17.4、実装フェーズ分割計画書Phase5完了条件
「今日の一言が同日中に再生成されない」、未決事項L-04「目標ごとの独立生成」）。
"""

import datetime as dt

import pytest

from app.ai import client as ai_client
from app.ai import rate_limiter
from app.ai.exceptions import AiError
from app.constants.enums import ExamDateType, GoalCategory, GoalStatus, QualityMetricType
from app.models.ai import AiConversation
from app.models.goal import ExamSubject, Goal
from app.models.material import Material
from app.models.record import DailyMessage
from app.models.work import WorkAssignment
from app.services import daily_message_service


@pytest.fixture(autouse=True)
def _no_rate_limit_sleep(monkeypatch):
    monkeypatch.setattr(rate_limiter, "wait_for_interval", lambda *args, **kwargs: None)


@pytest.fixture(autouse=True)
def _ai_configured(monkeypatch):
    """get_or_generateはAI呼び出し前にai_client.is_authenticated()を確認する（S-4 4-1）。

    実機のNewtonX ADK設定（ローカルの認証キャッシュ）に依存させず、本ファイルの
    大半のテストは「AI設定済み」を前提に固定する。未設定時の分岐は
    test_get_or_generate_returns_fallback_* が個別にFalseへ上書きして検証する。
    """
    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: True)


@pytest.fixture(autouse=True)
def _cleanup_committed_rows(seeded_session):
    """get_or_generateはAI呼び出し失敗時にcommitする（ai_logのエラー記録を残すため、
    16.8）。後始末パターンはtest_daily_feedback_service.pyと同じ。
    """
    yield
    from app.models.base import Base

    seeded_session.rollback()
    for table in reversed(Base.metadata.sorted_tables):
        seeded_session.execute(table.delete())
    seeded_session.commit()


def _make_goal(session, name="目標A"):
    goal = Goal(name=name, start_date=dt.date(2026, 1, 1), status=GoalStatus.ACTIVE)
    session.add(goal)
    session.flush()
    return goal


def _make_subject(session, goal, **overrides):
    defaults = dict(
        goal_id=goal.id,
        name="科目A",
        exam_date_type=ExamDateType.FIXED,
        exam_date_fixed=dt.date(2026, 12, 1),
        display_order=1,
    )
    defaults.update(overrides)
    subject = ExamSubject(**defaults)
    session.add(subject)
    session.flush()
    return subject


def _make_material(session, goal, **overrides):
    defaults = dict(
        goal_id=goal.id,
        name="教材A",
        start_date=dt.date(2026, 1, 1),
        due_date=dt.date(2026, 12, 31),
        quality_metric_type=QualityMetricType.NONE,
        display_order=1,
    )
    defaults.update(overrides)
    material = Material(**defaults)
    session.add(material)
    session.flush()
    return material


def _stub_send_message(monkeypatch, *, response="今日も頑張りましょう", raise_exc=None):
    calls = []

    def _fake(session, *, chat_uid, message):
        calls.append({"chat_uid": chat_uid, "message": message})
        if raise_exc is not None:
            raise raise_exc
        return ai_client.SendResult(response_text=response, latency_ms=50)

    monkeypatch.setattr(ai_client, "send_message", _fake)
    monkeypatch.setattr(
        ai_client,
        "create_chat_in_folder_by_name",
        lambda session, *, assistant_uid, folder_name, title: f"chat-uid-{len(calls)}",
    )
    return calls


def test_get_or_generate_raises_when_prompt_template_missing(seeded_session):
    from app.constants.enums import AiPurpose
    from app.models.setting import PromptTemplate
    from app.services.exceptions import ValidationError

    seeded_session.query(PromptTemplate).filter_by(purpose=AiPurpose.DAILY_MESSAGE.value).delete()
    seeded_session.flush()

    with pytest.raises(ValidationError):
        daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))


def test_get_or_generate_creates_on_first_call(seeded_session, monkeypatch):
    goal = _make_goal(seeded_session)
    _make_material(seeded_session, goal)
    calls = _stub_send_message(monkeypatch)

    result = daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))

    assert len(result) == 1
    assert result[0].target_date == dt.date(2026, 8, 24)
    assert result[0].goal_id == goal.id
    assert result[0].body == "今日も頑張りましょう"
    assert len(calls) == 1
    assert seeded_session.query(DailyMessage).count() == 1


def test_get_or_generate_does_not_regenerate_same_day(seeded_session, monkeypatch):
    goal = _make_goal(seeded_session)
    _make_material(seeded_session, goal)
    calls = _stub_send_message(monkeypatch)

    first = daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))
    second = daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))

    assert first[0].generated_at == second[0].generated_at
    assert len(calls) == 1  # 2回目はAI呼び出しをしない


def test_get_or_generate_scopes_conversation_to_goal(seeded_session, monkeypatch):
    """未決事項L-04: 会話は目標ごとにスコープされ、goal_idがNULLにならないこと
    （weekly_summary_serviceと同じ goal=goal パターン）。"""
    goal = _make_goal(seeded_session)
    _make_material(seeded_session, goal)
    _stub_send_message(monkeypatch)

    daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))

    conversation = seeded_session.query(AiConversation).one()
    assert conversation.goal_id == goal.id
    assert conversation.folder_uid is None
    assert conversation.last_parent_order == 1


def test_get_or_generate_zero_active_goals_is_goal_independent(seeded_session, monkeypatch):
    """ACTIVEな目標が1件も無い日は、従来通りgoal_id=NULLの1件のみ生成すること。"""
    _stub_send_message(monkeypatch)

    result = daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))

    assert len(result) == 1
    assert result[0].goal_id is None
    conversation = seeded_session.query(AiConversation).one()
    assert conversation.goal_id is None


def test_get_or_generate_zero_active_goals_does_not_regenerate_same_day(
    seeded_session, monkeypatch
):
    calls = _stub_send_message(monkeypatch)

    first = daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))
    second = daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))

    assert first[0].generated_at == second[0].generated_at
    assert len(calls) == 1


def test_get_or_generate_creates_independent_message_per_goal_without_cross_contamination(
    seeded_session, monkeypatch
):
    """ユーザーの懸念に直接対応する回帰テスト: 目標Aの生成呼び出しに目標Bの情報が
    混入しないこと（逆も同様）。良い方の目標に引っ張られた楽観的な一言が生成される
    リスクを構造的に排除する（未決事項L-04）。
    """
    goal_a = _make_goal(seeded_session, name="目標A")
    goal_b = _make_goal(seeded_session, name="目標B")
    _make_subject(seeded_session, goal_a, name="科目Aのみ")
    _make_subject(seeded_session, goal_b, name="科目Bのみ")
    calls = _stub_send_message(monkeypatch)

    result = daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))

    assert len(result) == 2
    assert {message.goal_id for message in result} == {goal_a.id, goal_b.id}
    assert len(calls) == 2

    call_by_goal_name = {}
    for call in calls:
        if "科目Aのみ" in call["message"]:
            call_by_goal_name["目標A"] = call["message"]
        elif "科目Bのみ" in call["message"]:
            call_by_goal_name["目標B"] = call["message"]

    assert "科目Bのみ" not in call_by_goal_name["目標A"]
    assert "科目Aのみ" not in call_by_goal_name["目標B"]
    assert "目標A" not in call_by_goal_name["目標B"]
    assert "目標B" not in call_by_goal_name["目標A"]


def test_get_or_generate_only_generates_for_newly_active_goal(seeded_session, monkeypatch):
    """日中に新たにACTIVEになった目標があった場合、既存の目標のメッセージは
    再生成せず、新規目標の分だけ追加生成すること。"""
    goal_a = _make_goal(seeded_session, name="目標A")
    _make_material(seeded_session, goal_a)
    calls = _stub_send_message(monkeypatch, response="目標Aの一言")

    first = daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))
    assert len(first) == 1
    assert len(calls) == 1

    goal_b = _make_goal(seeded_session, name="目標B")
    _make_material(seeded_session, goal_b)
    calls2 = _stub_send_message(monkeypatch, response="目標Bの一言")

    second = daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))

    assert len(second) == 2
    assert len(calls2) == 1  # 目標Aは再生成されない
    by_goal = {message.goal_id: message for message in second}
    assert by_goal[goal_a.id].body == "目標Aの一言"  # 既存のまま
    assert by_goal[goal_b.id].body == "目標Bの一言"  # 新規生成分


def test_get_or_generate_raises_when_ai_fails_and_does_not_save_partial_message(
    seeded_session, monkeypatch
):
    goal = _make_goal(seeded_session)
    _make_material(seeded_session, goal)
    _stub_send_message(monkeypatch, raise_exc=AiError("通信失敗"))

    with pytest.raises(AiError):
        daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))

    assert seeded_session.query(DailyMessage).count() == 0


# --- 対象の拡張（EXAM・WORK、READINGは対象外のまま。要件定義書R-77、
# --- 実装フェーズ分割計画書Phase22） ---


def _make_work_goal(session, name="仕事目標A"):
    goal = Goal(
        category=GoalCategory.WORK,
        name=name,
        start_date=dt.date(2026, 1, 1),
        status=GoalStatus.ACTIVE,
    )
    session.add(goal)
    session.flush()
    return goal


def _make_work_assignment(session, goal, **overrides):
    defaults = dict(
        goal_id=goal.id, expected_content="想定業務内容", start_date=dt.date(2026, 1, 1)
    )
    defaults.update(overrides)
    work_assignment = WorkAssignment(**defaults)
    session.add(work_assignment)
    session.flush()
    return work_assignment


def _make_reading_goal(session, name="読書目標A"):
    goal = Goal(
        category=GoalCategory.READING,
        name=name,
        start_date=dt.date(2026, 1, 1),
        status=GoalStatus.ACTIVE,
    )
    session.add(goal)
    session.flush()
    return goal


def test_get_or_generate_includes_work_goal(seeded_session, monkeypatch):
    """仕事目標（category=WORK）は今日の一言の対象に含める（要件定義書R-77）。"""
    goal = _make_work_goal(seeded_session)
    _make_work_assignment(seeded_session, goal)
    calls = _stub_send_message(monkeypatch, response="今日もお疲れさまでした")

    result = daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))

    assert len(result) == 1
    assert result[0].goal_id == goal.id
    assert result[0].body == "今日もお疲れさまでした"
    assert len(calls) == 1


def test_get_or_generate_excludes_reading_goal(seeded_session, monkeypatch):
    """読書目標（category=READING）は今日の一言の対象外のまま（要件定義書6.10）。"""
    _make_reading_goal(seeded_session)
    _stub_send_message(monkeypatch)

    result = daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))

    # ACTIVEな対象目標（EXAM・WORK）が0件のため、goal_id=NULLの1件のみ生成される。
    assert len(result) == 1
    assert result[0].goal_id is None


def test_get_or_generate_work_and_exam_goals_do_not_cross_contaminate(seeded_session, monkeypatch):
    """仕事目標と資格試験目標が同時にACTIVEでも、互いの情報が混入しないこと（未決事項L-04）。"""
    exam_goal = _make_goal(seeded_session, name="資格目標A")
    _make_subject(seeded_session, exam_goal, name="科目Xのみ")
    work_goal = _make_work_goal(seeded_session, name="仕事目標B")
    _make_work_assignment(seeded_session, work_goal, expected_content="案件Yのみ")
    calls = _stub_send_message(monkeypatch)

    result = daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))

    assert len(result) == 2
    assert {message.goal_id for message in result} == {exam_goal.id, work_goal.id}

    call_by_goal = {}
    for call in calls:
        if "科目Xのみ" in call["message"]:
            call_by_goal["exam"] = call["message"]
        elif "案件Yのみ" in call["message"]:
            call_by_goal["work"] = call["message"]

    assert "案件Yのみ" not in call_by_goal["exam"]
    assert "科目Xのみ" not in call_by_goal["work"]


# --- AI未設定時のフォールバック（S-4 4-1、GET /daily-message はAI必須のままではなく
# --- 固定文言のフォールバックを返す） ---


def test_get_or_generate_returns_fallback_without_calling_ai_when_unconfigured(
    seeded_session, monkeypatch
):
    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: False)
    goal = _make_goal(seeded_session)
    _make_material(seeded_session, goal)
    calls = _stub_send_message(monkeypatch)

    result = daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))

    assert len(result) == 1
    assert result[0].goal_id == goal.id
    assert result[0].is_fallback is True
    assert result[0].body == ""
    assert len(calls) == 0  # AI呼び出し自体を行わない
    assert seeded_session.query(DailyMessage).count() == 0  # DBへは保存しない


def test_get_or_generate_returns_fallback_per_active_goal_when_unconfigured(
    seeded_session, monkeypatch
):
    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: False)
    goal_a = _make_goal(seeded_session, name="目標A")
    goal_b = _make_goal(seeded_session, name="目標B")
    _make_material(seeded_session, goal_a)
    _make_material(seeded_session, goal_b)

    result = daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))

    assert {message.goal_id for message in result} == {goal_a.id, goal_b.id}
    assert all(message.is_fallback for message in result)


def test_get_or_generate_returns_fallback_goal_independent_when_no_active_goals(
    seeded_session, monkeypatch
):
    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: False)

    result = daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))

    assert len(result) == 1
    assert result[0].goal_id is None
    assert result[0].is_fallback is True


def test_get_or_generate_switches_back_to_real_generation_once_ai_is_configured(
    seeded_session, monkeypatch
):
    """フォールバックは永続化しないため、AI設定後の再取得で通常の生成に切り替わること。"""
    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: False)
    goal = _make_goal(seeded_session)
    _make_material(seeded_session, goal)

    fallback_result = daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))
    assert fallback_result[0].is_fallback is True

    monkeypatch.setattr(ai_client, "is_authenticated", lambda session: True)
    calls = _stub_send_message(monkeypatch, response="設定後の一言")

    real_result = daily_message_service.get_or_generate(seeded_session, dt.date(2026, 8, 24))

    assert real_result[0].is_fallback is False
    assert real_result[0].body == "設定後の一言"
    assert len(calls) == 1
