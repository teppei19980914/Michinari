"""振り返り（テーマ別・週またぎ累積）の報告収集と分類結果の取り込み（資格試験の日記・読書の
想起記録が対象）。AI呼び出しは含まず、分類結果の解釈と永続化だけを担う。

報告本文は RecapEntry に複製せず、参照（種類・ID）だけを持つ。振り返りの生成時に元の報告を
読み直すため、利用者が後から直した内容が反映される。
"""

import datetime as dt
import re
from collections import defaultdict
from dataclasses import dataclass
from typing import Protocol

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from app.ai import question_safety
from app.constants.enums import GoalCategory, RecapSourceKind
from app.constants.recap import RECAP_THEME_NAME_MAX_LENGTH
from app.models.base import utcnow
from app.models.book import Book
from app.models.goal import Goal
from app.models.recap import RecapEntry, RecapTheme, RecapThemeLink
from app.models.record import DailyGoalDiary, DailyRecord, ReadingLog, diary_text_expr
from app.services import exam_chat_text_service
from app.services.exceptions import NotFoundError, RecapThemeNameConflictError

THEME_NAME_MAX_LENGTH = RECAP_THEME_NAME_MAX_LENGTH

_CLASSIFICATION_LINE = re.compile(r"^\s*#(\d+)\s*[:：]\s*(.+?)\s*$")
_THEME_SEPARATORS = re.compile(r"[、,，]")


@dataclass(frozen=True)
class EntryText:
    entry_id: int
    record_date: dt.date
    text: str


def parse_classification(response_text: str, known_entry_ids: set[int]) -> dict[int, list[str]]:
    """AIの分類応答（1行1報告の「#報告ID: テーマ名、テーマ名」形式）を解釈する。

    知らないIDの行・形式に合わない行は無視する（その報告は未分類のまま残り、次回の
    バッチで再度分類される）。テーマ名は前後の空白を除き、重複を除いて順序を保つ。
    """
    result: dict[int, list[str]] = {}
    for line in response_text.splitlines():
        match = _CLASSIFICATION_LINE.match(line)
        if match is None:
            continue
        entry_id = int(match.group(1))
        if entry_id not in known_entry_ids:
            continue
        names: list[str] = []
        for raw_name in _THEME_SEPARATORS.split(match.group(2)):
            name = raw_name.strip()[:THEME_NAME_MAX_LENGTH]
            if name and name not in names:
                names.append(name)
        if names:
            result[entry_id] = names
    return result


def _nonempty(column):
    return column.isnot(None) & (column != "")


def _synthesize_chat_only_diary_rows(
    session: Session,
    goal: Goal,
    start: dt.date,
    end: dt.date,
    known_dates: set[dt.date],
) -> list[tuple[int, dt.date]]:
    """日記が空（または未作成）でも、日次報告チャットでの発言がある日は、空の
    `DailyGoalDiary`を用意してテーマ累積の対象に含める（仕様変更2026-12-03、判断3：
    新規RecapSourceKindではなく既存のDIARY経路を拡張する方式。理由は`entry_texts`の
    `_merge_exam_chat_text`docstring参照）。資格試験の目標のみが呼ぶ。
    """
    chat_texts = exam_chat_text_service.collect_user_chat_texts(session, goal.id, start, end)
    candidate_dates = sorted(
        record_date
        for record_date, text in chat_texts.items()
        if text.strip() and record_date not in known_dates
    )
    if not candidate_dates:
        return []
    existing_by_date = dict(
        session.execute(
            select(DailyRecord.record_date, DailyGoalDiary.id)
            .join(DailyGoalDiary, DailyGoalDiary.daily_record_id == DailyRecord.id)
            .where(
                DailyGoalDiary.goal_id == goal.id,
                DailyRecord.record_date.in_(candidate_dates),
            )
        ).all()
    )
    missing_dates = [d for d in candidate_dates if d not in existing_by_date]
    daily_record_ids_by_date: dict[dt.date, int] = {}
    if missing_dates:
        daily_record_ids_by_date = dict(
            session.execute(
                select(DailyRecord.record_date, DailyRecord.id).where(
                    DailyRecord.record_date.in_(missing_dates)
                )
            ).all()
        )
    rows: list[tuple[int, dt.date]] = [
        (diary_id, record_date) for record_date, diary_id in existing_by_date.items()
    ]
    new_diaries: list[tuple[DailyGoalDiary, dt.date]] = []
    for record_date in missing_dates:
        daily_record_id = daily_record_ids_by_date.get(record_date)
        # チャットがある日は日次報告が必ず存在するため到達しない防御的分岐。
        if daily_record_id is None:  # pragma: no cover
            continue
        diary = DailyGoalDiary(
            daily_record_id=daily_record_id, goal_id=goal.id, diary_body="", diary_learned=""
        )
        session.add(diary)
        new_diaries.append((diary, record_date))
    if new_diaries:
        session.flush()
        rows.extend((diary.id, record_date) for diary, record_date in new_diaries)
    return rows


def collect_pending_entries(
    session: Session, goal: Goal, start: dt.date, end: dt.date
) -> list[RecapEntry]:
    """期間内の報告のうち、まだ RecapEntry がないものを登録し、未分類の全件を返す。

    資格試験は learned（学んだこと）を優先し、未入力の旧データだけ body（旧仕様の本文）を
    使う。報告が空のものは対象外（テーマ分類する内容が無い）。ただし資格試験の目標は、
    日記が空でも日次報告チャットでの発言があればその日も対象に含める（仕様変更2026-12-03）。
    """
    diary_rows = session.execute(
        select(DailyGoalDiary.id, DailyRecord.record_date)
        .join(DailyRecord, DailyGoalDiary.daily_record_id == DailyRecord.id)
        .where(
            DailyGoalDiary.goal_id == goal.id,
            DailyRecord.record_date >= start,
            DailyRecord.record_date <= end,
            or_(
                _nonempty(DailyGoalDiary.diary_learned),
                _nonempty(DailyGoalDiary.diary_body),
            ),
        )
    ).all()
    if goal.category == GoalCategory.EXAM:
        known_dates = {record_date for _, record_date in diary_rows}
        diary_rows = diary_rows + _synthesize_chat_only_diary_rows(
            session, goal, start, end, known_dates
        )
    reading_rows = session.execute(
        select(ReadingLog.id, DailyRecord.record_date)
        .join(Book, ReadingLog.book_id == Book.id)
        .join(DailyRecord, ReadingLog.daily_record_id == DailyRecord.id)
        .where(
            Book.goal_id == goal.id,
            DailyRecord.record_date >= start,
            DailyRecord.record_date <= end,
            _nonempty(ReadingLog.recall_body),
        )
    ).all()

    candidate_ids = [source_id for source_id, _ in diary_rows] + [
        source_id for source_id, _ in reading_rows
    ]
    known = set()
    if candidate_ids:
        known = set(
            session.execute(
                select(RecapEntry.source_kind, RecapEntry.source_id).where(
                    RecapEntry.goal_id == goal.id,
                    RecapEntry.source_id.in_(candidate_ids),
                )
            ).all()
        )
    for kind, rows in (
        (RecapSourceKind.DIARY, diary_rows),
        (RecapSourceKind.READING, reading_rows),
    ):
        for source_id, record_date in rows:
            if (kind, source_id) not in known:
                session.add(
                    RecapEntry(
                        goal_id=goal.id,
                        source_kind=kind,
                        source_id=source_id,
                        record_date=record_date,
                    )
                )
    session.flush()

    return list(
        session.scalars(
            select(RecapEntry)
            .where(RecapEntry.goal_id == goal.id, RecapEntry.classified_at.is_(None))
            .order_by(RecapEntry.record_date, RecapEntry.id)
        ).all()
    )


class _HasText(Protocol):
    """`chunk_by_chars`が要求する最小の形（`.text`のみ）。`EntryText`のほか、単語帳由来の
    クイズ生成（開発Todo_単語帳_v1.0 要件B）が渡すカード用のテキスト項目もこれを満たす。
    """

    text: str


def chunk_by_chars(texts: list[_HasText], budget: int):
    """本文を、合計文字数が予算を超えないよう順に区切る（1件が予算を超える場合は単独）。

    recap・復習クイズ（開発Todo_復習クイズ_v1.0）・単語帳由来のクイズ生成（開発Todo_
    単語帳_v1.0 要件B）のAI呼び出しで使う共通処理（CLAUDE.md DRYの原則。元は
    `recap_generation_service._chunk_by_chars`だったものを本モジュールへ移設）。
    """
    chunk: list[_HasText] = []
    size = 0
    for item in texts:
        if chunk and size + len(item.text) > budget:
            yield chunk
            chunk, size = [], 0
        chunk.append(item)
        size += len(item.text)
    if chunk:
        yield chunk


def _merge_exam_chat_text(
    session: Session,
    diary_entries: list[RecapEntry],
    texts: dict[tuple[RecapSourceKind, int], str],
) -> None:
    """資格試験の目標の日記本文へ、日次報告チャットでの発言を連結する（仕様変更
    2026-12-03、判断2：新規RecapSourceKindを設けず既存のDIARY本文へ統合する方式を採る）。

    新設のCHAT種別だと、1日分のチャットを指す安定した`source_id`が無い（`daily_record_id`
    は目標をまたいで共有されるため、`RecapEntry`の`UniqueConstraint("source_kind",
    "source_id")`と衝突しうる）。DIARY種別はすでに`DailyGoalDiary.id`という
    goal×日付で一意なIDを持つため、ここへ統合する方が安全で変更も小さい。

    チャットは即興の自由記述であり、日記本文よりAIへの指示文的な言い回しが混入しやすい
    ため、禁止語（`ai_forbidden_term`）を含む日のチャットは連結せず読み飛ばす
    （`vocab_term_suggestion_service.generate_suggestions`と同じ考え方）。禁止語一覧は
    エントリのループに入る前に1回だけ取得する（`question_safety.list_enabled_forbidden_term_keys`
    のdocstring参照、ループ内で都度`contains_forbidden_term`を呼ぶとエントリ件数分の
    N+1になる、performance-reviewerレビューで検出）。

    DIARY種別のRecapEntryは`DailyGoalDiary`からしか作られず、`DailyGoalDiary`は資格試験の
    目標に対してしか作られない（`record_service_exam.py`・本モジュールの
    `_synthesize_chat_only_diary_rows`のみが作成元）ため、ここで目標のカテゴリを
    再確認する必要はない。
    """
    forbidden_keys = question_safety.list_enabled_forbidden_term_keys(session)
    entries_by_goal: dict[int, list[RecapEntry]] = defaultdict(list)
    for entry in diary_entries:
        entries_by_goal[entry.goal_id].append(entry)
    for goal_id, goal_entries in entries_by_goal.items():
        dates = [e.record_date for e in goal_entries]
        chat_texts = exam_chat_text_service.collect_user_chat_texts(
            session, goal_id, min(dates), max(dates)
        )
        for entry in goal_entries:
            chat_text = chat_texts.get(entry.record_date, "")
            if not chat_text or question_safety.contains_any_forbidden_term(
                chat_text, forbidden_keys
            ):
                continue
            key = (RecapSourceKind.DIARY, entry.source_id)
            diary_text = texts.get(key, "")
            texts[key] = f"{diary_text}\n{chat_text}" if diary_text else chat_text


def entry_texts(session: Session, entries: list[RecapEntry]) -> list[EntryText]:
    """分類・要約に渡す報告本文を、種類ごとに一括取得して返す（1件ずつ問い合わせない）。

    資格試験の目標のDIARY種別は、日次報告チャットでの発言も連結する（仕様変更2026-12-03）。
    """
    diary_ids = [e.source_id for e in entries if e.source_kind is RecapSourceKind.DIARY]
    reading_ids = [e.source_id for e in entries if e.source_kind is RecapSourceKind.READING]
    texts: dict[tuple[RecapSourceKind, int], str] = {}
    if diary_ids:
        for diary_id, text in session.execute(
            select(DailyGoalDiary.id, diary_text_expr()).where(DailyGoalDiary.id.in_(diary_ids))
        ):
            texts[(RecapSourceKind.DIARY, diary_id)] = text or ""
    if reading_ids:
        for log in session.scalars(select(ReadingLog).where(ReadingLog.id.in_(reading_ids))):
            texts[(RecapSourceKind.READING, log.id)] = log.recall_body
    diary_entries = [e for e in entries if e.source_kind is RecapSourceKind.DIARY]
    if diary_entries:
        _merge_exam_chat_text(session, diary_entries, texts)
    return [
        EntryText(
            entry_id=e.id,
            record_date=e.record_date,
            text=texts.get((e.source_kind, e.source_id), ""),
        )
        for e in entries
    ]


def apply_classification(
    session: Session,
    goal: Goal,
    classification: dict[int, list[str]],
    *,
    now: dt.datetime | None = None,
) -> set[int]:
    """分類結果をテーマとリンクへ反映する。既存テーマ名は再利用し、無ければ新規作成する。

    未分類の報告だけを対象とし、分類済みの報告へは二重にリンクしない。戻り値は影響を受けた
    テーマIDの集合（本文の再生成対象）。
    """
    stamp = now or utcnow()
    themes_by_name = {
        theme.name: theme
        for theme in session.scalars(select(RecapTheme).where(RecapTheme.goal_id == goal.id))
    }
    entries_by_id = {
        entry.id: entry
        for entry in session.scalars(
            select(RecapEntry).where(
                RecapEntry.goal_id == goal.id,
                RecapEntry.id.in_(list(classification)),
                RecapEntry.classified_at.is_(None),
            )
        )
    }
    classified = {
        entry_id: names for entry_id, names in classification.items() if entry_id in entries_by_id
    }
    for names in classified.values():
        for name in names:
            if name not in themes_by_name:
                themes_by_name[name] = RecapTheme(goal_id=goal.id, name=name, body="")
                session.add(themes_by_name[name])
    session.flush()
    touched: set[int] = set()
    for entry_id, names in classified.items():
        entry = entries_by_id[entry_id]
        for name in names:
            theme = themes_by_name[name]
            session.add(RecapThemeLink(theme_id=theme.id, entry_id=entry.id))
            touched.add(theme.id)
        entry.classified_at = stamp
    session.flush()
    return touched


@dataclass(frozen=True)
class ThemeSummary:
    id: int
    name: str
    entry_count: int
    updated_at: dt.datetime


@dataclass(frozen=True)
class ThemeEntry:
    source_kind: RecapSourceKind
    record_date: dt.date
    text: str


def list_themes(session: Session, goal: Goal) -> list[ThemeSummary]:
    """目標のテーマを、本文の更新日時の新しい順に返す（報告件数は件数の集計）。"""
    rows = session.execute(
        select(
            RecapTheme.id,
            RecapTheme.name,
            func.count(RecapThemeLink.id),
            RecapTheme.updated_at,
        )
        .outerjoin(RecapThemeLink, RecapThemeLink.theme_id == RecapTheme.id)
        .where(RecapTheme.goal_id == goal.id)
        .group_by(RecapTheme.id, RecapTheme.name, RecapTheme.updated_at)
        .order_by(RecapTheme.updated_at.desc(), RecapTheme.id.desc())
    ).all()
    return [ThemeSummary(id=r[0], name=r[1], entry_count=r[2], updated_at=r[3]) for r in rows]


def get_theme(session: Session, theme_id: int) -> RecapTheme:
    theme = session.get(RecapTheme, theme_id)
    if theme is None:
        raise NotFoundError("recap_theme", theme_id)
    return theme


def theme_entry_rows(session: Session, theme: RecapTheme) -> list[RecapEntry]:
    """テーマに紐付く報告の行を日付順に返す。"""
    return list(
        session.scalars(
            select(RecapEntry)
            .join(RecapThemeLink, RecapThemeLink.entry_id == RecapEntry.id)
            .where(RecapThemeLink.theme_id == theme.id)
            .order_by(RecapEntry.record_date, RecapEntry.id)
        ).all()
    )


def theme_entries(session: Session, theme: RecapTheme) -> list[ThemeEntry]:
    """テーマに紐付く報告を日付順に返す。本文は元の報告を読み直した値（複製していない）。"""
    entries = theme_entry_rows(session, theme)
    texts = {t.entry_id: t.text for t in entry_texts(session, entries)}
    return [
        ThemeEntry(source_kind=e.source_kind, record_date=e.record_date, text=texts[e.id])
        for e in entries
    ]


def rename_theme(session: Session, theme: RecapTheme, name: str) -> RecapTheme:
    _ensure_name_available(session, theme, name)
    theme.name = name
    session.flush()
    return theme


def merge_themes(session: Session, source: RecapTheme, target: RecapTheme) -> RecapTheme:
    """sourceのすべての報告をtargetへ移し、sourceを削除する。本文は内容を消さず連結する。

    同じ報告が既にtargetに属する場合は重複させない。sourceの本文が空でなければ、targetの
    本文の後ろに追記する（AIを使わないため、要点は失われない）。
    """
    if source.goal_id != target.goal_id:
        raise NotFoundError("recap_theme", target.id)
    if source.id == target.id:
        return target
    already = set(
        session.scalars(
            select(RecapThemeLink.entry_id).where(RecapThemeLink.theme_id == target.id)
        ).all()
    )
    for link in session.scalars(
        select(RecapThemeLink).where(RecapThemeLink.theme_id == source.id)
    ).all():
        if link.entry_id not in already:
            link.theme_id = target.id
    session.flush()
    session.execute(delete(RecapThemeLink).where(RecapThemeLink.theme_id == source.id))
    if source.body.strip():
        target.body = f"{target.body}\n\n{source.body}" if target.body.strip() else source.body
    session.delete(source)
    session.flush()
    return target


def _ensure_name_available(session: Session, theme: RecapTheme, name: str) -> None:
    clash = session.scalar(
        select(RecapTheme.id).where(
            RecapTheme.goal_id == theme.goal_id,
            RecapTheme.name == name,
            RecapTheme.id != theme.id,
        )
    )
    if clash is not None:
        raise RecapThemeNameConflictError(name)


def goal_themes_for_export(session: Session, goal: Goal) -> list[dict]:
    """エクスポート用に、目標の全テーマ（本文・紐付く報告）を返す。

    テーマ数に比例して問い合わせが増えないよう、テーマ・リンク・報告・本文を各1回で取得する。
    """
    themes = list(
        session.scalars(
            select(RecapTheme)
            .where(RecapTheme.goal_id == goal.id)
            .order_by(RecapTheme.updated_at.desc(), RecapTheme.id.desc())
        ).all()
    )
    if not themes:
        return []
    rows = session.execute(
        select(RecapThemeLink.theme_id, RecapEntry)
        .join(RecapEntry, RecapEntry.id == RecapThemeLink.entry_id)
        .where(RecapThemeLink.theme_id.in_([theme.id for theme in themes]))
        .order_by(RecapEntry.record_date, RecapEntry.id)
    ).all()
    texts = {t.entry_id: t.text for t in entry_texts(session, [entry for _, entry in rows])}
    entries_by_theme: dict[int, list[dict]] = defaultdict(list)
    for theme_id, entry in rows:
        entries_by_theme[theme_id].append(
            {
                "record_date": entry.record_date.isoformat(),
                "source_kind": entry.source_kind.value,
                "text": texts.get(entry.id, ""),
            }
        )
    return [
        {"name": theme.name, "body": theme.body, "entries": entries_by_theme[theme.id]}
        for theme in themes
    ]
