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

**Web版問題集機能（開発Todo_Web版問題集・ガント充実_v1.0 D-5）**: `build_vocab_snapshot`は
ワードノートタブの絞り込み（`vocab_service.filter_cards`）をpublish_server側でも再現できる
よう、各カードの`is_checked`と、絞り込みの閾値設定（`vocab.weak_accuracy_percent`・
`vocab.mastery_streak`）を同梱する。閾値は祝日データ（D-05、ガントスナップショット）と同じ
理由でスナップショットへ同梱する方式を採る（publish_server側に設定の仕組みを新設しない）。
"""

from __future__ import annotations

import datetime as dt
import json

from sqlalchemy.orm import Session

from app.constants.app_setting_keys import VOCAB_MASTERY_STREAK, VOCAB_WEAK_ACCURACY_PERCENT
from app.services import (
    calendar_service,
    goal_service,
    schedule_service,
    setting_reader,
    vocab_service,
)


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
    """1単語帳デッキ分のスナップショットを組み立てる（`VocabDeckUploadRequest`形）。

    `is_checked`・`weak_accuracy_percent`・`mastery_streak`はWeb版問題集機能の絞り込み用
    （モジュールdocstring参照）。
    """
    deck = vocab_service.get_deck(session, deck_id)
    cards = vocab_service.list_cards_for_deck(session, deck_id)
    return {
        "deck_name": deck.name,
        "weak_accuracy_percent": setting_reader.get_int(session, VOCAB_WEAK_ACCURACY_PERCENT),
        "mastery_streak": setting_reader.get_int(session, VOCAB_MASTERY_STREAK),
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
                "is_checked": card.is_checked,
                "display_order": card.display_order,
            }
            for card in cards
        ],
    }
