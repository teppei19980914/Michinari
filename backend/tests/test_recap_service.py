"""振り返り（テーマ別・週またぎ累積）の報告収集・分類結果の取り込みのテスト。"""

import datetime as dt

from sqlalchemy import select

from app.constants.enums import AiPurpose, ChatRole, RecapSourceKind
from app.models.ai import AiForbiddenTerm
from app.models.recap import RecapEntry, RecapTheme, RecapThemeLink
from app.models.record import DailyGoalDiary
from app.services import recap_service, record_service_reading
from tests import reading_helpers
from tests.diary_helpers import (
    add_user_chat,
    finalize_diary,
    finalize_without_diary,
    make_exam_goal,
)

# --- parse_classification ---


def test_parse_classification_maps_entry_ids_to_theme_names():
    response = "#1: メール関連、認証\n#2: IPアドレス関連"

    result = recap_service.parse_classification(response, {1, 2})

    assert result == {1: ["メール関連", "認証"], 2: ["IPアドレス関連"]}


def test_parse_classification_ignores_unknown_ids_and_malformed_lines():
    response = "#9: 未知の報告\n説明文のみの行\n#1 テーマ区切りがない\n#2: 有効"

    result = recap_service.parse_classification(response, {1, 2})

    assert result == {2: ["有効"]}


def test_parse_classification_drops_lines_with_only_separators():
    assert recap_service.parse_classification("#1: 、、", {1}) == {}


def test_parse_classification_trims_dedupes_and_truncates_names():
    long_name = "あ" * 150
    response = f"#1: 　SMTP , SMTP，{long_name}、、"

    result = recap_service.parse_classification(response, {1})

    assert result == {1: ["SMTP", "あ" * recap_service.THEME_NAME_MAX_LENGTH]}


def test_parse_classification_accepts_fullwidth_colon():
    assert recap_service.parse_classification("#3：DMARC", {3}) == {3: ["DMARC"]}


def test_parse_classification_returns_empty_for_no_matches():
    assert recap_service.parse_classification("", {1}) == {}


# --- collect_pending_entries ---


def test_collect_registers_diary_entries_with_learned_text_and_legacy_body(seeded_session):
    goal = make_exam_goal(seeded_session)
    finalize_diary(seeded_session, goal, dt.date(2026, 3, 9), diary_learned="SMTPの役割")
    finalize_diary(seeded_session, goal, dt.date(2026, 3, 10), diary_body="旧仕様の本文")

    pending = recap_service.collect_pending_entries(
        seeded_session, goal, dt.date(2026, 3, 9), dt.date(2026, 3, 15)
    )

    assert [e.record_date for e in pending] == [dt.date(2026, 3, 9), dt.date(2026, 3, 10)]
    assert {e.source_kind for e in pending} == {RecapSourceKind.DIARY}


def test_collect_skips_empty_diary_and_out_of_range_dates(seeded_session):
    goal = make_exam_goal(seeded_session)
    finalize_diary(seeded_session, goal, dt.date(2026, 3, 9), diary_learned="")
    finalize_diary(seeded_session, goal, dt.date(2026, 2, 1), diary_learned="範囲外")

    pending = recap_service.collect_pending_entries(
        seeded_session, goal, dt.date(2026, 3, 9), dt.date(2026, 3, 15)
    )

    assert pending == []


def test_collect_is_idempotent_and_excludes_classified_entries(seeded_session):
    goal = make_exam_goal(seeded_session)
    finalize_diary(seeded_session, goal, dt.date(2026, 3, 9), diary_learned="学び")
    start, end = dt.date(2026, 3, 9), dt.date(2026, 3, 15)
    first = recap_service.collect_pending_entries(seeded_session, goal, start, end)
    recap_service.apply_classification(seeded_session, goal, {first[0].id: ["テーマ"]})

    second = recap_service.collect_pending_entries(seeded_session, goal, start, end)

    assert second == []
    assert seeded_session.query(RecapEntry).count() == 1


def test_collect_registers_reading_recall_records(seeded_session):
    goal = reading_helpers.make_reading_goal(seeded_session, name="読書目標")
    book = reading_helpers.make_book(seeded_session, goal.id)
    record_service_reading.finalize_reading_record(
        seeded_session,
        dt.date(2026, 3, 9),
        [reading_helpers.reading_log_item(book.id, recall_body="ネットワークの層")],
        dt.date(2026, 3, 9),
    )

    pending = recap_service.collect_pending_entries(
        seeded_session, goal, dt.date(2026, 3, 9), dt.date(2026, 3, 15)
    )

    assert len(pending) == 1
    assert pending[0].source_kind is RecapSourceKind.READING


# --- 日次報告チャットの材料化（資格試験の目標のみ、仕様変更2026-12-03） ---


def test_collect_includes_chat_only_day_by_synthesizing_an_empty_diary_row(seeded_session):
    """日記が無い日でも、日次報告チャットでの発言があれば対象に含める（判断3）。"""
    goal = make_exam_goal(seeded_session)
    day = dt.date(2026, 3, 9)
    finalize_without_diary(seeded_session, day)
    add_user_chat(seeded_session, goal, day, "SMTPはメール送信の仕組みです")

    pending = recap_service.collect_pending_entries(seeded_session, goal, day, day)

    assert [e.record_date for e in pending] == [day]
    assert pending[0].source_kind is RecapSourceKind.DIARY
    synthesized = seeded_session.get(DailyGoalDiary, pending[0].source_id)
    assert synthesized.diary_body == ""
    assert synthesized.diary_learned == ""


def test_collect_chat_only_day_is_idempotent(seeded_session):
    goal = make_exam_goal(seeded_session)
    day = dt.date(2026, 3, 9)
    finalize_without_diary(seeded_session, day)
    add_user_chat(seeded_session, goal, day, "SMTPはメール送信の仕組みです")

    first = recap_service.collect_pending_entries(seeded_session, goal, day, day)
    recap_service.apply_classification(seeded_session, goal, {first[0].id: ["テーマ"]})
    second = recap_service.collect_pending_entries(seeded_session, goal, day, day)

    assert second == []
    assert seeded_session.query(RecapEntry).count() == 1
    assert seeded_session.query(DailyGoalDiary).count() == 1


def test_collect_chat_only_day_does_not_apply_to_reading_goal(seeded_session):
    """判断3の拡張は資格試験の目標のみ対象。読書目標はチャットがあっても対象外。"""
    goal = reading_helpers.make_reading_goal(seeded_session)
    day = dt.date(2026, 3, 9)
    add_user_chat(seeded_session, goal, day, "チャットの発言")

    pending = recap_service.collect_pending_entries(seeded_session, goal, day, day)

    assert pending == []


# --- entry_texts ---


def test_entry_texts_prefers_learned_text_and_fetches_in_bulk(seeded_session):
    goal = make_exam_goal(seeded_session)
    finalize_diary(
        seeded_session, goal, dt.date(2026, 3, 9), diary_body="旧", diary_learned="新しい学び"
    )
    finalize_diary(seeded_session, goal, dt.date(2026, 3, 10), diary_body="旧のみ")
    pending = recap_service.collect_pending_entries(
        seeded_session, goal, dt.date(2026, 3, 9), dt.date(2026, 3, 15)
    )

    texts = recap_service.entry_texts(seeded_session, pending)

    assert [t.text for t in texts] == ["新しい学び", "旧のみ"]


def test_entry_texts_returns_recall_body_for_reading(seeded_session):
    goal = reading_helpers.make_reading_goal(seeded_session, name="読書目標")
    book = reading_helpers.make_book(seeded_session, goal.id)
    record_service_reading.finalize_reading_record(
        seeded_session,
        dt.date(2026, 3, 9),
        [reading_helpers.reading_log_item(book.id, recall_body="想起内容")],
        dt.date(2026, 3, 9),
    )
    pending = recap_service.collect_pending_entries(
        seeded_session, goal, dt.date(2026, 3, 9), dt.date(2026, 3, 15)
    )

    assert recap_service.entry_texts(seeded_session, pending)[0].text == "想起内容"


def test_entry_texts_is_empty_for_no_entries(seeded_session):
    assert recap_service.entry_texts(seeded_session, []) == []


# --- entry_texts：日次報告チャットの材料化（資格試験の目標のみ、仕様変更2026-12-03） ---


def test_entry_texts_appends_chat_text_to_diary_text(seeded_session):
    goal = make_exam_goal(seeded_session)
    day = dt.date(2026, 3, 9)
    finalize_diary(seeded_session, goal, day, diary_learned="SMTPの役割")
    add_user_chat(seeded_session, goal, day, "SMTPは25番ポートを使う")
    pending = recap_service.collect_pending_entries(seeded_session, goal, day, day)

    texts = recap_service.entry_texts(seeded_session, pending)

    assert texts[0].text == "SMTPの役割\nSMTPは25番ポートを使う"


def test_entry_texts_uses_chat_text_alone_when_diary_is_empty(seeded_session):
    goal = make_exam_goal(seeded_session)
    day = dt.date(2026, 3, 9)
    finalize_without_diary(seeded_session, day)
    add_user_chat(seeded_session, goal, day, "SMTPは25番ポートを使う")
    pending = recap_service.collect_pending_entries(seeded_session, goal, day, day)

    texts = recap_service.entry_texts(seeded_session, pending)

    assert texts[0].text == "SMTPは25番ポートを使う"


def test_entry_texts_concatenates_multiple_chat_messages_in_sequence_order(seeded_session):
    goal = make_exam_goal(seeded_session)
    day = dt.date(2026, 3, 9)
    finalize_without_diary(seeded_session, day)
    add_user_chat(seeded_session, goal, day, "1つ目の発言", sequence=1)
    add_user_chat(seeded_session, goal, day, "2つ目の発言", sequence=2)
    pending = recap_service.collect_pending_entries(seeded_session, goal, day, day)

    texts = recap_service.entry_texts(seeded_session, pending)

    assert texts[0].text == "1つ目の発言\n2つ目の発言"


def test_entry_texts_excludes_assistant_replies(seeded_session):
    goal = make_exam_goal(seeded_session)
    day = dt.date(2026, 3, 9)
    finalize_diary(seeded_session, goal, day, diary_learned="日記本文")
    add_user_chat(seeded_session, goal, day, "利用者の発言", sequence=1)
    add_user_chat(
        seeded_session, goal, day, "AIの返信", sequence=2, role=ChatRole.ASSISTANT
    )
    pending = recap_service.collect_pending_entries(seeded_session, goal, day, day)

    texts = recap_service.entry_texts(seeded_session, pending)

    assert texts[0].text == "日記本文\n利用者の発言"


def test_entry_texts_excludes_other_purposes_and_null_goal_id(seeded_session):
    """目標相談チャット等の他用途・旧データ（goal_id=NULL）は材料に含めない。"""
    goal = make_exam_goal(seeded_session)
    day = dt.date(2026, 3, 9)
    finalize_diary(seeded_session, goal, day, diary_learned="日記本文")
    add_user_chat(
        seeded_session, goal, day, "目標相談チャットの発言", purpose=AiPurpose.GOAL_CONSULTATION
    )
    add_user_chat(seeded_session, goal, day, "旧データの発言", goal_id=None)
    pending = recap_service.collect_pending_entries(seeded_session, goal, day, day)

    texts = recap_service.entry_texts(seeded_session, pending)

    assert texts[0].text == "日記本文"


def test_entry_texts_excludes_other_goals_chat(seeded_session):
    goal = make_exam_goal(seeded_session, name="目標A")
    other_goal = make_exam_goal(seeded_session, name="目標B")
    day = dt.date(2026, 3, 9)
    finalize_diary(seeded_session, goal, day, diary_learned="日記本文")
    add_user_chat(seeded_session, other_goal, day, "別目標の発言")
    pending = recap_service.collect_pending_entries(seeded_session, goal, day, day)

    texts = recap_service.entry_texts(seeded_session, pending)

    assert texts[0].text == "日記本文"


def test_entry_texts_excludes_chat_containing_forbidden_term(seeded_session):
    goal = make_exam_goal(seeded_session)
    day = dt.date(2026, 3, 9)
    seeded_session.add(AiForbiddenTerm(term="きんし語"))
    seeded_session.flush()
    finalize_diary(seeded_session, goal, day, diary_learned="日記本文")
    add_user_chat(seeded_session, goal, day, "今日はきんし語について学んだ")
    pending = recap_service.collect_pending_entries(seeded_session, goal, day, day)

    texts = recap_service.entry_texts(seeded_session, pending)

    assert texts[0].text == "日記本文"


def test_entry_texts_checks_forbidden_terms_once_per_goal_not_per_entry(
    seeded_session, monkeypatch
):
    """禁止語チェックはエントリ件数分ではなく目標ごとに1回だけ`ai_forbidden_term`を
    問い合わせる（performance-reviewerレビューで検出したN+1の回帰防止）。"""
    from app.ai import question_safety

    goal = make_exam_goal(seeded_session)
    days = [dt.date(2026, 3, d) for d in (9, 10, 11)]
    for day in days:
        finalize_diary(seeded_session, goal, day, diary_learned=f"{day}の日記")
        add_user_chat(seeded_session, goal, day, f"{day}のチャット発言")
    pending = recap_service.collect_pending_entries(seeded_session, goal, days[0], days[-1])
    assert len(pending) == 3

    calls = []
    original = question_safety.list_enabled_forbidden_term_keys

    def counting_wrapper(session):
        calls.append(1)
        return original(session)

    monkeypatch.setattr(question_safety, "list_enabled_forbidden_term_keys", counting_wrapper)

    recap_service.entry_texts(seeded_session, pending)

    assert len(calls) == 1


def test_entry_texts_merges_chat_per_goal_when_multiple_goals_passed_together(seeded_session):
    """複数目標のエントリを1回のentry_textsへまとめて渡しても、目標ごとに正しく
    チャットが連結される（資格試験以外の目標のエントリはDIARY種別にならないため
    連結対象に混ざらない）。"""
    exam_goal = make_exam_goal(seeded_session, name="目標A")
    reading_goal = reading_helpers.make_reading_goal(seeded_session, name="目標B")
    book = reading_helpers.make_book(seeded_session, reading_goal.id)
    day = dt.date(2026, 3, 9)
    finalize_diary(seeded_session, exam_goal, day, diary_learned="資格の日記本文")
    add_user_chat(seeded_session, exam_goal, day, "資格のチャット発言")
    record_service_reading.finalize_reading_record(
        seeded_session,
        day,
        [reading_helpers.reading_log_item(book.id, recall_body="読書の想起内容")],
        day,
    )
    exam_pending = recap_service.collect_pending_entries(seeded_session, exam_goal, day, day)
    reading_pending = recap_service.collect_pending_entries(seeded_session, reading_goal, day, day)
    entries = exam_pending + reading_pending

    texts = recap_service.entry_texts(seeded_session, entries)

    goal_by_entry_id = {e.id: e.goal_id for e in entries}
    texts_by_goal = {goal_by_entry_id[t.entry_id]: t.text for t in texts}
    assert texts_by_goal[exam_goal.id] == "資格の日記本文\n資格のチャット発言"
    assert texts_by_goal[reading_goal.id] == "読書の想起内容"


def test_entry_texts_does_not_merge_chat_for_reading_goal(seeded_session):
    goal = reading_helpers.make_reading_goal(seeded_session)
    book = reading_helpers.make_book(seeded_session, goal.id)
    day = dt.date(2026, 3, 9)
    record_service_reading.finalize_reading_record(
        seeded_session,
        day,
        [reading_helpers.reading_log_item(book.id, recall_body="想起内容")],
        day,
    )
    add_user_chat(seeded_session, goal, day, "チャットの発言")
    pending = recap_service.collect_pending_entries(seeded_session, goal, day, day)

    texts = recap_service.entry_texts(seeded_session, pending)

    assert texts[0].text == "想起内容"


# --- apply_classification ---


def test_apply_creates_themes_and_links_entry_to_multiple_themes(seeded_session):
    goal = make_exam_goal(seeded_session)
    finalize_diary(seeded_session, goal, dt.date(2026, 3, 9), diary_learned="SPFとDKIM")
    pending = recap_service.collect_pending_entries(
        seeded_session, goal, dt.date(2026, 3, 9), dt.date(2026, 3, 15)
    )
    entry = pending[0]

    touched = recap_service.apply_classification(
        seeded_session, goal, {entry.id: ["メール関連", "認証"]}
    )

    themes = seeded_session.scalars(select(RecapTheme).where(RecapTheme.goal_id == goal.id)).all()
    assert {t.name for t in themes} == {"メール関連", "認証"}
    assert len(touched) == 2
    assert seeded_session.query(RecapThemeLink).count() == 2
    seeded_session.refresh(entry)
    assert entry.classified_at is not None


def test_apply_reuses_existing_theme_name(seeded_session):
    goal = make_exam_goal(seeded_session)
    finalize_diary(seeded_session, goal, dt.date(2026, 3, 9), diary_learned="SMTP")
    finalize_diary(seeded_session, goal, dt.date(2026, 3, 10), diary_learned="SPF")
    pending = recap_service.collect_pending_entries(
        seeded_session, goal, dt.date(2026, 3, 9), dt.date(2026, 3, 15)
    )
    recap_service.apply_classification(seeded_session, goal, {pending[0].id: ["メール関連"]})

    touched = recap_service.apply_classification(
        seeded_session, goal, {pending[1].id: ["メール関連"]}
    )

    assert seeded_session.query(RecapTheme).count() == 1
    assert len(touched) == 1
    assert seeded_session.query(RecapThemeLink).count() == 2


def test_apply_ignores_entries_already_classified_or_of_other_goals(seeded_session):
    goal = make_exam_goal(seeded_session)
    other = make_exam_goal(seeded_session, name="別目標")
    finalize_diary(seeded_session, goal, dt.date(2026, 3, 9), diary_learned="学び")
    pending = recap_service.collect_pending_entries(
        seeded_session, goal, dt.date(2026, 3, 9), dt.date(2026, 3, 15)
    )
    recap_service.apply_classification(seeded_session, goal, {pending[0].id: ["A"]})

    touched = recap_service.apply_classification(seeded_session, other, {pending[0].id: ["B"]})
    again = recap_service.apply_classification(seeded_session, goal, {pending[0].id: ["A"]})

    assert touched == set()
    assert again == set()
    assert seeded_session.query(RecapThemeLink).count() == 1


def _seed_export_themes(session, goal):
    from app.models.recap import RecapTheme

    finalize_diary(session, goal, dt.date(2026, 3, 9), diary_learned="SMTPの役割")
    finalize_diary(session, goal, dt.date(2026, 3, 10), diary_learned="SPFの仕組み")
    pending = recap_service.collect_pending_entries(
        session, goal, dt.date(2026, 3, 1), dt.date(2026, 3, 31)
    )
    recap_service.apply_classification(session, goal, {e.id: ["メール関連"] for e in pending})
    theme = session.query(RecapTheme).filter_by(goal_id=goal.id).one()
    theme.body = "・SMTP（2026-03-09）\n・SPF（2026-03-10）"
    session.commit()


def test_goal_themes_for_export_returns_bodies_with_entries_in_date_order(seeded_session):
    goal = make_exam_goal(seeded_session)
    _seed_export_themes(seeded_session, goal)

    themes = recap_service.goal_themes_for_export(seeded_session, goal)

    assert len(themes) == 1
    assert themes[0]["name"] == "メール関連"
    assert themes[0]["body"].startswith("・SMTP")
    assert [e["record_date"] for e in themes[0]["entries"]] == ["2026-03-09", "2026-03-10"]
    assert themes[0]["entries"][0]["text"] == "SMTPの役割"
    assert themes[0]["entries"][0]["source_kind"] == "DIARY"


def test_goal_themes_for_export_is_empty_without_themes(seeded_session):
    goal = make_exam_goal(seeded_session)

    assert recap_service.goal_themes_for_export(seeded_session, goal) == []


def test_export_includes_recap_themes_unless_anonymized(seeded_session):
    from app.services import export_service_common

    goal = make_exam_goal(seeded_session)
    _seed_export_themes(seeded_session, goal)
    selection = export_service_common.ExportSelection(
        goal_overview=False,
        materials=False,
        summary=False,
        daily_records=False,
        quality_trend=False,
        replan_history=False,
        weekly_summaries=False,
        recap_themes=True,
        exam_results=False,
        retrospective=False,
    )

    included = export_service_common.build_export_data(
        seeded_session,
        goal,
        selection,
        today=dt.date(2026, 3, 20),
        treat_holiday_as_buffer=True,
        anonymized=False,
    )
    anonymized = export_service_common.build_export_data(
        seeded_session,
        goal,
        selection,
        today=dt.date(2026, 3, 20),
        treat_holiday_as_buffer=True,
        anonymized=True,
    )

    assert included["recap_themes"][0]["name"] == "メール関連"
    assert "recap_themes" not in anonymized


def test_markdown_renders_recap_theme_bodies_or_no_record_message(seeded_session):
    from app.services import export_service_common

    goal = make_exam_goal(seeded_session)
    _seed_export_themes(seeded_session, goal)
    selection = export_service_common.ExportSelection(
        goal_overview=False,
        materials=False,
        summary=False,
        daily_records=False,
        quality_trend=False,
        replan_history=False,
        weekly_summaries=False,
        recap_themes=True,
        exam_results=False,
        retrospective=False,
    )
    data = {"recap_themes": recap_service.goal_themes_for_export(seeded_session, goal)}

    markdown = export_service_common.render_markdown(data, selection)
    empty = export_service_common.render_markdown({"recap_themes": []}, selection)

    assert "## 8. 振り返りテーマ" in markdown
    assert "### メール関連" in markdown
    assert "・SMTP（2026-03-09）" in markdown
    assert "## 8. 振り返りテーマ" in empty
    assert "（記録なし）" in empty
