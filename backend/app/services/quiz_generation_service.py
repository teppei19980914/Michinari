"""復習クイズのAI生成（開発Todo_復習クイズ_v1.0、設計書ロジック・プロンプト編17.15。
開発Todo_単語帳_v1.0 要件B B-U6で参考用語を追加）。

起動時バッチ（main.run_ai_startup_tasks、recap_generation_service.run_allの直後）から
呼ばれる。テーマの本文・紐づく報告一覧を入力にAIへ送り、出典（報告の日付）がその回の
生成に実際に使った日付集合に含まれるものだけを採用する。1ブロック（1問）の不正で
バッチ全体を無効にしない。資格試験の目標では、報告に用語・別名が出てくる単語帳カードの
意味を参考用語（{{glossary_reference}}）として併せて渡す（出典は変わらず報告の日付のまま）。
"""

import datetime as dt
import logging
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import question_safety
from app.constants.app_setting_keys import (
    QUIZ_QUESTIONS_PER_THEME,
    RECAP_CLASSIFY_CHUNK_CHARS,
    VOCAB_QUIZ_REFERENCE_MAX_CHARS,
)
from app.constants.enums import AiPurpose, ConversationScope, GoalCategory
from app.models.goal import Goal
from app.models.quiz import QuizQuestion
from app.models.recap import RecapTheme
from app.services import (
    ai_context_exam,
    quiz_block_parsing,
    quiz_service,
    recap_service,
    setting_reader,
    theme_ai_dispatch,
    vocab_service,
)
from app.services.exceptions import ThemeQuizGoalCategoryError

_logger = logging.getLogger(__name__)

#: 他モジュール（テスト）が`quiz_generation_service._MAX_BLOCK_CHARS`として参照するため、
#: 共通モジュールの定数をこの名前空間へも引き込む（B-D3、既存テストは変更しない）。
_MAX_BLOCK_CHARS = quiz_block_parsing._MAX_BLOCK_CHARS


def _parse_blocks(response_text: str, valid_dates: frozenset[dt.date]) -> list[dict]:
    """共通解析（`quiz_block_parsing`）の結果から、出典（報告の日付）を検証する。

    出典が実在する日付の形式でない、またはその回に実際に送った日付集合に含まれない
    ブロックは個別に破棄する（1ブロックの不正でバッチ全体を無効にしない。設計書17.15参照）。
    """
    parsed: list[dict] = []
    for block in quiz_block_parsing.parse_question_blocks(response_text):
        try:
            citation_date = dt.date.fromisoformat(block.citation_raw)
        except ValueError:
            continue
        if citation_date not in valid_dates:
            continue
        parsed.append(
            {
                "question_text": block.question_text,
                "choices": block.choices,
                "correct_choice_index": block.correct_choice_index,
                "explanation": block.explanation,
                "citation_date": citation_date,
            }
        )
    return parsed


def _send(
    session: Session,
    goal: Goal,
    theme: RecapTheme,
    variables: dict[str, str],
    *,
    scope_key: str,
) -> str:
    return theme_ai_dispatch.send_theme_scoped_prompt(
        session,
        goal,
        AiPurpose.QUIZ_GENERATE,
        ConversationScope.QUIZ_GENERATE,
        variables,
        scope_key=scope_key,
        title=f"復習クイズ生成 {scope_key}（theme={theme.id}）",
    )


def generate_for_theme(session: Session, goal: Goal, theme: RecapTheme) -> int:
    """テーマについてクイズを生成する（起動時バッチ・利用者操作「作り直す」の共通処理）。

    今日の復習は資格試験目標に限る（仕様変更2026-12-03）ため、他カテゴリの目標では
    出題先が無く無駄なAI呼び出し・孤立データになる。`ThemeQuizGoalCategoryError`を送出する。
    報告が1件も無い場合は何もしない。戻り値は採用した問題数。
    """
    if goal.category != GoalCategory.EXAM:
        raise ThemeQuizGoalCategoryError(goal.id)
    entries = recap_service.theme_entry_rows(session, theme)
    texts = [t for t in recap_service.entry_texts(session, entries) if t.text.strip()]
    if not texts:
        return 0
    chunk_budget = setting_reader.get_int(session, RECAP_CLASSIFY_CHUNK_CHARS)
    question_count = setting_reader.get_int(session, QUIZ_QUESTIONS_PER_THEME)
    glossary_max_chars = setting_reader.get_int(session, VOCAB_QUIZ_REFERENCE_MAX_CHARS)
    # チャンクごとに同じデッキ・カード一覧・禁止語一覧を再取得しないよう、ループの外で
    # 1回だけ取得して渡す（performance-reviewerレビューで検出、2026-11-17）。
    glossary_cards = vocab_service.eligible_glossary_cards(session, goal)
    glossary_forbidden_keys = question_safety.list_enabled_forbidden_term_keys(session)
    created = 0
    for chunk in recap_service.chunk_by_chars(texts, chunk_budget):
        valid_dates = frozenset(t.record_date for t in chunk)
        nonce = secrets.token_hex(question_safety.NONCE_BYTES)
        # build_glossary_referenceが区切りの全角化（DELIMITER_REPLACEMENTS）を内部で
        # 適用するため、ここでの再適用は不要（injection-reviewerレビューでの指摘を受け、
        # 呼び出し元任せにしない「デフォルトで安全」な実装へ変更、2026-11-17）。
        glossary_reference = vocab_service.build_glossary_reference(
            session,
            goal,
            [t.text for t in chunk],
            max_chars=glossary_max_chars,
            cards=glossary_cards,
            forbidden_keys=glossary_forbidden_keys,
        )
        response = _send(
            session,
            goal,
            theme,
            {
                "theme_name": theme.name,
                "theme_body": theme.body,
                "entries": "\n".join(f"#{t.entry_id}（{t.record_date}）: {t.text}" for t in chunk),
                "question_count": str(question_count),
                "glossary_reference": glossary_reference,
                "nonce": nonce,
            },
            scope_key=f"theme-{theme.id}",
        )
        for block in _parse_blocks(response, valid_dates)[:question_count]:
            session.add(
                QuizQuestion(
                    theme_id=theme.id,
                    question_text=block["question_text"],
                    choice_1=block["choices"][0],
                    choice_2=block["choices"][1],
                    choice_3=block["choices"][2],
                    choice_4=block["choices"][3],
                    correct_choice_index=block["correct_choice_index"],
                    explanation=block["explanation"],
                    citation_date=block["citation_date"],
                    interval_index=0,
                    next_due_date=dt.date.today(),
                )
            )
            created += 1
        session.flush()
    return created


def regenerate_for_theme(session: Session, goal: Goal, theme: RecapTheme) -> int:
    """利用者操作「作り直す」：未出題分を削除してから生成する（開発Todo §0 U2②・U3）。"""
    quiz_service.delete_questions_for_theme(session, theme.id, only_unanswered=True)
    return generate_for_theme(session, goal, theme)


def _themes_without_quiz(session: Session, goal: Goal) -> list[RecapTheme]:
    """クイズを1件も持たないテーマ（起動時バッチの対象、積み増し防止。開発Todo §0 D12）。"""
    return list(
        session.scalars(
            select(RecapTheme)
            .where(
                RecapTheme.goal_id == goal.id,
                ~RecapTheme.id.in_(
                    select(QuizQuestion.theme_id).where(QuizQuestion.theme_id.is_not(None))
                ),
            )
            .order_by(RecapTheme.id)
        ).all()
    )


def run_all(session: Session) -> int:
    """資格試験の進行中の目標すべてについて、未生成テーマのクイズを生成する
    （起動時バッチ。recap_generation_service.run_allの直後に呼ぶ）。

    今日の復習は資格試験目標に限る（仕様変更2026-12-03）ため、読書目標は対象外とする
    （対象のままだと出題先の無いクイズを生成するだけになる）。
    1件の失敗が他のテーマ・目標を止めないよう、テーマごとに取り消して続行する
    （recap_generation_service.run_for_goalのチャンク単位コミットと同じ考え方）。
    目標単位でまとめてコミットすると、1テーマのAI呼び出し失敗（SQLiteの書き込みロック
    競合等）で同じ目標の他のテーマの生成結果まで失われ、「今日の復習」に反映されるまで
    次回起動を待つ範囲が不必要に広がる（2026-12-03、実機ログで確認した事象の再発防止）。
    戻り値は生成した問題の総件数。
    """
    goals = ai_context_exam.list_active_exam_goals(session)
    total = 0
    for goal in goals:
        for theme in _themes_without_quiz(session, goal):
            try:
                total += generate_for_theme(session, goal, theme)
                session.commit()
            except Exception:  # noqa: BLE001 - 1件の失敗で起動時処理全体を止めないため意図的に握りつぶす
                _logger.exception(
                    "復習クイズの生成に失敗しました: goal_id=%s theme_id=%s", goal.id, theme.id
                )
                session.rollback()
    return total
