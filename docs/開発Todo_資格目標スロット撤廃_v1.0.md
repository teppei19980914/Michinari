# 開発Todo：資格目標のリソース配分・スロット撤廃

本書は、資格試験（EXAM）目標を学習リソース（時間スロット）の配分対象から外し、日次報告の投下時間入力を教材ごとの合計分数の直接入力（単一欄）へ簡素化する作業の記録である。作業は`dev/2026-12-13`で開始し、`f3adc25`（PR #175マージ直後の`main`）を起点とする。

## 0. 決定事項

### 0.1 変更の理由

資格試験の日次報告では、目標が配分している時間スロットごとに投下時間を入力する運用（1.1改7で導入）が実質行われず、スロットという概念自体が形骸化していた。配分どおりに時間を区切って学習する利用実態が無いため、教材ごとの合計分数を1つの欄へ直接入力する方式へ戻す（1.1改7の反対方向の変更）。

### 0.2 実装上の判断

| # | 決定 | 理由 |
| --- | --- | --- |
| D1 | 対象は資格試験（EXAM）のみ。読書目標のリソース配分・スロット運用（`reading_log_slot_time`、R-64）は変更しない | 読書は実際にスロット単位の運用が行われている。仕事（WORK）は元々リソース配分の対象外（R-74）であり無関係 |
| D2 | `study_log_slot_time`テーブルを撤廃し、`study_log.minutes_spent`を教材ごとの直接入力に変更する（マイグレーション`bb1557fb1c78_remove_exam_slot_allocation`、`DATA_SCHEMA_VERSION` 1.11→1.12） | スロット別内訳を保持する意味が無くなったため、テーブルごと削除する。合計値の列（`minutes_spent`）自体はそのまま使い回せる |
| D3 | `allocation_service._UNSUPPORTED_CATEGORIES`に`EXAM`を追加し、`WORK`と同列で配分計算・検証から除外する | 既存の「対象外カテゴリをタプルで除外する」仕組み（WORK向け）をそのまま再利用できる（CLAUDE.md DRYの原則） |
| D4 | 必要速度・完了予測日（`speed_service.py`）は、スロット予定の積み上げ（9章旧版）から、直近14日間（`REQUIRED_SPEED_LOOKBACK_DAYS`）の実績平均投下時間（OFF日を分子・分母から除外）×残りPLAN日数×負荷係数の簡略算出へ置き換える | スロット予定が無くなったため、必要速度の算出根拠を「配分という予定」から「直近の実績という事実」へ切り替える。実効速度（8章、周回別の実績量÷実績時間）とは独立した別の値として扱う |
| D5 | 教材の必要連続時間・必要環境を満たすスロットの検証（`GET /materials/{id}/slot-check`、`SlotCheckRead`）を撤廃する。教材の必要連続時間・必要環境（`required_block_minutes`・`required_environment`）自体は表示・エクスポート用の属性として残す | スロット配分が無くなったため、スロットとの整合検証という前提そのものが成立しなくなった。属性自体は教材の性質を表す情報として引き続き有用なため残す |
| D6 | 資格試験目標作成ウィザードの「学習時間を設定する」ステップ（`Step4TimeSlots.tsx`、スロット自動生成・全時間配分）を削除し、全4ステップに短縮する（`TOTAL_STEPS = 4`） | リソース配分撤廃に伴い、ウィザード内でスロットを作る・配分する操作自体が不要になった |
| D7 | 目標詳細画面（`GoalDetailPage.tsx`）の`EXAM_TABS`から`resourceAllocation`タブを削除する（`READING_TABS`には残す） | D1と同じ理由。読書は`goal.category === 'READING'`の条件分岐で既にタブ描画を絞り込んでいたため、EXAM側の配列からキーを外すだけで対応できる |
| D8 | 目標の状態遷移（`goal_service_lifecycle.py`の`activate_goal`・`resume_goal`）から、EXAM向けの`_validate_allocation_capacity`呼び出しを削除する（READINGのみ呼ぶ） | リソース容量検証はスロット配分が前提の処理であり、EXAMが配分を持たなくなったため呼び出す意味が無い |

## 1. 影響範囲

### 1.1 バックエンド（変更する箇所）

| 領域 | 対象 | 変更の種類 |
| --- | --- | --- |
| マイグレーション | `backend/alembic/versions/bb1557fb1c78_remove_exam_slot_allocation.py`（新規） | `study_log_slot_time`テーブルの削除 |
| モデル | `app/models/record.py`・`app/models/__init__.py` | `StudyLogSlotTime`モデルの削除 |
| スキーマ | `app/schemas/material.py`・`app/schemas/record.py` | `SlotCheckRead`等スロット関連スキーマの削除、`study_logs`入力の単純化 |
| API | `app/api/materials.py`・`app/api/records.py`・`app/api/dashboard.py`・`app/api/analytics.py`・`app/api/errors.py` | `GET /materials/{id}/slot-check`の削除、日次報告エンドポイントの入力簡素化、関連エラーコードの削除 |
| サービス | `app/services/record_service_exam.py`・`app/services/record_service_common.py`・`app/services/allocation_service.py`・`app/services/goal_service_lifecycle.py`・`app/services/material_service.py`・`app/services/speed_service.py`・`app/services/ai_context_exam.py`・`app/services/daily_feedback_service.py`・`app/services/roadmap_service.py`・`app/services/export_service_exam.py`・`app/services/slot_service.py`・`app/services/duration.py`・`app/services/backup_service.py`・`app/services/exceptions.py` | 直接入力への対応、必要速度・完了予測日ロジックの置き換え（9〜10章）、EXAM向け配分検証の削除、`DATA_SCHEMA_VERSION`更新 |
| その他 | `app/ai/prompt_builder.py`・`app/constants/domain.py`・`app/init/prompt_texts_exam.py`・`app/content/help_content.json` | プロンプト組み立て・定数（`REQUIRED_SPEED_LOOKBACK_DAYS`等）・ヘルプ本文の追従 |
| テスト | `backend/tests/`配下、上記変更に対応する全テストファイル（`test_speed_service.py`・`test_record_service_exam.py`・`test_allocation_service.py`・`test_goal_state_transitions.py`等） | 既存テストの更新・新規テスト追加 |

### 1.2 フロントエンド（変更する箇所）

| 領域 | 対象 | 変更の種類 |
| --- | --- | --- |
| 日次報告 | `src/features/record/StudyLogCard.tsx`・`StudyLogFields.tsx`・`studyLogForm.ts`・`ProgressLogSections.tsx`・`ExamReportSection.tsx` | スロット別入力欄（`SlotMinutesFields.tsx`・`slotMinutesForm.ts`、EXAM向け）を削除し、単一`minutes`欄へ置き換え |
| 画面 | `src/pages/DailyReportPage.tsx`・`DailyReportViewPage.tsx`・`ProgressOnlyPage.tsx`・`GoalDetailPage.tsx`・`ExamGoalWizardPage.tsx` | 入力欄の簡素化、`resourceAllocation`タブのEXAM除外（D7）、ウィザードのステップ削除（D6） |
| ウィザード | `src/features/goal/examWizard/`（`Step4TimeSlots.tsx`・`simpleTimeSlots.ts`削除、`useExamGoalWizard.ts`・`examWizardSubmit.ts`更新） | 「学習時間を設定する」ステップの削除 |
| 文言・型 | `src/locales/ja.json`・`en.json`、`src/types/api.d.ts`（再生成） | 関連文言の削除・改訂、API型の再生成 |
| その他 | `src/features/goal/MaterialCard.tsx`・`MaterialsTab.test.tsx`・`src/features/help/helpContent.ts`・`src/constants/queryKeys.ts` | 表示の追従 |
| テスト | 上記ファイルに対応する`*.test.tsx`・`*.test.ts` | 既存テストの更新・新規テスト追加 |

### 1.3 ドキュメント（変更する箇所）

| 文書 | 変更 |
| --- | --- |
| `docs/要件定義書_ミチナリ_v1.1.md` | R-07・R-10・R-11・R-14・R-64・R-84〜R-87の改訂、改訂履歴1.1（改65） |
| `docs/仕様書_ミチナリ_v1.1/`（03・04・06画面仕様・07状態遷移・09警告通知・13UI状態表示） | GOL-08・GOL-11（廃止）、SC-01・SC-03・SC-06・SC-07・SC-11の入力欄・タブ構成改訂、NT-03（廃止）・NT-04の対象明記、7.1の状態遷移条件改訂 |
| `docs/設計書_データ構造編_ミチナリ_v1.1/05_テーブル定義/`・`06_API設計.md` | `study_log_slot_time`の削除、`goal_slot_allocation`の対象カテゴリ明記、slot-checkエンドポイントの削除 |
| `docs/設計書_ロジック・プロンプト編_ミチナリ_v1.1/08_実効速度の算出.md`・`09_必要速度の算出.md`・`10_完了予測日の算出.md` | 8章は入力方式変更の注記、9・10章は算出方式の全面改訂 |
| `docs/実装フェーズ分割計画書_ミチナリ_v1.1/02_フェーズ一覧.md`・`03_各フェーズの詳細/Phase55.md` | Phase55の追加 |

### 1.4 確認だけする箇所（変更不要と確認済み）

| 項目 | 状況 |
| --- | --- |
| `app/models/record.py`の`ReadingLogSlotTime`・読書目標の配分検証（`allocation_service`） | 読書目標は引き続きリソース配分の対象（D1）のため変更不要 |
| `app/services/record_service_reading.py`・`record_service_work.py` | 資格試験固有の変更のため無関係 |
| Material.`required_block_minutes`・`required_environment` | スロット整合検証（slot-check）は削除するが、属性自体は表示・エクスポート用として存続（D5） |

## 2. 完了時点の検証結果（2026-12-17）

- バックエンド：`pytest`全件合格、カバレッジ100%（文・分岐とも欠落0）、`ruff check .` 0件。
- フロントエンド：`npm run test`全291ファイル合格、カバレッジ100%（Statements/Branches/Functions/Lines）、`oxlint` 0件、`npx tsc -b` 0件。
- 読書目標のリソース配分・スロット機能（`reading_log_slot_time`等）のテストに回帰が無いことを確認済み。

## 3. 作業Todo

凡例：`[x]` 完了（本書は実装・テストが完了した後に作成した記録のため、全項目完了済み）。

- [x] マイグレーション`bb1557fb1c78`で`study_log_slot_time`を削除し、`DATA_SCHEMA_VERSION`を1.12へ
- [x] `study_log.minutes_spent`を教材ごとの直接入力に変更（サービス層・API層・スキーマ）
- [x] `allocation_service`の対象カテゴリからEXAMを除外
- [x] 目標の状態遷移（`activate_goal`・`resume_goal`）からEXAM向け配分容量検証を削除
- [x] 必要速度・完了予測日（`speed_service.py`、9〜10章）をスロット予定ベースから直近実績ベースの簡略算出へ置き換え
- [x] スロット充足検証（`GET /materials/{id}/slot-check`）の削除
- [x] フロントエンドの日次報告入力欄（`StudyLogCard.tsx`等）をスロット別入力から単一欄へ簡素化
- [x] 資格試験目標作成ウィザードの「学習時間を設定する」ステップを削除
- [x] 目標詳細画面の`EXAM_TABS`から「リソース配分」タブを削除
- [x] ロケール（`ja.json`・`en.json`）・ヘルプ本文（`help_content.json`）の改訂
- [x] バックエンド・フロントエンドの既存テスト更新、カバレッジ100%の維持
- [x] 関連ドキュメント（要件定義書・仕様書・設計書・実装フェーズ分割計画書）の改訂（本書を含む）

## 4. 処理フロー（必要速度・完了予測日、変更後）

```
1. 直近14日間（today を含まない）の実績から、教材ごとの1日あたり平均投下時間を算出する
   （OFF日は分子・分母から除外。設計書ロジック・プロンプト編9.1）
2. 必要速度 = 残量 / (1日あたり平均投下時間 × 締切までのPLAN日数の負荷係数込み積み上げ)
   （9.2）
3. 完了予測日は、実効速度（8章、周回別の実績量÷実績時間）から求めた必要時間を、
   1日あたり平均投下時間×負荷係数で日ごとに積み上げ、必要時間に達した日とする
   （10章。実効速度と1日あたり平均投下時間は別々の値であり、前者は残り時間の見積もりに、
   後者はその時間を埋める日数の計算に使う）
```

## 5. 検証の基準

### 5.1 観点別レビュー（コミット前チェック）

- DRY：`allocation_service._UNSUPPORTED_CATEGORIES`へのEXAM追加は既存のWORK除外の仕組みをそのまま再利用し、新規の分岐を増やしていないことを確認済み。
- ゼロハードコーディング：`REQUIRED_SPEED_LOOKBACK_DAYS`等の新規定数は`app/constants/domain.py`に集約し、文言はロケールファイルへ外部化済み。
- テストカバレッジ：バックエンド・フロントエンドとも100%（§2）。

### 5.2 影響範囲の横展開確認

要件定義書・仕様書・データ構造編・ロジック編の4文書、および実装フェーズ分割計画書に、本変更（EXAM向けリソース配分・スロット撤廃）を横展開済み（本書§1.3、詳細は各文書の該当差分を参照）。読書目標（category=READING）のリソース配分・スロット機能には影響が無いことを各文書で確認済み。
