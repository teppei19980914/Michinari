"""復習クイズの出題選択・解答記録・テーマ変更時の削除のテスト（AI非依存）。"""

import datetime as dt

import pytest
from sqlalchemy import select

from app.constants.app_setting_keys import QUIZ_DAILY_LIMIT, QUIZ_INTERVAL_DAYS
from app.constants.enums import GoalCategory, GoalStatus
from app.models.goal import Goal
from app.models.quiz import QuizAnswerLog, QuizQuestion
from app.models.recap import RecapTheme
from app.models.setting import AppSetting
from app.models.vocab import VocabAnswerLog
from app.services import quiz_service
from app.services.exceptions import NotFoundError
from tests.diary_helpers import make_exam_goal
from tests.vocab_helpers import make_card, make_deck

TODAY = dt.date(2026, 3, 20)


def _set_setting(session, key, value):
    row = session.scalar(select(AppSetting).where(AppSetting.key == key))
    row.value = value
    session.flush()


def _make_theme(session, goal) -> RecapTheme:
    theme = RecapTheme(goal_id=goal.id, name="テーマ", body="本文")
    session.add(theme)
    session.flush()
    return theme


def _make_question(
    session, theme, *, next_due_date, interval_index=0, last_answered_at=None
) -> QuizQuestion:
    question = QuizQuestion(
        theme_id=theme.id,
        question_text="問題文",
        choice_1="A",
        choice_2="B",
        choice_3="C",
        choice_4="D",
        correct_choice_index=1,
        explanation="解説",
        citation_date=dt.date(2026, 3, 9),
        interval_index=interval_index,
        next_due_date=next_due_date,
        last_answered_at=last_answered_at,
    )
    session.add(question)
    session.flush()
    return question


def _make_vocab_question(
    session, card, *, next_due_date, interval_index=0, last_answered_at=None
) -> QuizQuestion:
    question = QuizQuestion(
        vocab_card_id=card.id,
        question_text="問題文",
        choice_1="A",
        choice_2="B",
        choice_3="C",
        choice_4="D",
        correct_choice_index=1,
        explanation="解説",
        citation_date=None,
        interval_index=interval_index,
        next_due_date=next_due_date,
        last_answered_at=last_answered_at,
    )
    session.add(question)
    session.flush()
    return question


def test_get_due_questions_returns_only_questions_due_today_or_earlier(seeded_session):
    goal = make_exam_goal(seeded_session)
    theme = _make_theme(seeded_session, goal)
    due = _make_question(seeded_session, theme, next_due_date=TODAY)
    _make_question(seeded_session, theme, next_due_date=TODAY + dt.timedelta(days=1))

    result = quiz_service.get_due_questions(seeded_session, TODAY, goal.id)

    assert [q.id for q in result] == [due.id]


def test_get_due_questions_excludes_non_active_goals(seeded_session):
    goal = make_exam_goal(seeded_session, status=GoalStatus.PAUSED)
    theme = _make_theme(seeded_session, goal)
    _make_question(seeded_session, theme, next_due_date=TODAY)

    assert quiz_service.get_due_questions(seeded_session, TODAY, goal.id) == []


def test_get_due_questions_excludes_work_goals(seeded_session):
    goal = Goal(name="仕事", category=GoalCategory.WORK, start_date=TODAY, status=GoalStatus.ACTIVE)
    seeded_session.add(goal)
    seeded_session.flush()
    theme = _make_theme(seeded_session, goal)
    _make_question(seeded_session, theme, next_due_date=TODAY)

    assert quiz_service.get_due_questions(seeded_session, TODAY, goal.id) == []


def test_get_due_questions_excludes_reading_goals(seeded_session):
    """今日の復習は資格試験目標に限る（仕様変更2026-12-03）。読書目標はテーマ由来の
    問題があっても出題対象に含めない。
    """
    from tests.reading_helpers import make_reading_goal

    goal = make_reading_goal(seeded_session)
    theme = _make_theme(seeded_session, goal)
    _make_question(seeded_session, theme, next_due_date=TODAY)

    assert quiz_service.get_due_questions(seeded_session, TODAY, goal.id) == []


def test_get_due_questions_excludes_other_goals(seeded_session):
    """選択中の目標以外の問題は出題対象に含めない（仕様変更2026-12-03、目標の絞り込み）。"""
    goal = make_exam_goal(seeded_session, name="目標A")
    other_goal = make_exam_goal(seeded_session, name="目標B")
    theme = _make_theme(seeded_session, goal)
    other_theme = _make_theme(seeded_session, other_goal)
    due = _make_question(seeded_session, theme, next_due_date=TODAY)
    _make_question(seeded_session, other_theme, next_due_date=TODAY)

    result = quiz_service.get_due_questions(seeded_session, TODAY, goal.id)

    assert [q.id for q in result] == [due.id]


def test_get_due_questions_respects_daily_limit(seeded_session):
    goal = make_exam_goal(seeded_session)
    theme = _make_theme(seeded_session, goal)
    for _ in range(3):
        _make_question(seeded_session, theme, next_due_date=TODAY)
    _set_setting(seeded_session, QUIZ_DAILY_LIMIT, "2")

    assert len(quiz_service.get_due_questions(seeded_session, TODAY, goal.id)) == 2


def test_get_due_questions_succeeds_when_candidates_exactly_meet_the_daily_limit(seeded_session):
    """候補件数＝`quiz.daily_limit`のちょうどの境界で、全件が出題対象になること（超過側しか
    検証していなかった既存テストの境界補完、test-coverage-reviewerレビューで検出、
    2026-11-18）。"""
    goal = make_exam_goal(seeded_session)
    theme = _make_theme(seeded_session, goal)
    questions = [_make_question(seeded_session, theme, next_due_date=TODAY) for _ in range(2)]
    _set_setting(seeded_session, QUIZ_DAILY_LIMIT, "2")

    result = quiz_service.get_due_questions(seeded_session, TODAY, goal.id)

    assert {q.id for q in result} == {q.id for q in questions}


def test_get_due_questions_includes_vocab_sourced_questions(seeded_session):
    """単語帳由来の問題も、テーマ由来と同じ絞り込み・間隔ルールで出題対象になること（B-U1）。"""
    goal = make_exam_goal(seeded_session)
    deck = make_deck(seeded_session, goal)
    card = make_card(seeded_session, deck)
    vocab_question = _make_vocab_question(seeded_session, card, next_due_date=TODAY)

    result = quiz_service.get_due_questions(seeded_session, TODAY, goal.id)

    assert [q.id for q in result] == [vocab_question.id]


def test_get_due_questions_mixes_theme_and_vocab_sources(seeded_session):
    """期日を迎えた問題は、出所（テーマ／単語帳）を区別せず両方が出題対象になること（B-U2）。"""
    goal = make_exam_goal(seeded_session)
    theme = _make_theme(seeded_session, goal)
    theme_question = _make_question(seeded_session, theme, next_due_date=TODAY)
    deck = make_deck(seeded_session, goal)
    card = make_card(seeded_session, deck)
    vocab_question = _make_vocab_question(seeded_session, card, next_due_date=TODAY)

    result = quiz_service.get_due_questions(seeded_session, TODAY, goal.id)

    assert {q.id for q in result} == {theme_question.id, vocab_question.id}


def test_get_due_questions_excludes_vocab_question_when_deck_use_in_ai_is_false(seeded_session):
    goal = make_exam_goal(seeded_session)
    deck = make_deck(seeded_session, goal, use_in_ai=False)
    card = make_card(seeded_session, deck)
    _make_vocab_question(seeded_session, card, next_due_date=TODAY)

    assert quiz_service.get_due_questions(seeded_session, TODAY, goal.id) == []


def test_get_due_questions_excludes_vocab_question_from_non_active_goal(seeded_session):
    goal = make_exam_goal(seeded_session, status=GoalStatus.PAUSED)
    deck = make_deck(seeded_session, goal)
    card = make_card(seeded_session, deck)
    _make_vocab_question(seeded_session, card, next_due_date=TODAY)

    assert quiz_service.get_due_questions(seeded_session, TODAY, goal.id) == []


def test_get_due_questions_order_is_stable_within_the_same_day_and_changes_the_next_day(
    seeded_session,
):
    """出題順は日付とIDから作るハッシュ値の順（B-U2）。同じ日は並びが変わらず、翌日は変わる。"""
    goal = make_exam_goal(seeded_session)
    theme = _make_theme(seeded_session, goal)
    for _ in range(10):
        _make_question(seeded_session, theme, next_due_date=TODAY)
    _set_setting(seeded_session, QUIZ_DAILY_LIMIT, "100")

    order_today_first = [
        q.id for q in quiz_service.get_due_questions(seeded_session, TODAY, goal.id)
    ]
    order_today_second = [
        q.id for q in quiz_service.get_due_questions(seeded_session, TODAY, goal.id)
    ]
    order_tomorrow = [
        q.id
        for q in quiz_service.get_due_questions(
            seeded_session, TODAY + dt.timedelta(days=1), goal.id
        )
    ]

    assert order_today_first == order_today_second
    assert sorted(order_today_first) == sorted(order_tomorrow)
    assert order_today_first != order_tomorrow


def test_record_answer_correct_advances_interval_and_logs(seeded_session):
    goal = make_exam_goal(seeded_session)
    theme = _make_theme(seeded_session, goal)
    question = _make_question(seeded_session, theme, next_due_date=TODAY, interval_index=0)
    _set_setting(seeded_session, QUIZ_INTERVAL_DAYS, "1,3,7")

    quiz_service.record_answer(seeded_session, question, True)

    assert question.interval_index == 1
    assert question.next_due_date == question.last_answered_at.date() + dt.timedelta(days=3)
    assert question.last_answered_at is not None
    log = seeded_session.scalar(
        select(QuizAnswerLog).where(QuizAnswerLog.question_id == question.id)
    )
    assert log.is_correct is True
    assert log.theme_id == theme.id


def test_record_answer_correct_at_last_interval_stays_there(seeded_session):
    goal = make_exam_goal(seeded_session)
    theme = _make_theme(seeded_session, goal)
    question = _make_question(seeded_session, theme, next_due_date=TODAY, interval_index=2)
    _set_setting(seeded_session, QUIZ_INTERVAL_DAYS, "1,3,7")

    quiz_service.record_answer(seeded_session, question, True)

    assert question.interval_index == 2


def test_record_answer_incorrect_resets_to_first_interval(seeded_session):
    goal = make_exam_goal(seeded_session)
    theme = _make_theme(seeded_session, goal)
    question = _make_question(seeded_session, theme, next_due_date=TODAY, interval_index=2)
    _set_setting(seeded_session, QUIZ_INTERVAL_DAYS, "1,3,7")

    quiz_service.record_answer(seeded_session, question, False)

    assert question.interval_index == 0
    assert question.next_due_date == question.last_answered_at.date() + dt.timedelta(days=1)
    log = seeded_session.scalar(
        select(QuizAnswerLog).where(QuizAnswerLog.question_id == question.id)
    )
    assert log.is_correct is False


def test_record_answer_for_vocab_sourced_question_logs_vocab_card_id_not_theme(seeded_session):
    """単語帳由来の解答は`quiz_answer_log.vocab_card_id`へ記録し、`theme_id`はNULLのまま。
    単語帳の成績（vocab_answer_log）には記録しない（B-U3）。
    """
    goal = make_exam_goal(seeded_session)
    deck = make_deck(seeded_session, goal)
    card = make_card(seeded_session, deck)
    question = _make_vocab_question(seeded_session, card, next_due_date=TODAY)

    quiz_service.record_answer(seeded_session, question, True)

    log = seeded_session.scalar(
        select(QuizAnswerLog).where(QuizAnswerLog.question_id == question.id)
    )
    assert log.theme_id is None
    assert log.vocab_card_id == card.id
    assert seeded_session.scalars(select(VocabAnswerLog)).all() == []


def test_apply_remote_answers_with_no_existing_history_advances_in_chronological_order(
    seeded_session,
):
    """既存の解答履歴が無い場合、新規のWeb回答を時系列順に適用するだけでよい（開発Todo_
    Web公開_v1.0 単位5）。"""
    goal = make_exam_goal(seeded_session)
    deck = make_deck(seeded_session, goal)
    card = make_card(seeded_session, deck)
    question = _make_vocab_question(seeded_session, card, next_due_date=TODAY)
    _set_setting(seeded_session, QUIZ_INTERVAL_DAYS, "1,3,7")
    t1 = dt.datetime(2026, 3, 20, 9, 0, 0, tzinfo=dt.UTC)
    t2 = dt.datetime(2026, 3, 20, 18, 0, 0, tzinfo=dt.UTC)
    events = [
        quiz_service.RemoteAnswerEvent(is_correct=True, answered_at=t2, client_answer_uuid="b"),
        quiz_service.RemoteAnswerEvent(is_correct=True, answered_at=t1, client_answer_uuid="a"),
    ]

    imported = quiz_service.apply_remote_answers(seeded_session, question, events)

    assert imported == 2
    assert question.interval_index == 2  # 2連続正解でindex 0→1→2（上限）
    assert question.last_answered_at == t2
    assert question.next_due_date == t2.date() + dt.timedelta(days=7)
    logs = seeded_session.scalars(
        select(QuizAnswerLog)
        .where(QuizAnswerLog.question_id == question.id)
        .order_by(QuizAnswerLog.answered_at)
    ).all()
    assert [log.client_answer_uuid for log in logs] == ["a", "b"]
    assert all(log.uploaded_at is not None for log in logs)
    assert all(log.vocab_card_id == card.id and log.theme_id is None for log in logs)


def test_apply_remote_answers_simple_append_after_existing_history(seeded_session):
    """新規のWeb回答が既存の解答履歴より全て後ろなら、既存の間隔状態から単純に進めるだけで
    よい（割り込みが無いケース）。"""
    goal = make_exam_goal(seeded_session)
    deck = make_deck(seeded_session, goal)
    card = make_card(seeded_session, deck)
    question = _make_vocab_question(seeded_session, card, next_due_date=TODAY, interval_index=1)
    _set_setting(seeded_session, QUIZ_INTERVAL_DAYS, "1,3,7")
    t_local = dt.datetime(2026, 3, 20, 9, 0, 0, tzinfo=dt.UTC)
    seeded_session.add(
        QuizAnswerLog(
            vocab_card_id=card.id, question_id=question.id, is_correct=True, answered_at=t_local
        )
    )
    seeded_session.flush()
    t_web = dt.datetime(2026, 3, 20, 18, 0, 0, tzinfo=dt.UTC)
    event = quiz_service.RemoteAnswerEvent(
        is_correct=True, answered_at=t_web, client_answer_uuid="web-1"
    )

    imported = quiz_service.apply_remote_answers(seeded_session, question, [event])

    assert imported == 1
    assert question.interval_index == 2
    assert question.last_answered_at == t_web
    assert question.next_due_date == t_web.date() + dt.timedelta(days=7)


def test_apply_remote_answers_reorders_when_remote_event_is_earlier_than_local(seeded_session):
    """PCで後から誤答した後にWebの（時系列上は先の）正答を取り込む場合、適用順を時系列順に
    並べ直して間隔を再計算する（適用順の逆転防止、開発Todo_Web公開_v1.0 単位5）。"""
    goal = make_exam_goal(seeded_session)
    deck = make_deck(seeded_session, goal)
    card = make_card(seeded_session, deck)
    question = _make_vocab_question(seeded_session, card, next_due_date=TODAY, interval_index=0)
    t_late = dt.datetime(2026, 3, 20, 18, 0, 0, tzinfo=dt.UTC)
    seeded_session.add(
        QuizAnswerLog(
            vocab_card_id=card.id, question_id=question.id, is_correct=False, answered_at=t_late
        )
    )
    question.last_answered_at = t_late
    question.next_due_date = t_late.date() + dt.timedelta(days=1)
    seeded_session.flush()
    _set_setting(seeded_session, QUIZ_INTERVAL_DAYS, "1,3,7")
    t_early = dt.datetime(2026, 3, 20, 9, 0, 0, tzinfo=dt.UTC)
    event = quiz_service.RemoteAnswerEvent(
        is_correct=True, answered_at=t_early, client_answer_uuid="web-early"
    )

    imported = quiz_service.apply_remote_answers(seeded_session, question, [event])

    assert imported == 1
    # 時系列順（正解→誤答）で再計算すると、最後の誤答で0へ戻るのが正しい結果。
    # 時系列を無視して現在値へそのまま積んだ場合は1になってしまう（バグの再発防止）。
    assert question.interval_index == 0
    assert question.last_answered_at == t_late
    assert question.next_due_date == t_late.date() + dt.timedelta(days=1)


def test_apply_remote_answers_with_empty_list_does_nothing(seeded_session):
    goal = make_exam_goal(seeded_session)
    deck = make_deck(seeded_session, goal)
    card = make_card(seeded_session, deck)
    question = _make_vocab_question(seeded_session, card, next_due_date=TODAY)

    imported = quiz_service.apply_remote_answers(seeded_session, question, [])

    assert imported == 0
    assert seeded_session.scalars(select(QuizAnswerLog)).all() == []


def test_delete_questions_for_vocab_card_removes_only_that_cards_questions(seeded_session):
    goal = make_exam_goal(seeded_session)
    deck = make_deck(seeded_session, goal)
    card_a = make_card(seeded_session, deck, term="A")
    card_b = make_card(seeded_session, deck, term="B")
    question_a = _make_vocab_question(seeded_session, card_a, next_due_date=TODAY)
    question_b = _make_vocab_question(seeded_session, card_b, next_due_date=TODAY)

    quiz_service.delete_questions_for_vocab_card(seeded_session, card_a.id)

    remaining = seeded_session.scalars(select(QuizQuestion)).all()
    assert [q.id for q in remaining] == [question_b.id]
    assert seeded_session.get(QuizQuestion, question_a.id) is None


def test_delete_questions_for_theme_only_unanswered_keeps_answered(seeded_session):
    goal = make_exam_goal(seeded_session)
    theme = _make_theme(seeded_session, goal)
    unanswered = _make_question(seeded_session, theme, next_due_date=TODAY)
    answered = _make_question(
        seeded_session, theme, next_due_date=TODAY, last_answered_at=dt.datetime(2026, 3, 1)
    )

    quiz_service.delete_questions_for_theme(seeded_session, theme.id, only_unanswered=True)

    remaining = seeded_session.scalars(select(QuizQuestion)).all()
    assert [q.id for q in remaining] == [answered.id]
    assert seeded_session.get(QuizQuestion, unanswered.id) is None


def test_delete_questions_for_theme_all_deletes_everything_but_keeps_answer_log(seeded_session):
    goal = make_exam_goal(seeded_session)
    theme = _make_theme(seeded_session, goal)
    question = _make_question(
        seeded_session, theme, next_due_date=TODAY, last_answered_at=dt.datetime(2026, 3, 1)
    )
    quiz_service.record_answer(seeded_session, question, True)
    question_id = question.id

    quiz_service.delete_questions_for_theme(seeded_session, theme.id, only_unanswered=False)

    assert seeded_session.scalars(select(QuizQuestion)).all() == []
    log = seeded_session.scalar(select(QuizAnswerLog))
    assert log is not None
    assert log.theme_id == theme.id
    assert log.question_id is None  # SET NULL
    assert question_id is not None


def test_count_questions_by_theme_batches_multiple_themes(seeded_session):
    goal = make_exam_goal(seeded_session)
    theme_a = _make_theme(seeded_session, goal)
    theme_b = RecapTheme(goal_id=goal.id, name="テーマB", body="")
    seeded_session.add(theme_b)
    seeded_session.flush()
    _make_question(seeded_session, theme_a, next_due_date=TODAY)
    _make_question(seeded_session, theme_a, next_due_date=TODAY)

    counts = quiz_service.count_questions_by_theme(seeded_session, [theme_a.id, theme_b.id])

    assert counts == {theme_a.id: 2}
    assert quiz_service.count_questions_for_theme(seeded_session, theme_b.id) == 0


def test_count_questions_by_theme_with_empty_list_returns_empty_dict(seeded_session):
    assert quiz_service.count_questions_by_theme(seeded_session, []) == {}


def test_get_question_raises_not_found_for_unknown_id(seeded_session):
    with pytest.raises(NotFoundError):
        quiz_service.get_question(seeded_session, 999999)
