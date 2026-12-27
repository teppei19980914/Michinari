### Phase 56：仕事目標「半期評価」タブの完全廃止

| 項目 | 内容 |
| --- | --- |
| 目的 | 仕事（WORK）目標の「半期評価」タブ（半期単位のAI評価レポート生成・編集・ダウンロード）が形骸化し、使われていなかったため、フロントエンド・バックエンドから完全に廃止する。「半期」の期間計算自体（3〜8月＝H1、9〜翌2月＝H2）は道のりマップ（25章）・節目のお祝い「半期を通して月次報告を継続した」（26章）が引き続き依存するため、`work_report_service.py`から純粋な期間計算のみを持つ新規モジュール`semiannual_period.py`へ分離して存続させる |
| 投入文書 | 要件定義書1.1（改67）（R-79廃止、R-80・R-81・R-82・R-83・R-96・R-126改訂）、仕様書1.1（改89）、設計書 データ構造編1.1（改86）、設計書 ロジック・プロンプト編1.1（改84）、CODING_RULES.md |
| 完了条件 | バックエンド・フロントエンドのテストが通り、カバレッジが例外処理を除き100%であること。道のりマップ・節目のお祝い（「半期を通して月次報告を継続した」）のテストが1件も壊れていないこと |
| 前提の確定 | `POST/GET/PATCH /goals/{id}/semiannual-review`の3エンドポイントを削除。`AiPurpose.GOAL_RETROSPECTIVE_WORK_SEMIANNUAL`・`ConversationScope.GOAL_RETROSPECTIVE_WORK_SEMIANNUAL`・`RetrospectivePeriodType.SEMI_ANNUAL`を削除。設定`ai.assistant_uid.goal_retrospective_work_semiannual`を削除。マイグレーション（`68928cb0614a_remove_work_semiannual_review`）で既存DBの`goal_retrospective`（`period_type=SEMI_ANNUAL`）・関連する`ai_conversation`／`ai_log`・該当する`prompt_template`／`app_setting`の行を物理削除（利用者確認済み、復元不可）。フロントエンドは`WorkReportTab.tsx`から`kind`プロパティを撤廃して月次報告専用に簡素化し、`workReportKind.ts`を削除、`GoalDetailPage.tsx`のタブ構成を6タブから5タブへ変更。`release_smoke.py`の既存データ損失検知ガード（`_INTENTIONALLY_DROPPED_TABLES`）へ、今回のマイグレーションで行数が意図的に減る4テーブル（`app_setting`・`prompt_template`・`goal_retrospective`・`ai_conversation`・`ai_log`）を追加 |
