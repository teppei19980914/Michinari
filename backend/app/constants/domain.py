"""app_setting テーブルに存在しないドメイン定数。

設計書 データ構造編 5.2 の初期投入キー一覧には含まれておらず、将来のチューニング対象として
未決事項に残されている値（ロジック・プロンプト編 21章）。設定画面から変更する対象ではないため
app_setting ではなくここに集約し、複数ファイルへの直書きを避ける。
"""

from app.constants.enums import AiPurpose

# 実効速度の算出に必要なサンプル数下限（ロジック・プロンプト編 8.2、未決事項 L-03）。
MIN_SPEED_SAMPLE_COUNT = 3

# 完了予測日の反復打ち切り日数（ロジック・プロンプト編 10.1）。
FORECAST_ITERATION_CAP_DAYS = 365

# 必要速度・完了予測日の簡略算出（9.3・10.1、2026-12のスロット配分撤廃に伴う変更）で、
# 「1日あたりの平均投下時間」を見積もる際の振り返り日数。1週間だと曜日の偏り（平日/休日）の
# 影響を受けやすいため2週間とする。
REQUIRED_SPEED_LOOKBACK_DAYS = 14

# 気分スタンプの段階数（開発Todo「ひとこと記録」v1.0 決定事項D1、5段階固定）。
# schemas/record.py（API層の範囲検証）とservices/record_service_common.py（サーバ側の
# 最終判定）の両方から参照するため、どちらにも依存しないここへ置く（CLAUDE.md DRYの原則）。
MOOD_MIN_VALUE = 1
MOOD_MAX_VALUE = 5

# 「AIが参照した情報」（非エンジニア向け、AI対話の送信内容を種別で示す機能）で用途ごとに
# 返すカテゴリ集合。プロンプトは常に全項目を埋め込む設計（データが無くても「まだ〜
# ありません」という文言が入る、app/ai/prompt_builder.py）ため、実際の値を都度見て動的に
# 判定するのではなく、用途固定のリストとする。フロントではロケールキー
# （frontend/src/locales/ja.json の dailyReport.chat.contextCategories.*）へ変換して
# 一覧表示する（ChatPanel.tsx、backend/tests/test_api_records.pyの
# test_every_context_category_has_a_frontend_messageが整合を横断チェックする）。
CONTEXT_CATEGORIES_BY_PURPOSE: dict[AiPurpose, list[str]] = {
    AiPurpose.DAILY_FEEDBACK: [
        "GOAL_INFO",
        "TODAY_RECORD",
        "WEEKLY_SUMMARY",
        "MATERIAL_PROGRESS",
        # 単語帳の参考用語（開発Todo_単語帳_v1.0 要件C）。単語帳はEXAM専用（要件A U1）の
        # ため、資格試験（DAILY_FEEDBACK/_BRIEF）にのみ追加する（READING/WORKには無い）。
        "VOCAB_GLOSSARY",
    ],
    AiPurpose.DAILY_FEEDBACK_READING: ["GOAL_INFO", "TODAY_RECORD", "WEEKLY_SUMMARY"],
    AiPurpose.DAILY_FEEDBACK_WORK: ["GOAL_INFO", "TODAY_RECORD", "WEEKLY_SUMMARY"],
    # ひとこと記録モード（開発Todo「ひとこと記録」v1.0）。コンテキスト構築処理は非BRIEF版と
    # 同じものを再利用するため、カテゴリ集合も同じ（17.2.1/17.6.1/17.8.1）。
    AiPurpose.DAILY_FEEDBACK_BRIEF: [
        "GOAL_INFO",
        "TODAY_RECORD",
        "WEEKLY_SUMMARY",
        "MATERIAL_PROGRESS",
        "VOCAB_GLOSSARY",
    ],
    AiPurpose.DAILY_FEEDBACK_READING_BRIEF: ["GOAL_INFO", "TODAY_RECORD", "WEEKLY_SUMMARY"],
    AiPurpose.DAILY_FEEDBACK_WORK_BRIEF: ["GOAL_INFO", "TODAY_RECORD", "WEEKLY_SUMMARY"],
}
