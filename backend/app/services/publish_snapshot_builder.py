"""公開スナップショットの構築（開発Todo_Web公開_v1.0 単位4）。

publish_server既存API（単位2、`publish_server/app/schemas/gantt.py`・`vocab.py`・`quiz.py`）の
リクエスト形にそのまま合わせて辞書を組み立てる。既存のローカルクエリ（`schedule_service.
get_schedule_view`・`vocab_service.get_deck`/`list_cards_for_deck`）を再利用し、重複した
クエリは書かない（CLAUDE.md DRYの原則）。

`canonical_json`で作った文字列が、そのまま①アップロード本文の元データ
②`publish_target.last_published_snapshot_json`に保存する値、になる（1箇所で作って
2箇所で使う）。「未反映の変更あり」判定は、保存済みのこの文字列と今組み立て直した
文字列を比較するだけで行う（ハッシュ化はしない。文字列比較で十分なため、別の列を
持たずDRYを保つ）。

**D-03（単語帳由来の問題のみを公開）**: `build_quiz_snapshot`は
`QuizQuestion.vocab_card_id.in_(そのデッキのカードid)`でのみ問い合わせる。
`vocab_card_id`と`theme_id`は排他（`ck_quiz_question_single_source`、`app/models/quiz.py`）
のため、この条件に合致する行は構造的にテーマ由来を含み得ない。
"""

from __future__ import annotations

import datetime as dt
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.quiz import QuizQuestion
from app.models.vocab import VocabCard
from app.services import calendar_service, goal_service, schedule_service, vocab_service


def canonical_json(payload: dict) -> str:
    """保存・比較用の正規化JSON文字列（キー昇順・区切り固定）を返す。"""
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def build_gantt_snapshot(session: Session, goal_id: int) -> dict:
    """1目標分のガントのスナップショットを組み立てる（`GanttSnapshotUploadRequest`形）。"""
    goal = goal_service.get_goal(session, goal_id)
    view = schedule_service.get_schedule_view(session, goal)

    items = [
        {
            "local_item_id": item.id,
            "title": item.title,
            "description": item.description,
            "planned_start_date": item.planned_start_date.isoformat(),
            "planned_end_date": item.planned_end_date.isoformat(),
            "status": item.status.value,
            "actual_start_date": (
                item.actual_start_date.isoformat() if item.actual_start_date else None
            ),
            "actual_end_date": (item.actual_end_date.isoformat() if item.actual_end_date else None),
            "display_order": item.display_order,
        }
        for item in view.items
    ]
    columns = [
        {
            "local_column_id": column.id,
            "name": column.name,
            "column_type": column.column_type.value,
            "display_order": column.display_order,
        }
        for column in view.columns
    ]
    cells = [
        {"local_item_id": item_id, "local_column_id": column_id, "value": value}
        for item_id, column_values in view.cells_by_item_id.items()
        for column_id, value in column_values.items()
    ]
    holidays = [h.isoformat() for h in _holiday_dates_for_items(session, view.items)]

    return {
        "goal_name": goal.name,
        "items": items,
        "columns": columns,
        "cells": cells,
        "holidays": holidays,
    }


def _holiday_dates_for_items(session: Session, items: list) -> list[dt.date]:
    """作業項目の予定・実績日の範囲に含まれる祝日を返す（単位3で確定したD-05の方式。
    公開ビューアには祝日の取得元が無いため、スナップショットへ同梱する）。
    """
    dates: list[dt.date] = []
    for item in items:
        dates.append(item.planned_start_date)
        dates.append(item.planned_end_date)
        if item.actual_start_date:
            dates.append(item.actual_start_date)
        if item.actual_end_date:
            dates.append(item.actual_end_date)
    if not dates:
        return []
    holidays = calendar_service.list_holidays(session, min(dates), max(dates))
    return [h.holiday_date for h in holidays]


def build_vocab_snapshot(session: Session, deck_id: int) -> dict:
    """1単語帳デッキ分のスナップショットを組み立てる（`VocabDeckUploadRequest`形）。"""
    deck = vocab_service.get_deck(session, deck_id)
    cards = vocab_service.list_cards_for_deck(session, deck_id)
    return {
        "deck_name": deck.name,
        "cards": [
            {
                "local_card_id": card.id,
                "card_type": card.card_type.value,
                "term": card.term,
                "meaning": card.meaning,
                "aliases": card.aliases,
                "note": card.note,
                "situation_text": card.situation_text,
                "question_text": card.question_text,
                "display_order": card.display_order,
            }
            for card in cards
        ],
    }


def build_quiz_snapshot(session: Session, deck_id: int) -> dict:
    """1単語帳デッキに由来する問題のスナップショットを組み立てる
    （`QuizQuestionUploadRequest`形）。D-03：`vocab_card_id`がこのデッキのカードに
    実在する行のみを対象にする（テーマ由来は構造的に含まれない）。
    """
    card_ids = [
        row[0]
        for row in session.execute(select(VocabCard.id).where(VocabCard.deck_id == deck_id)).all()
    ]
    if not card_ids:
        return {"questions": []}
    questions = (
        session.execute(
            select(QuizQuestion)
            .where(QuizQuestion.vocab_card_id.in_(card_ids))
            .order_by(QuizQuestion.id)
        )
        .scalars()
        .all()
    )
    return {
        "questions": [
            {
                "local_question_id": question.id,
                "local_card_id": question.vocab_card_id,
                "question_text": question.question_text,
                "choice_1": question.choice_1,
                "choice_2": question.choice_2,
                "choice_3": question.choice_3,
                "choice_4": question.choice_4,
                "correct_choice_index": question.correct_choice_index,
                "explanation": question.explanation,
            }
            for question in questions
        ]
    }
