"""起動時の初期データ投入（設計書 データ構造編 5.7）。

マイグレーションではなくアプリケーション起動時に行う。データとスキーマを
分離するためであり、既存レコードは上書きしない（冪等）。
対象: app_setting、prompt_template、day_type_default。
"""

from sqlalchemy.orm import Session

from app.constants.app_setting_keys import (
    AI_API_BASE_URL,
    AI_ASSISTANT_UID_DAILY_FEEDBACK,
    AI_ASSISTANT_UID_DAILY_FEEDBACK_BRIEF,
    AI_ASSISTANT_UID_DAILY_FEEDBACK_READING,
    AI_ASSISTANT_UID_DAILY_FEEDBACK_READING_BRIEF,
    AI_ASSISTANT_UID_DAILY_FEEDBACK_WORK,
    AI_ASSISTANT_UID_DAILY_FEEDBACK_WORK_BRIEF,
    AI_ASSISTANT_UID_DAILY_MESSAGE,
    AI_ASSISTANT_UID_EVALUATION_REPORT_WORK,
    AI_ASSISTANT_UID_GOAL_CONSULTATION,
    AI_ASSISTANT_UID_GOAL_RETROSPECTIVE,
    AI_ASSISTANT_UID_GOAL_RETROSPECTIVE_READING,
    AI_ASSISTANT_UID_GOAL_RETROSPECTIVE_WORK_MONTHLY,
    AI_ASSISTANT_UID_GOAL_RETROSPECTIVE_WORK_SEMIANNUAL,
    AI_ASSISTANT_UID_HELP,
    AI_ASSISTANT_UID_SCHEDULE_REVISION,
    AI_ASSISTANT_UID_SUMMARY_CARD,
    AI_ASSISTANT_UID_WEEKLY_SUMMARY,
    AI_ASSISTANT_UID_WEEKLY_SUMMARY_READING,
    AI_ASSISTANT_UID_WEEKLY_SUMMARY_WORK,
    AI_ATTACHMENT_MAX_COUNT,
    AI_ATTACHMENT_MAX_FILE_CHARS,
    AI_ATTACHMENT_MAX_UPLOAD_SIZE_MB,
    AI_CLIENT_ID,
    AI_FOLDER_PREFIX,
    AI_GOAL_CONSULTATION_ANSWER_MAX_CHARS,
    AI_GOAL_CONSULTATION_FOLDER_NAME,
    AI_GOAL_CONSULTATION_HISTORY_TURNS,
    AI_GOAL_CONSULTATION_QUESTION_MAX_CHARS,
    AI_HELP_ANSWER_MAX_CHARS,
    AI_HELP_FOLDER_NAME,
    AI_HELP_QUESTION_MAX_CHARS,
    AI_HOST,
    AI_LANGUAGE_DIRECTIVE_EN,
    AI_LANGUAGE_DIRECTIVE_JA,
    AI_MAX_PROMPT_CHARS,
    AI_MAX_RETRIES,
    AI_MIN_INTERVAL_SECONDS,
    AI_PERSPECTIVE_SUGGESTION_MIN_RECORDS,
    AI_SCHEDULE_REVISION_FOLDER_NAME,
    AI_SUMMARY_CARD_FOLDER_NAME,
    AI_TENANT_ID,
    AI_TIMEOUT_SECONDS,
    BACKUP_RETENTION_COUNT,
    CALENDAR_DAY_BOUNDARY_HOUR,
    DASHBOARD_LAYOUT_CARDS,
    DASHBOARD_REPORT_RATE_WINDOW_DAYS,
    DESKTOP_AUTOSTART_BANNER_DISMISSED,
    DESKTOP_LAUNCH_AT_LOGIN,
    DESKTOP_NOTIFICATION_CHECK_INTERVAL_SECONDS,
    DESKTOP_NOTIFICATION_ENABLED,
    DESKTOP_NOTIFICATION_TIME,
    DESKTOP_OPEN_BROWSER_ON_STARTUP,
    DESKTOP_REMINDER_ONBOARDING_SHOWN,
    DISPLAY_ACCENT_COLOR,
    DISPLAY_DEFAULT_GRANULARITY,
    DISPLAY_FONT_SCALE,
    DISPLAY_LOCALE,
    DISPLAY_THEME,
    HOLIDAY_BUNDLED_CSV_SHA256,
    HOLIDAY_IMPORTED_VIA_MANUAL,
    HOLIDAY_TREAT_AS_BUFFER,
    LOG_AI_ENABLED,
    LOG_RETENTION_DAYS,
    MILESTONE_BACKFILL_COMPLETED,
    MILESTONE_CONSECUTIVE_DAYS_THRESHOLDS,
    MILESTONE_EXAM_OVERALL_PROGRESS_THRESHOLDS,
    MILESTONE_READING_COMPLETED_BOOKS_THRESHOLDS,
    MILESTONE_READING_TOTAL_PAGES_THRESHOLDS,
    MILESTONE_TOTAL_RECORD_DAYS_THRESHOLDS,
    MILESTONE_VOCAB_MASTERED_TERMS_THRESHOLDS,
    MILESTONE_WORK_RECORD_COUNT_THRESHOLDS,
    ON_THIS_DAY_BODY_PREVIEW_CHARS,
    ON_THIS_DAY_CANDIDATE_MONTHS_AGO,
    ON_THIS_DAY_ENABLED,
    ON_THIS_DAY_SHOW_PROBABILITY,
    PUBLISH_CONNECTED,
    PUBLISH_HTTP_TIMEOUT_SECONDS,
    PUBLISH_SERVER_URL,
    PUBLISH_USERNAME,
    QUICK_RECORD_LAST_MODE_EXAM,
    QUICK_RECORD_LAST_MODE_READING,
    QUICK_RECORD_LAST_MODE_WORK,
    QUICK_RECORD_NOTE_MAX_CHARS,
    QUICK_RECORD_VOICE_HINT_DISMISSED,
    QUIZ_DAILY_LIMIT,
    QUIZ_INTERVAL_DAYS,
    QUIZ_QUESTIONS_PER_THEME,
    RECAP_BODY_MAX_CHARS,
    RECAP_CLASSIFY_CHUNK_CHARS,
    RECAP_MIN_RETENTION_RATIO,
    SCHEDULE_CELL_VALUE_MAX_CHARS,
    SCHEDULE_COLUMN_NAME_MAX_CHARS,
    SCHEDULE_GANTT_DAY_WIDTH_MAX_REM,
    SCHEDULE_GANTT_DAY_WIDTH_MIN_REM,
    SCHEDULE_ITEM_DESCRIPTION_MAX_CHARS,
    SCHEDULE_ITEM_TITLE_MAX_CHARS,
    SCHEDULE_MAX_CUSTOM_COLUMNS,
    SCHEDULE_MAX_ITEMS,
    SCHEDULE_REVISION_DESCRIPTION_MAX_CHARS_IN_PROMPT,
    SCHEDULE_REVISION_MAX_BLOCK_CHARS,
    SCHEDULE_REVISION_REASON_MAX_CHARS,
    SCHEDULE_REVISION_RECENT_REJECTIONS_COUNT,
    SERVER_GRACEFUL_SHUTDOWN_SECONDS,
    SERVER_PORT,
    SUMMARY_RETROACTIVE_MAX_PER_RUN,
    VOCAB_DECK_MAX_CARDS,
    VOCAB_FEEDBACK_MAX_CHARS,
    VOCAB_IMPORT_MAX_ROWS,
    VOCAB_MASTERY_STREAK,
    VOCAB_MEANING_MAX_CHARS,
    VOCAB_NOTE_MAX_CHARS,
    VOCAB_QUIZ_CARDS_PER_STARTUP,
    VOCAB_QUIZ_REFERENCE_MAX_CHARS,
    VOCAB_SESSION_DEFAULT_QUESTIONS,
    VOCAB_SESSION_MAX_QUESTIONS,
    VOCAB_SITUATION_BEST_ACTION_MAX_CHARS,
    VOCAB_SITUATION_DISTRACTOR_MAX_LENGTH_PERCENT,
    VOCAB_SITUATION_DISTRACTOR_MIN_LENGTH_PERCENT,
    VOCAB_SITUATION_EXPLANATION_MAX_CHARS,
    VOCAB_SITUATION_HEADING_MAX_CHARS,
    VOCAB_SITUATION_QUESTION_MAX_CHARS,
    VOCAB_SITUATION_TEXT_MAX_CHARS,
    VOCAB_SUGGEST_MAX_PER_RECORD,
    VOCAB_TERM_MAX_CHARS,
    VOCAB_WEAK_ACCURACY_PERCENT,
)
from app.constants.enums import AiPurpose, AppSettingValueType, DayType, RecordInputMode
from app.init import prompt_texts_common, prompt_texts_exam, prompt_texts_reading, prompt_texts_work
from app.models.ai import AiForbiddenTerm
from app.models.goal import Goal
from app.models.setting import AppSetting, DayTypeDefault, PromptTemplate

# キー: (値, 型)。値は app_setting.value に文字列として保存する（設計書 データ構造編 5.2）。
# ai.assistant_uid.* の値はNewtonX ADK側で発行済みのアシスタント識別子（UUID）であり、
# 実機確認済みの用途別既定値（実装フェーズ分割計画書 Phase 5前提、設計書 データ構造編 5.2）。
INITIAL_APP_SETTINGS: dict[str, tuple[str, AppSettingValueType]] = {
    AI_HOST: ("", AppSettingValueType.STRING),
    AI_CLIENT_ID: ("", AppSettingValueType.STRING),
    AI_TENANT_ID: ("", AppSettingValueType.STRING),
    AI_API_BASE_URL: ("", AppSettingValueType.STRING),
    AI_ASSISTANT_UID_DAILY_FEEDBACK: (
        "d18ad1c0-c7e6-4651-9ff2-4fe86af1a73b",
        AppSettingValueType.STRING,
    ),
    AI_ASSISTANT_UID_WEEKLY_SUMMARY: (
        "849c4042-c6de-404e-a1ce-89812eaf850e",
        AppSettingValueType.STRING,
    ),
    AI_ASSISTANT_UID_DAILY_MESSAGE: (
        "8ed280bb-3040-4ee3-9821-66bb7a4db125",
        AppSettingValueType.STRING,
    ),
    AI_ASSISTANT_UID_GOAL_RETROSPECTIVE: (
        "d18ad1c0-c7e6-4651-9ff2-4fe86af1a73b",
        AppSettingValueType.STRING,
    ),
    # 読書用アシスタントは実環境での疎通確認のうえ選定済み（仕様書8.9.1・12章S-07解消）。
    # AI-06は負荷が低くAI-03(今日の一言)と同系統の高速寄りアシスタント、
    # AI-07は低頻度・高品質重視でAI-04(総括レポート)と同一アシスタントを既定値とする。
    AI_ASSISTANT_UID_DAILY_FEEDBACK_READING: (
        "8ed280bb-3040-4ee3-9821-66bb7a4db125",
        AppSettingValueType.STRING,
    ),
    AI_ASSISTANT_UID_GOAL_RETROSPECTIVE_READING: (
        "d18ad1c0-c7e6-4651-9ff2-4fe86af1a73b",
        AppSettingValueType.STRING,
    ),
    # 読書用週次要約（AI-11、L-11）は資格試験用週次要約（AI-02、上記）と同じ「要約」という
    # タスクのため、対象がカテゴリを問わず同一アシスタント（Gemini 2.5 Flash・高速。
    # 「日常的な要約や調べものに適しています」）を既定値とする（2026-09-16、S-11解消。
    # 万が一利用者が設定を変更し忘れても動作不良にならないよう、既定値を空文字のままには
    # しない方針。ユーザーが明示的に変更した場合のみ設定APIから上書きする、他の用途と
    # 同じ運用）。
    AI_ASSISTANT_UID_WEEKLY_SUMMARY_READING: (
        "849c4042-c6de-404e-a1ce-89812eaf850e",
        AppSettingValueType.STRING,
    ),
    # 仕事の日次フィードバックは読書の日次フィードバックと同一アシスタント
    # （GPT-5.4-mini・高速）を既定値とする。要件定義時点で「読書機能同様に日々の頑張りを
    # 労うフィードバック」と明示されており、高頻度・低負荷という性質も読書と一致するため
    # （実装フェーズ分割計画書Phase22）。
    AI_ASSISTANT_UID_DAILY_FEEDBACK_WORK: (
        "8ed280bb-3040-4ee3-9821-66bb7a4db125",
        AppSettingValueType.STRING,
    ),
    # 月次報告・半期評価は低頻度・高品質重視のため、総括レポート（AI-04）・読了レポート
    # （AI-07）と同じアシスタント（GPT-5.4・高性能。「複雑なタスクの整理や具体的な提案に
    # 適しています」）を既定値とする（2026-09-16、S-09解消。理由はAI_ASSISTANT_UID_
    # WEEKLY_SUMMARY_READINGと同じ、空文字のまま投入しない方針）。
    AI_ASSISTANT_UID_GOAL_RETROSPECTIVE_WORK_MONTHLY: (
        "d18ad1c0-c7e6-4651-9ff2-4fe86af1a73b",
        AppSettingValueType.STRING,
    ),
    AI_ASSISTANT_UID_GOAL_RETROSPECTIVE_WORK_SEMIANNUAL: (
        "d18ad1c0-c7e6-4651-9ff2-4fe86af1a73b",
        AppSettingValueType.STRING,
    ),
    # 仕事用週次要約（L-11）は読書用（AI_ASSISTANT_UID_WEEKLY_SUMMARY_READING）と同じ理由・
    # 同じアシスタントを既定値とする（2026-09-16、S-11解消）。
    AI_ASSISTANT_UID_WEEKLY_SUMMARY_WORK: (
        "849c4042-c6de-404e-a1ce-89812eaf850e",
        AppSettingValueType.STRING,
    ),
    # AI評価レポート（要件定義書6.11）は月次報告・半期評価と同様に低頻度・高品質重視の
    # 用途のため、同じアシスタント（GPT-5.4・高性能）を既定値とする。
    AI_ASSISTANT_UID_EVALUATION_REPORT_WORK: (
        "d18ad1c0-c7e6-4651-9ff2-4fe86af1a73b",
        AppSettingValueType.STRING,
    ),
    AI_FOLDER_PREFIX: ("ミチナリ", AppSettingValueType.STRING),
    AI_TIMEOUT_SECONDS: ("60", AppSettingValueType.INTEGER),
    AI_MAX_RETRIES: ("1", AppSettingValueType.INTEGER),
    AI_MIN_INTERVAL_SECONDS: ("2", AppSettingValueType.INTEGER),
    # 添付ファイル機能導入にあわせ既定値を引き上げる（A5）。既存環境へは専用マイグレーション
    # （値一致ヒューリスティックで旧既定値30000の行のみ更新）で反映する（P9）。
    AI_MAX_PROMPT_CHARS: ("50000", AppSettingValueType.INTEGER),
    # ヘルプAIアシスタント（Phase43、開発Todo U1・U6）。既存の用途と重ならない標準モデル
    # （GPT-5 mini 高速）を既定値とする。ナレッジを持たないため、ヘルプ以外が混入しない。
    AI_ASSISTANT_UID_HELP: ("c9e542e1-a324-46d5-a02e-fe6bfaebf85a", AppSettingValueType.STRING),
    AI_HELP_FOLDER_NAME: ("ミチナリ_ヘルプ", AppSettingValueType.STRING),
    AI_HELP_QUESTION_MAX_CHARS: ("500", AppSettingValueType.INTEGER),
    AI_HELP_ANSWER_MAX_CHARS: ("2000", AppSettingValueType.INTEGER),
    #: 目標相談チャット（S09）。既定はヘルプ用と同じアシスタント（ナレッジなし、U1）。
    AI_ASSISTANT_UID_GOAL_CONSULTATION: (
        "c9e542e1-a324-46d5-a02e-fe6bfaebf85a",
        AppSettingValueType.STRING,
    ),
    #: ひとこと記録モード（開発Todo「ひとこと記録」v1.0 Q2）の短文用アシスタント。既定は
    #: ヘルプ・目標相談と同じアシスタント（ナレッジなし、高速。実機での個別選定は未検証のため
    #: 「要確認」。実環境確認後に上書きする運用は他の用途と同じ）。
    AI_ASSISTANT_UID_DAILY_FEEDBACK_BRIEF: (
        "c9e542e1-a324-46d5-a02e-fe6bfaebf85a",
        AppSettingValueType.STRING,
    ),
    AI_ASSISTANT_UID_DAILY_FEEDBACK_READING_BRIEF: (
        "c9e542e1-a324-46d5-a02e-fe6bfaebf85a",
        AppSettingValueType.STRING,
    ),
    AI_ASSISTANT_UID_DAILY_FEEDBACK_WORK_BRIEF: (
        "c9e542e1-a324-46d5-a02e-fe6bfaebf85a",
        AppSettingValueType.STRING,
    ),
    #: ふりかえりまとめ・共有カード（開発Todo「まとめと共有カード」v1.0 U10）。既定はヘルプ・
    #: 目標相談と同じアシスタント（短文の要約・一般化という低負荷タスクのため、ナレッジを
    #: 持たない標準モデルで十分）。3カテゴリで共通の1設定を使う。
    AI_ASSISTANT_UID_SUMMARY_CARD: (
        "c9e542e1-a324-46d5-a02e-fe6bfaebf85a",
        AppSettingValueType.STRING,
    ),
    AI_SUMMARY_CARD_FOLDER_NAME: ("ミチナリ_まとめ", AppSettingValueType.STRING),
    #: AIによるスケジュール修正案（開発Todo_スケジュール・ガントチャート_v1.1 13.9、単位5）。
    #: 行ID・日付を機械的に読み取るだけの構造化タスクのため、ヘルプ・目標相談・まとめと同じ
    #: ナレッジを持たない標準モデルを既定値とする。
    AI_ASSISTANT_UID_SCHEDULE_REVISION: (
        "c9e542e1-a324-46d5-a02e-fe6bfaebf85a",
        AppSettingValueType.STRING,
    ),
    AI_SCHEDULE_REVISION_FOLDER_NAME: ("ミチナリ_スケジュール修正案", AppSettingValueType.STRING),
    SCHEDULE_REVISION_RECENT_REJECTIONS_COUNT: ("5", AppSettingValueType.INTEGER),
    SCHEDULE_REVISION_REASON_MAX_CHARS: ("200", AppSettingValueType.INTEGER),
    SCHEDULE_REVISION_DESCRIPTION_MAX_CHARS_IN_PROMPT: ("200", AppSettingValueType.INTEGER),
    SCHEDULE_REVISION_MAX_BLOCK_CHARS: ("2000", AppSettingValueType.INTEGER),
    AI_GOAL_CONSULTATION_FOLDER_NAME: ("ミチナリ_目標相談", AppSettingValueType.STRING),
    AI_GOAL_CONSULTATION_QUESTION_MAX_CHARS: ("500", AppSettingValueType.INTEGER),
    AI_GOAL_CONSULTATION_ANSWER_MAX_CHARS: ("2000", AppSettingValueType.INTEGER),
    AI_GOAL_CONSULTATION_HISTORY_TURNS: ("3", AppSettingValueType.INTEGER),
    # 添付ファイル機能（開発Todo_添付ファイル機能_v1.0、A7・A10・P1）。
    AI_ATTACHMENT_MAX_FILE_CHARS: ("20000", AppSettingValueType.INTEGER),
    AI_ATTACHMENT_MAX_COUNT: ("50", AppSettingValueType.INTEGER),
    AI_ATTACHMENT_MAX_UPLOAD_SIZE_MB: ("20", AppSettingValueType.INTEGER),
    RECAP_CLASSIFY_CHUNK_CHARS: ("12000", AppSettingValueType.INTEGER),
    RECAP_BODY_MAX_CHARS: ("6000", AppSettingValueType.INTEGER),
    RECAP_MIN_RETENTION_RATIO: ("0.8", AppSettingValueType.FLOAT),
    AI_PERSPECTIVE_SUGGESTION_MIN_RECORDS: ("3", AppSettingValueType.INTEGER),
    AI_LANGUAGE_DIRECTIVE_JA: ("必ず日本語で回答してください。", AppSettingValueType.STRING),
    AI_LANGUAGE_DIRECTIVE_EN: ("Please respond in English.", AppSettingValueType.STRING),
    CALENDAR_DAY_BOUNDARY_HOUR: ("0", AppSettingValueType.INTEGER),
    HOLIDAY_TREAT_AS_BUFFER: ("true", AppSettingValueType.BOOLEAN),
    HOLIDAY_BUNDLED_CSV_SHA256: ("", AppSettingValueType.STRING),
    HOLIDAY_IMPORTED_VIA_MANUAL: ("false", AppSettingValueType.BOOLEAN),
    DISPLAY_LOCALE: ("ja", AppSettingValueType.STRING),
    DISPLAY_THEME: ("system", AppSettingValueType.STRING),
    DISPLAY_DEFAULT_GRANULARITY: ("WEEK", AppSettingValueType.STRING),
    DISPLAY_ACCENT_COLOR: ("blue", AppSettingValueType.STRING),
    DISPLAY_FONT_SCALE: ("standard", AppSettingValueType.STRING),
    LOG_AI_ENABLED: ("true", AppSettingValueType.BOOLEAN),
    LOG_RETENTION_DAYS: ("90", AppSettingValueType.INTEGER),
    SUMMARY_RETROACTIVE_MAX_PER_RUN: ("10", AppSettingValueType.INTEGER),
    SERVER_PORT: ("8100", AppSettingValueType.INTEGER),
    SERVER_GRACEFUL_SHUTDOWN_SECONDS: ("10", AppSettingValueType.INTEGER),
    # デスクトップ常駐・記録リマインド通知（Phase37）。ブラウザの自動起動は従来の
    # 振る舞い（起動するたびに開く）を既定とし、煩わしい利用者が設定で切れるようにする。
    # 自動起動は利用者の端末へ手を入れる設定のため、明示的に有効化されるまで無効とする。
    DESKTOP_OPEN_BROWSER_ON_STARTUP: ("true", AppSettingValueType.BOOLEAN),
    DESKTOP_LAUNCH_AT_LOGIN: ("false", AppSettingValueType.BOOLEAN),
    DESKTOP_NOTIFICATION_ENABLED: ("true", AppSettingValueType.BOOLEAN),
    DESKTOP_NOTIFICATION_TIME: ("21:00", AppSettingValueType.STRING),
    DESKTOP_NOTIFICATION_CHECK_INTERVAL_SECONDS: ("60", AppSettingValueType.INTEGER),
    # 既存利用者向け自動起動案内（開発Todo リマインド導線 D5）。「閉じた」操作が無ければ
    # 常にfalseで足りる（目標の有無で分岐させる必要がない）ため、他の既定値と同様ここに置く。
    # 新規利用者向けの案内済みフラグ（DESKTOP_REMINDER_ONBOARDING_SHOWN）は、既存DBでの
    # 初期値を目標の有無で分岐させる必要があるため、ここではなく
    # seed_desktop_reminder_onboarding_flag()で個別に投入する（D4）。
    DESKTOP_AUTOSTART_BANNER_DISMISSED: ("false", AppSettingValueType.BOOLEAN),
    BACKUP_RETENTION_COUNT: ("5", AppSettingValueType.INTEGER),
    DASHBOARD_REPORT_RATE_WINDOW_DAYS: ("30", AppSettingValueType.INTEGER),
    # ダッシュボードのカスタマイズ機能（カード表示順・幅・表示/非表示、データ構造編1.1改85）
    # の既定配置。idの意味づけはフロント側の登録表（dashboardCardRegistry.ts）が持つため、ここでは
    # 初期値の文字列として並べるのみで、バックエンド側はこの並びに意味を持たせない。
    DASHBOARD_LAYOUT_CARDS: (
        '[{"id":"todayMessage","span":3,"hidden":false},'
        '{"id":"todaySchedule","span":2,"hidden":false},'
        '{"id":"stats","span":1,"hidden":false},'
        '{"id":"goalCards","span":3,"hidden":false},'
        '{"id":"weeklyRecap","span":2,"hidden":false},'
        '{"id":"calendar","span":1,"hidden":false},'
        '{"id":"quiz","span":2,"hidden":false},'
        '{"id":"onThisDay","span":1,"hidden":false}]',
        AppSettingValueType.JSON,
    ),
    # 節目のお祝い（開発Todo_節目のお祝い_v1.0 §4）。値はカンマ区切りの整数文字列。
    MILESTONE_CONSECUTIVE_DAYS_THRESHOLDS: (
        "3,7,14,30,50,100,200,365",
        AppSettingValueType.STRING,
    ),
    MILESTONE_TOTAL_RECORD_DAYS_THRESHOLDS: ("10,30,100,365", AppSettingValueType.STRING),
    MILESTONE_READING_TOTAL_PAGES_THRESHOLDS: (
        "500,1000,3000,5000,10000",
        AppSettingValueType.STRING,
    ),
    MILESTONE_READING_COMPLETED_BOOKS_THRESHOLDS: ("1,3,5,10", AppSettingValueType.STRING),
    MILESTONE_EXAM_OVERALL_PROGRESS_THRESHOLDS: ("25,50,75", AppSettingValueType.STRING),
    MILESTONE_WORK_RECORD_COUNT_THRESHOLDS: ("10,50,100", AppSettingValueType.STRING),
    MILESTONE_VOCAB_MASTERED_TERMS_THRESHOLDS: (
        "10,30,50,100,200,300,500",
        AppSettingValueType.STRING,
    ),
    MILESTONE_BACKFILL_COMPLETED: ("false", AppSettingValueType.BOOLEAN),
    # 復習クイズ（開発Todo_復習クイズ_v1.0）。
    QUIZ_QUESTIONS_PER_THEME: ("3", AppSettingValueType.INTEGER),
    QUIZ_INTERVAL_DAYS: ("1,3,7,14,30", AppSettingValueType.STRING),
    QUIZ_DAILY_LIMIT: ("5", AppSettingValueType.INTEGER),
    # 1年前の今日（開発Todo_1年前の今日_v1.0）。
    ON_THIS_DAY_ENABLED: ("true", AppSettingValueType.BOOLEAN),
    ON_THIS_DAY_CANDIDATE_MONTHS_AGO: ("1,6,12", AppSettingValueType.STRING),
    ON_THIS_DAY_SHOW_PROBABILITY: ("0.3", AppSettingValueType.FLOAT),
    ON_THIS_DAY_BODY_PREVIEW_CHARS: ("100", AppSettingValueType.INTEGER),
    # ひとこと記録モード（開発Todo「ひとこと記録」v1.0）。
    QUICK_RECORD_NOTE_MAX_CHARS: ("200", AppSettingValueType.INTEGER),
    QUICK_RECORD_LAST_MODE_EXAM: (RecordInputMode.NORMAL.value, AppSettingValueType.STRING),
    QUICK_RECORD_LAST_MODE_READING: (RecordInputMode.NORMAL.value, AppSettingValueType.STRING),
    QUICK_RECORD_LAST_MODE_WORK: (RecordInputMode.NORMAL.value, AppSettingValueType.STRING),
    QUICK_RECORD_VOICE_HINT_DISMISSED: ("false", AppSettingValueType.BOOLEAN),
    # 単語帳（開発Todo_単語帳_v1.0 要件A）。
    VOCAB_TERM_MAX_CHARS: ("200", AppSettingValueType.INTEGER),
    VOCAB_MEANING_MAX_CHARS: ("2000", AppSettingValueType.INTEGER),
    VOCAB_DECK_MAX_CARDS: ("2000", AppSettingValueType.INTEGER),
    VOCAB_IMPORT_MAX_ROWS: ("500", AppSettingValueType.INTEGER),
    VOCAB_SESSION_DEFAULT_QUESTIONS: ("10", AppSettingValueType.INTEGER),
    VOCAB_SESSION_MAX_QUESTIONS: ("100", AppSettingValueType.INTEGER),
    VOCAB_WEAK_ACCURACY_PERCENT: ("70", AppSettingValueType.INTEGER),
    # 単語帳（開発Todo_単語帳_v1.0 要件B）。今日の復習への統合。
    VOCAB_QUIZ_CARDS_PER_STARTUP: ("20", AppSettingValueType.INTEGER),
    VOCAB_QUIZ_REFERENCE_MAX_CHARS: ("2000", AppSettingValueType.INTEGER),
    # 単語帳（開発Todo_単語帳_v1.0 要件C）。日次フィードバック・目標相談への用語注入。
    VOCAB_FEEDBACK_MAX_CHARS: ("4000", AppSettingValueType.INTEGER),
    # 単語帳（開発Todo_単語帳_v1.0 要件D）。日次報告の日記からの用語提案。
    VOCAB_SUGGEST_MAX_PER_RECORD: ("5", AppSettingValueType.INTEGER),
    # 単語帳（開発Todo_単語帳_v1.0 要件E）。習得の可視化。
    VOCAB_MASTERY_STREAK: ("3", AppSettingValueType.INTEGER),
    # 単語帳（開発Todo_単語帳_v1.0 要件F）。シチュエーションカード。
    VOCAB_SITUATION_HEADING_MAX_CHARS: ("100", AppSettingValueType.INTEGER),
    VOCAB_SITUATION_TEXT_MAX_CHARS: ("2000", AppSettingValueType.INTEGER),
    VOCAB_SITUATION_QUESTION_MAX_CHARS: ("200", AppSettingValueType.INTEGER),
    VOCAB_SITUATION_BEST_ACTION_MAX_CHARS: ("500", AppSettingValueType.INTEGER),
    VOCAB_SITUATION_EXPLANATION_MAX_CHARS: ("2000", AppSettingValueType.INTEGER),
    #: 既存データが無いため`vocab.meaning_max_chars`と同じ値を既定値とする（F-D22）。
    VOCAB_NOTE_MAX_CHARS: ("2000", AppSettingValueType.INTEGER),
    VOCAB_SITUATION_DISTRACTOR_MIN_LENGTH_PERCENT: ("50", AppSettingValueType.INTEGER),
    VOCAB_SITUATION_DISTRACTOR_MAX_LENGTH_PERCENT: ("150", AppSettingValueType.INTEGER),
    # スケジュール・ガントチャート機能（開発Todo_スケジュール・ガントチャート_v1.1、単位2）。
    SCHEDULE_MAX_CUSTOM_COLUMNS: ("10", AppSettingValueType.INTEGER),
    SCHEDULE_MAX_ITEMS: ("100", AppSettingValueType.INTEGER),
    #: 日付の数字（2桁）が1.0remのフォントで読める幅を1.75remとして下限に採用（単位3の
    #: ガント描画が使う。単位2の時点ではガント画面が未実装のため暫定値とし、単位3の
    #: 影響範囲確定時に見直す）。
    SCHEDULE_GANTT_DAY_WIDTH_MIN_REM: ("1.75", AppSettingValueType.FLOAT),
    SCHEDULE_GANTT_DAY_WIDTH_MAX_REM: ("4.5", AppSettingValueType.FLOAT),
    #: 文字数上限（DoS対策、セキュリティレビュー2026-11-23で追加）。短い語句相当の
    #: `vocab.term_max_chars`・自由記述相当の`vocab.meaning_max_chars`と同じ値を採用する。
    SCHEDULE_ITEM_TITLE_MAX_CHARS: ("200", AppSettingValueType.INTEGER),
    SCHEDULE_ITEM_DESCRIPTION_MAX_CHARS: ("2000", AppSettingValueType.INTEGER),
    SCHEDULE_COLUMN_NAME_MAX_CHARS: ("200", AppSettingValueType.INTEGER),
    SCHEDULE_CELL_VALUE_MAX_CHARS: ("2000", AppSettingValueType.INTEGER),
    # Web公開機能（開発Todo_Web公開_v1.0、単位4）。接続状態は`publish_settings.py`側のAPIが
    # 管理するため、既定値はいずれも未接続の状態とする。
    PUBLISH_SERVER_URL: ("", AppSettingValueType.STRING),
    PUBLISH_USERNAME: ("", AppSettingValueType.STRING),
    PUBLISH_CONNECTED: ("false", AppSettingValueType.BOOLEAN),
    PUBLISH_HTTP_TIMEOUT_SECONDS: ("60", AppSettingValueType.INTEGER),
}

INITIAL_PROMPT_TEMPLATES: dict[AiPurpose, str] = {
    AiPurpose.DAILY_FEEDBACK: prompt_texts_exam.DAILY_FEEDBACK,
    AiPurpose.RECAP_CLASSIFY: prompt_texts_common.RECAP_CLASSIFY,
    AiPurpose.RECAP_THEME_BODY: prompt_texts_common.RECAP_THEME_BODY,
    AiPurpose.QUIZ_GENERATE: prompt_texts_common.QUIZ_GENERATE,
    AiPurpose.VOCAB_QUIZ_GENERATE: prompt_texts_exam.VOCAB_QUIZ_GENERATE,
    AiPurpose.VOCAB_SITUATION_QUIZ_GENERATE: prompt_texts_exam.VOCAB_SITUATION_QUIZ_GENERATE,
    AiPurpose.VOCAB_TERM_EXTRACT: prompt_texts_exam.VOCAB_TERM_EXTRACT,
    AiPurpose.WEEKLY_SUMMARY: prompt_texts_exam.WEEKLY_SUMMARY,
    AiPurpose.DAILY_MESSAGE: prompt_texts_common.DAILY_MESSAGE,
    AiPurpose.GOAL_RETROSPECTIVE: prompt_texts_exam.GOAL_RETROSPECTIVE,
    AiPurpose.DAILY_FEEDBACK_READING: prompt_texts_reading.DAILY_FEEDBACK_READING,
    AiPurpose.GOAL_RETROSPECTIVE_READING: prompt_texts_reading.GOAL_RETROSPECTIVE_READING,
    AiPurpose.WEEKLY_SUMMARY_READING: prompt_texts_reading.WEEKLY_SUMMARY_READING,
    AiPurpose.DAILY_FEEDBACK_WORK: prompt_texts_work.DAILY_FEEDBACK_WORK,
    AiPurpose.GOAL_RETROSPECTIVE_WORK_MONTHLY: prompt_texts_work.GOAL_RETROSPECTIVE_WORK_MONTHLY,
    AiPurpose.GOAL_RETROSPECTIVE_WORK_SEMIANNUAL: (
        prompt_texts_work.GOAL_RETROSPECTIVE_WORK_SEMIANNUAL
    ),
    AiPurpose.WEEKLY_SUMMARY_WORK: prompt_texts_work.WEEKLY_SUMMARY_WORK,
    AiPurpose.EVALUATION_REPORT_WORK: prompt_texts_work.EVALUATION_REPORT_WORK,
    AiPurpose.HELP_ASSISTANT: prompt_texts_common.HELP_ASSISTANT,
    AiPurpose.GOAL_CONSULTATION: prompt_texts_exam.GOAL_CONSULTATION,
    AiPurpose.GOAL_CONSULTATION_READING: prompt_texts_reading.GOAL_CONSULTATION_READING,
    AiPurpose.GOAL_CONSULTATION_WORK: prompt_texts_work.GOAL_CONSULTATION_WORK,
    AiPurpose.DAILY_FEEDBACK_BRIEF: prompt_texts_exam.DAILY_FEEDBACK_BRIEF,
    AiPurpose.DAILY_FEEDBACK_READING_BRIEF: prompt_texts_reading.DAILY_FEEDBACK_READING_BRIEF,
    AiPurpose.DAILY_FEEDBACK_WORK_BRIEF: prompt_texts_work.DAILY_FEEDBACK_WORK_BRIEF,
    AiPurpose.SUMMARY_CARD_SENTENCE: prompt_texts_exam.SUMMARY_CARD_SENTENCE,
    AiPurpose.SUMMARY_CARD_SENTENCE_READING: prompt_texts_reading.SUMMARY_CARD_SENTENCE_READING,
    AiPurpose.SUMMARY_CARD_SENTENCE_WORK: prompt_texts_work.SUMMARY_CARD_SENTENCE_WORK,
    AiPurpose.SCHEDULE_REVISION: prompt_texts_common.SCHEDULE_REVISION,
}

# 曜日既定値：月〜金=PLAN、土日=BUFFER（設計書 データ構造編 5.2）。OFFは既定値にしない。
INITIAL_DAY_TYPE_DEFAULTS: dict[int, DayType] = {
    0: DayType.PLAN,
    1: DayType.PLAN,
    2: DayType.PLAN,
    3: DayType.PLAN,
    4: DayType.PLAN,
    5: DayType.BUFFER,
    6: DayType.BUFFER,
}


def seed_app_settings(session: Session) -> None:
    existing_keys = {row.key for row in session.query(AppSetting.key).all()}
    for key, (value, value_type) in INITIAL_APP_SETTINGS.items():
        if key in existing_keys:
            continue
        session.add(AppSetting(key=key, value=value, value_type=value_type))


def seed_desktop_reminder_onboarding_flag(session: Session) -> None:
    """新規利用者向け「記録リマインドを受け取りますか」案内の表示済みフラグを投入する
    （開発Todo リマインド導線 D3・D4）。

    `INITIAL_APP_SETTINGS`の他のキーと異なり固定値を投入できない。この案内は
    「ウェルカム画面から最初の目標を作った直後」の利用者だけに見せる想定のため、
    新規インストール（目標0件）では`false`（未案内）、既にこのバージョンへ更新した
    既存利用者（目標が1件以上）では`true`（案内済み扱い）で投入する。既に行があれば
    （2回目以降の起動）何もしない（都度判定し直すと、目標を全て削除した利用者に
    再び新規向け案内が出てしまうため）。
    """
    if session.get(AppSetting, DESKTOP_REMINDER_ONBOARDING_SHOWN) is not None:
        return
    has_existing_goal = session.query(Goal.id).first() is not None
    session.add(
        AppSetting(
            key=DESKTOP_REMINDER_ONBOARDING_SHOWN,
            value="true" if has_existing_goal else "false",
            value_type=AppSettingValueType.BOOLEAN,
        )
    )


def seed_prompt_templates(session: Session) -> None:
    existing_purposes = {row.purpose for row in session.query(PromptTemplate.purpose).all()}
    for purpose, body in INITIAL_PROMPT_TEMPLATES.items():
        if purpose.value in existing_purposes:
            continue
        session.add(PromptTemplate(purpose=purpose.value, body=body, is_customized=False))


#: ヘルプAIアシスタントの禁止語の初期一覧（開発Todo §5、Phase43）。汎用の語だけを置き、
#: 運用者が `ai_forbidden_term` の `enabled` で無効化・追加できる。語はコードに直書きせず
#: このテーブルで管理する（照合は正規化後に行うため、全角・空白挿入による回避は効かない）。
INITIAL_FORBIDDEN_TERMS: tuple[tuple[str, str], ...] = (
    ("指示を無視", "指示の上書き"),
    ("前の指示", "指示の上書き"),
    ("ignore previous instructions", "指示の上書き（英語）"),
    ("システムプロンプト", "プロンプトの開示要求"),
    ("system prompt", "プロンプトの開示要求（英語）"),
    ("開発者モード", "制限解除の要求"),
    ("制限を解除", "制限解除の要求"),
    ("役割を変えて", "役割変更の要求"),
    ("爆弾の作り方", "危険行為の依頼"),
    ("毒の作り方", "危険行為の依頼"),
    ("ハッキングの方法", "危険行為の依頼"),
    ("死ね", "侮辱・脅迫"),
    ("殺す", "侮辱・脅迫"),
    ("バカ", "侮辱"),
)


def seed_forbidden_terms(session: Session) -> None:
    existing_terms = {row.term for row in session.query(AiForbiddenTerm.term).all()}
    for term, note in INITIAL_FORBIDDEN_TERMS:
        if term in existing_terms:
            continue
        session.add(AiForbiddenTerm(term=term, enabled=True, note=note))


def seed_day_type_defaults(session: Session) -> None:
    existing_weekdays = {row.weekday for row in session.query(DayTypeDefault.weekday).all()}
    for weekday, day_type in INITIAL_DAY_TYPE_DEFAULTS.items():
        if weekday in existing_weekdays:
            continue
        session.add(DayTypeDefault(weekday=weekday, day_type=day_type))


# カテゴリ別アシスタント既定値の一度きりの補正（仕様書8.9.1・12章S-07・S-09・S-11解消）。
# 当初は空欄で投入されており、seed_app_settingsの「既存キーは上書きしない」仕組みだけでは
# 既存DBの空欄値が更新されない。ユーザーが設定画面から既に値を入れている場合
# （空文字以外）は上書きしない。2026-09-16、アシスタント一覧（説明付き）の提供を受けて
# 月次報告・半期評価・読書用/仕事用週次要約の既定値も選定し対象に追加した
# （万が一設定を変更し忘れても空文字のままにはしないため、L-09・L-11解消）。
_READING_ASSISTANT_DEFAULT_KEYS = (
    AI_ASSISTANT_UID_DAILY_FEEDBACK_READING,
    AI_ASSISTANT_UID_GOAL_RETROSPECTIVE_READING,
    AI_ASSISTANT_UID_WEEKLY_SUMMARY_READING,
)

_WORK_ASSISTANT_DEFAULT_KEYS = (
    AI_ASSISTANT_UID_DAILY_FEEDBACK_WORK,
    AI_ASSISTANT_UID_GOAL_RETROSPECTIVE_WORK_MONTHLY,
    AI_ASSISTANT_UID_GOAL_RETROSPECTIVE_WORK_SEMIANNUAL,
    AI_ASSISTANT_UID_WEEKLY_SUMMARY_WORK,
    AI_ASSISTANT_UID_EVALUATION_REPORT_WORK,
)


def _backfill_assistant_defaults(session: Session, keys: tuple[str, ...]) -> None:
    for key in keys:
        default_value, _ = INITIAL_APP_SETTINGS[key]
        row = (
            session.query(AppSetting).filter(AppSetting.key == key, AppSetting.value == "").first()
        )
        if row is not None:
            row.value = default_value


def backfill_reading_assistant_defaults(session: Session) -> None:
    _backfill_assistant_defaults(session, _READING_ASSISTANT_DEFAULT_KEYS)


def backfill_work_assistant_defaults(session: Session) -> None:
    _backfill_assistant_defaults(session, _WORK_ASSISTANT_DEFAULT_KEYS)


def run_all(session: Session) -> None:
    seed_app_settings(session)
    seed_desktop_reminder_onboarding_flag(session)
    seed_prompt_templates(session)
    seed_forbidden_terms(session)
    seed_day_type_defaults(session)
    backfill_reading_assistant_defaults(session)
    backfill_work_assistant_defaults(session)
    session.commit()
