"""分析画面固有の算出（仕様書6.8 SC-09、データ構造編8章、実装フェーズ分割計画書Phase9）。

metrics_service等、既存章の算出ロジックはそれぞれの担当ファイルに置く（12〜14章）。
本ファイルには、それらのどの章にも属さない分析画面固有の算出（成長記述の抽出等）のみを置く。
教材の計画線（旧compute_plan_line）は、教材分量の廃止（教材分量廃止・スケジュール統合
D-07）に伴いガントチャート（ANL-04）ごと撤去した。計画との比較はschedule_revision_service
（ユーザー作成のスケジュールとAIのリプラン提案）に一本化する。
"""

import datetime as dt
from dataclasses import dataclass

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.constants.enums import AiPurpose, ChatRole, GoalCategory
from app.models.book import Book
from app.models.goal import Goal
from app.models.quiz import QuizAnswerLog
from app.models.recap import RecapTheme
from app.models.record import ChatMessage, DailyRecord, DailyRecordMood, ReadingLog, WorkLog
from app.models.work import WorkAssignment
from app.services.exceptions import NotFoundError, ValidationError
from app.services.weekly_summary_service import week_start_of

#: 成長記述タブ（日次フィードバックのAI応答）のカテゴリとpurposeの対応（Phase26）。
_GROWTH_DESCRIPTION_PURPOSE_BY_CATEGORY = {
    GoalCategory.EXAM: AiPurpose.DAILY_FEEDBACK,
    GoalCategory.READING: AiPurpose.DAILY_FEEDBACK_READING,
    GoalCategory.WORK: AiPurpose.DAILY_FEEDBACK_WORK,
}
#: 上記の逆引き（purpose→category）。assign_growth_description_goalが、成長記述と無関係な
#: purpose（週次要約・総括レポート等）のメッセージを渡された場合に安全にNoneを返せるよう
#: dict.get()で参照できる形にする（Phase26レビューで発見、next()のStopIteration回避）。
_GROWTH_DESCRIPTION_PURPOSE_BY_CATEGORY_REVERSE = {
    purpose: category for category, purpose in _GROWTH_DESCRIPTION_PURPOSE_BY_CATEGORY.items()
}


@dataclass(frozen=True)
class GrowthDescriptionEntry:
    """成長記述タブの1件（仕様書6.8「AIによる過去記述との比較結果の履歴」、ANL-07）。

    message_id・goal_id はPhase26で追加した。goal_id が None のエントリは、目標単位分離
    （chat_message.goal_id追加）より前に生成されたレガシーメッセージで、どの目標宛てか
    技術的に判別不能なため「未割り当て」として扱う（分析タブ上で利用者が手動で割り当てる）。
    """

    message_id: int
    record_date: dt.date
    content: str
    goal_id: int | None


def list_growth_descriptions(session: Session, goal: Goal) -> list[GrowthDescriptionEntry]:
    """指定した目標宛ての日次報告フィードバック応答を日付順（新しい順）に列挙する。

    データ構造編8章のエンドポイント一覧（/analytics/quality・progress・forecast・speed・
    gantt）には成長記述タブ用のエンドポイントが明記されていないが、仕様書6.8で7タブ構成の
    1つ（ANL-07、MVP）として必須のため、Phase9実装判断として追加した。

    Phase26で日次フィードバックのAI対話を目標単位の会話へ分離し（未決事項L-07の解消方針
    転換）、本関数もgoal_idで絞り込む方式に変更した。goal.categoryに対応するpurposeの
    レガシーメッセージ（goal_id=NULL、移行前に生成されたため目標が未確定）も「未割り当て」
    として合わせて返し、利用者が分析タブ上で目標を手動で割り当てられるようにする
    （assign_growth_description_goal参照）。

    構造化された「成長の指摘」欄のみを抽出することはしない。抽出見出し文言（例:
    「## 2. 成長の指摘」）はprompt_templateテーブルの内容であり画面から編集可能なため、
    それに依存した文字列パースはハルシネーション・仕様不一致の原因になり得るためである。
    """
    purpose = _GROWTH_DESCRIPTION_PURPOSE_BY_CATEGORY[goal.category]
    rows = (
        session.query(
            ChatMessage.id, DailyRecord.record_date, ChatMessage.content, ChatMessage.goal_id
        )
        .join(ChatMessage, ChatMessage.daily_record_id == DailyRecord.id)
        .filter(
            ChatMessage.role == ChatRole.ASSISTANT,
            or_(
                ChatMessage.goal_id == goal.id,
                (ChatMessage.goal_id.is_(None)) & (ChatMessage.purpose == purpose),
            ),
        )
        .order_by(DailyRecord.record_date.desc(), ChatMessage.sequence.desc())
        .all()
    )
    return [
        GrowthDescriptionEntry(
            message_id=row[0], record_date=row[1], content=row[2], goal_id=row[3]
        )
        for row in rows
    ]


def assign_growth_description_goal(session: Session, message: ChatMessage, goal: Goal) -> None:
    """未割り当ての成長記述（chat_message.goal_id=NULL）に目標を手動で割り当てる（Phase26）。

    移行前のレガシーメッセージはどの目標宛てか技術的に判別不能なため、利用者が分析タブ上の
    プルダウンから記憶を頼りに割り当てる（データの再生成は行わず、goal_id列の更新のみ）。
    メッセージのpurpose（DAILY_FEEDBACK等）に対応するカテゴリと異なる目標は割り当てられない
    （例: 読書の想起記録の対話を資格試験目標に割り当てることはできない）。既に割り当て済み
    （goal_id が非NULL）のメッセージは対象外とする（誤操作による付け替え防止）。
    """
    if message.goal_id is not None:
        raise ValidationError("This message is already assigned to a goal as a growth description")
    expected_category = _GROWTH_DESCRIPTION_PURPOSE_BY_CATEGORY_REVERSE.get(message.purpose)
    if expected_category is None:
        raise ValidationError("This message cannot be assigned to a goal as a growth description")
    if goal.category != expected_category:
        raise ValidationError(
            f"This message can only be assigned to a goal with category {expected_category.value}"
        )
    message.goal_id = goal.id
    session.flush()


def get_chat_message(session: Session, message_id: int) -> ChatMessage:
    message = session.get(ChatMessage, message_id)
    if message is None:
        raise NotFoundError("ChatMessage", message_id)
    return message


@dataclass(frozen=True)
class ReadingLogEntry:
    """分析画面「読書記録」タブの1件（読書目標category=READING向け、6.8補足）。

    資格試験の品質推移・進捗等5タブはMaterial（教材）に依存するため読書目標には
    適用できない。代わりに日々の想起記録（recall_body）を新しい順に列挙する
    （仕様書6.10「実績推移」の読書向け読み替え＝日別の想起記録一覧、と同じ発想）。
    """

    record_date: dt.date
    recall_body: str
    current_page: int | None


def list_reading_log_entries(session: Session, book: Book) -> list[ReadingLogEntry]:
    """bookに紐づく想起記録を、記録日の新しい順に全件列挙する。

    ai_context_reading.build_reading_logs_entriesと結合条件（daily_record.id×book_id）が
    同一だが、あちらはAIプロンプト用に整形済みエントリ列を返す用途、こちらは分析タブ表示用に
    構造化データのまま返す用途のため、戻り値の形が異なり関数を分けている。
    """
    rows = (
        session.query(
            DailyRecord.record_date,
            ReadingLog.recall_body,
            ReadingLog.current_page,
        )
        .join(ReadingLog, ReadingLog.daily_record_id == DailyRecord.id)
        .filter(ReadingLog.book_id == book.id)
        .order_by(DailyRecord.record_date.desc())
        .all()
    )
    return [
        ReadingLogEntry(record_date=row[0], recall_body=row[1], current_page=row[2]) for row in rows
    ]


@dataclass(frozen=True)
class WorkLogEntry:
    """分析画面「業務記録」タブの1件（仕事目標category=WORK向け、6.8補足）。

    読書と同じ理由でMaterial非依存の一覧表示とする。日々の業務記録（body）を
    新しい順に列挙する（仕様書6.10「実績推移」の仕事向け読み替え＝日別の業務記録一覧）。
    """

    record_date: dt.date
    body: str


def list_work_log_entries(session: Session, work_assignment: WorkAssignment) -> list[WorkLogEntry]:
    """work_assignmentに紐づく業務記録を、記録日の新しい順に全件列挙する。

    ai_context_work.build_work_logs_entries_for_periodと結合条件
    （daily_record.id×work_assignment_id）が同一だが、読書と同じ理由
    （list_reading_log_entries参照）で戻り値の形が異なるため関数を分けている。
    """
    rows = (
        session.query(DailyRecord.record_date, WorkLog.body)
        .join(WorkLog, WorkLog.daily_record_id == DailyRecord.id)
        .filter(WorkLog.work_assignment_id == work_assignment.id)
        .order_by(DailyRecord.record_date.desc())
        .all()
    )
    return [WorkLogEntry(record_date=row[0], body=row[1]) for row in rows]


@dataclass(frozen=True)
class MoodTrendEntry:
    """分析画面「気分の推移」タブの1件（ひとこと記録モード、開発Todo「ひとこと記録」
    v1.0 要件5）。気分はdaily_record_mood（カテゴリ別、目標非依存）に保存されるため、
    読書記録・業務記録タブ（book/work_assignment単位）とは異なりcategory単位で取得する。
    """

    record_date: dt.date
    mood_value: int


def list_mood_trend_entries(session: Session, category: GoalCategory) -> list[MoodTrendEntry]:
    """指定カテゴリの気分スタンプを、記録日の古い順に全件列挙する（折れ線表示用）。

    気分を1件も入力していない利用者には空配列を返す（エラーとしない、list_reading_log_
    entries等と同じ方針）。
    """
    rows = (
        session.query(DailyRecord.record_date, DailyRecordMood.mood_value)
        .join(DailyRecordMood, DailyRecordMood.daily_record_id == DailyRecord.id)
        .filter(DailyRecordMood.category == category)
        .order_by(DailyRecord.record_date.asc())
        .all()
    )
    return [MoodTrendEntry(record_date=row[0], mood_value=row[1]) for row in rows]


@dataclass(frozen=True)
class QuizAccuracyPoint:
    """分析画面「クイズ正答率」タブの週単位の推移点（開発Todo_復習クイズ_v1.0、仕様書6.8）。"""

    period_start: dt.date
    period_end: dt.date
    answer_count: int
    correct_count: int


@dataclass(frozen=True)
class QuizThemeAccuracy:
    """テーマ別の正答率（「苦手なテーマ」表示用、正答率の低い順に返す）。"""

    theme_id: int
    theme_name: str
    answer_count: int
    correct_count: int


def compute_quiz_accuracy_trend(session: Session, goal: Goal) -> list[QuizAccuracyPoint]:
    """goalの復習クイズの解答履歴を、月曜始まりの週ごとに集計する（古い週から順）。"""
    rows = session.execute(
        select(QuizAnswerLog.answered_at, QuizAnswerLog.is_correct)
        .join(RecapTheme, RecapTheme.id == QuizAnswerLog.theme_id)
        .where(RecapTheme.goal_id == goal.id)
        .order_by(QuizAnswerLog.answered_at)
    ).all()
    buckets: dict[dt.date, list[bool]] = {}
    for answered_at, is_correct in rows:
        week_start = week_start_of(answered_at.date())
        buckets.setdefault(week_start, []).append(is_correct)
    return [
        QuizAccuracyPoint(
            period_start=week_start,
            period_end=week_start + dt.timedelta(days=6),
            answer_count=len(values),
            correct_count=sum(values),
        )
        for week_start, values in sorted(buckets.items())
    ]


def compute_quiz_theme_accuracy(session: Session, goal: Goal) -> list[QuizThemeAccuracy]:
    """テーマ別の正答率を、低い順（苦手なテーマが先頭）に返す。1件も解答していないテーマは
    対象外（分母が無く正答率を定義できないため）。
    """
    rows = session.execute(
        select(
            RecapTheme.id,
            RecapTheme.name,
            func.count(QuizAnswerLog.id),
            func.sum(QuizAnswerLog.is_correct),
        )
        .join(QuizAnswerLog, QuizAnswerLog.theme_id == RecapTheme.id)
        .where(RecapTheme.goal_id == goal.id)
        .group_by(RecapTheme.id, RecapTheme.name)
    ).all()
    themes = [
        QuizThemeAccuracy(
            theme_id=row[0], theme_name=row[1], answer_count=row[2], correct_count=row[3] or 0
        )
        for row in rows
    ]
    themes.sort(key=lambda t: t.correct_count / t.answer_count)
    return themes
