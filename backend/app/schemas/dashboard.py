"""ダッシュボードのレスポンススキーマ（仕様書6.1 SC-01、実装フェーズ分割計画書Phase6）。

ここで返す値はいずれもDBに保存しない派生値であり、Phase2で実装・テスト済みの
metrics_service/schedule_service等を組み合わせて都度算出する
（CLAUDE.md「日次ノルマ・残量・現在周回の保存」禁止と同じ原則）。
"""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel

from app.constants.enums import DayType, GoalCategory, RecordState, ScheduleItemStatus
from app.schemas.book import BookRead
from app.schemas.setting import DashboardLayoutCard
from app.schemas.work import WorkAssignmentRead


class GoalCardRead(BaseModel):
    """目標カード（仕様書6.1「進行中の各目標について、全体進捗率、残日数を表示」）。
    完了予測日との乖離・警告・強制リプランは教材分量の廃止に伴い算出根拠（速度・ノルマ）
    ごと廃止した（開発Todo_資格試験教材分量廃止・スケジュール統合_v1.0 D-06・D-11）。

    category=READINGの場合、progress_rate・remaining_daysは書籍の派生値（ページ進捗・
    読了目標日までの残日数）で上書きする（要件定義書R-71、Phase17）。
    bookには読書進捗の全体（直近記録日・連続記録日数を含む）を格納する。

    category=WORKの場合、progress_rate・remaining_daysは対象外（materials・exam_subjectsを
    持たないため元々Noneのまま。要件定義書R-74）。work_assignmentに仕事進捗の全体
    （経過日数・直近記録日・連続記録日数・直近の月次報告有無を含む）を格納する
    （実装フェーズ分割計画書Phase23、読書のDSH-06相当のDSH-07）。

    roadmap_* は道のりマップの縮小版（開発Todo_道のりマップ_v1.0.md §0 U15）用の軽量フィールド。
    線データ・目印データは返さず、既存のprogress_rateを再利用する
    （初期表示2秒要件を損なわない。重い算出はGET /goals/{id}/roadmapへ分離）。
    """

    goal_id: int
    goal_name: str
    category: GoalCategory
    progress_rate: float | None
    remaining_days: int | None
    book: BookRead | None = None
    work_assignment: WorkAssignmentRead | None = None
    roadmap_progress_ratio: float | None = None
    roadmap_is_achieved: bool = False
    #: 未判断のAI修正案がある目標（開発Todo_スケジュール・ガントチャート_v1.1 13.8、単位5）。
    has_pending_schedule_revision: bool = False


class GoalStatsRead(BaseModel):
    """統計サマリ（仕様書6.1「連続報告日数、直近30日の報告率、バッファ消費率」）。
    実効速度は教材分量の廃止に伴い算出根拠が無くなったため廃止した（D-06）。

    連続報告日数・報告率・バッファ消費率はgoal.start_dateを起点に算出するため、
    ACTIVEな目標ごとに1件を返す。
    """

    goal_id: int
    goal_name: str
    consecutive_report_days: int
    recent_report_rate: float
    buffer_usage_rate: float | None


class TodayScheduleItemRead(BaseModel):
    """本日のノルマ（開発Todo_資格試験教材分量廃止・スケジュール統合_v1.0 D-03）。
    数量（目標分量・目標時間・現在周回）は廃止し、本日の報告対象になる作業項目
    （ScheduleItem）の一覧とする。判定は`GET /records/{date}/schedule-items`と同じ
    （CLAUDE.md DRYの原則）。対象は資格試験目標のみ。
    """

    schedule_item_id: int
    title: str
    planned_start_date: dt.date
    planned_end_date: dt.date
    status: ScheduleItemStatus
    goal_id: int
    goal_name: str


class WeeklyDigestRead(BaseModel):
    """先週のまとめ（仕様書6.1「先週のまとめ」、S-4 4-4）。

    AI週次要約（is_anonymized=Falseの版）が既に生成済みならその本文を、無ければ
    （AI未設定、または生成前）非AI集計（記録日数・投下時間）へフォールバックする。
    ai_summary_textがNoneのときのみrecorded_days・total_minutesを画面が使う。
    """

    goal_id: int
    goal_name: str
    week_start_date: dt.date
    week_end_date: dt.date
    ai_summary_text: str | None
    recorded_days: int
    total_minutes: int | None


class GoalQuizCountRead(BaseModel):
    """今日の復習クイズの件数（目標別、開発Todo_復習クイズ_v1.0。仕様変更2026-12-03で
    目標非依存の単一値から目標別の配列へ変更。今日の復習は資格試験目標に限るため、
    資格試験以外の目標IDはここに含まれない）。
    """

    goal_id: int
    count: int


class OnThisDayRead(BaseModel):
    """1年前の今日（開発Todo_1年前の今日_v1.0）。アプリ全体の値（goal_idに依存しない、
    目標タブの切り替えに影響されない）として1件のみ返す。month_agoから「どのくらい前か」の
    表示文言（「1年前」「半年前」等）を組み立てるのはフロントエンド（ゼロハードコーディング、
    CODING_RULES.md「画面文言はロケールファイルへ」）。
    """

    record_date: dt.date
    goal_id: int
    goal_name: str
    category: GoalCategory
    excerpt: str
    months_ago: int


class DashboardRead(BaseModel):
    """データ構造編6.2「GET /dashboard: ダッシュボードに必要な全情報を一括取得」。

    初期表示2秒以内の性能要件のため、複数エンドポイントへ個別に取得しに行かず本レスポンス
    1回で完結させる（今日の一言のみ例外で GET /daily-message へ分離、同6.2に明記）。
    論理的な本日・記録状態は GET /records/today と同じ値だが、ダッシュボード画面が
    往復を増やさず取得できるようここにも含める（/records/todayは他画面からも汎用的に
    参照されるため存続する）。

    has_ever_reported_record は初回記録バナー（S-4 4-2）の非表示条件に使う。

    show_reminder_onboarding_prompt・show_reminder_autostart_banner は記録リマインドの
    到達性案内（開発Todo リマインド導線 D2・D5）の表示条件。都度算出するため保存しない。
    """

    logical_date: dt.date
    record_state: RecordState | None
    today_day_type: DayType
    report_rate_window_days: int
    goal_cards: list[GoalCardRead]
    goal_stats: list[GoalStatsRead]
    today_schedule_items: list[TodayScheduleItemRead]
    available_slot_names: list[str]
    has_ever_reported_record: bool
    weekly_digests: list[WeeklyDigestRead]
    show_reminder_onboarding_prompt: bool
    show_reminder_autostart_banner: bool
    #: 今日の復習クイズの件数（1日の上限まで、目標別。資格試験目標のみ、
    #: 開発Todo_復習クイズ_v1.0、仕様変更2026-12-03）。
    today_quiz_counts: list[GoalQuizCountRead]
    #: 1年前の今日（開発Todo_1年前の今日_v1.0）。表示しない日・候補が無い日はNone。
    on_this_day: OnThisDayRead | None
    #: ダッシュボードのカスタマイズ機能（表示順・幅・表示/非表示、データ構造編1.1改85）。
    #: `PATCH /settings`（`dashboard_layout.cards`）と同じ構造をそのまま返す。
    #: 読み出しをGET /dashboardに含めるのは、初期表示2秒以内の性能要件のため
    #: 専用の往復（GET /settings）を増やさない方針（本ファイル冒頭の原則）に従うため。
    #: 保存（書き込み）は既存のPATCH /settings経路を使う（新規の保存APIを増やさない）。
    layout_cards: list[DashboardLayoutCard]
