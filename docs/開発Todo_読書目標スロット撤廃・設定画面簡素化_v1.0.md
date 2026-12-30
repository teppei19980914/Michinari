# 開発Todo：読書目標のリソース配分・スロット撤廃 / 設定画面UI簡素化

本書は、読書（READING）目標を学習リソース（時間スロット）の配分対象から外し、日次報告の投下時間入力を書籍ごとの合計分数の直接入力（単一欄）へ簡素化する作業、および「学習環境の設定」（`/resources`）画面を廃止して設定画面（`/settings`）のアコーディオン区画へ統合する作業の記録である。作業は`dev/2026-12-30`で実施した。

## 0. 決定事項

### 0.1 変更の理由

資格試験（EXAM）は2026-12-17に同種のリソース配分・スロット運用を撤廃済み（`開発Todo_資格目標スロット撤廃_v1.0.md`）だったが、読書は当時「実際にスロット単位の運用が行われている」として対象外にしていた（同書D1）。その後、利用者から「スロットという概念は今後この道なりから削除したい」との方針が示され、読書についても同じ理由（配分どおりに時間を区切って学習する利用実態が無い）でスロット運用を撤廃し、書籍ごとの合計分数を直接入力する方式（EXAMと同じ方式）へ統一する。

これに伴い、スロット・配分の設定自体が不要になるため、「学習環境の設定」画面（`/resources`、スロット登録・配分状況）を全面的に廃止する。同画面が併せ持っていた日種別の既定設定（計画日／予備日）・1日の境界時刻・祝日の予備日扱いは、スロットと無関係な独立機能（`calendar_service.resolve_day_types`等の基盤）のため廃止せず、設定画面（`/settings`）へ移設する。

あわせて、利用者方針「UIは極力シンプルに」に基づき、設定画面の各区画をアコーディオン化して既定で折りたたみ、画面上部にあった別ページへの遷移リンク（学習環境の設定・システム情報・データ管理・Web公開設定）も専用ページ・専用ルートごと廃止し、すべて設定画面内の区画として統合した。

### 0.2 実装上の判断

| # | 決定 | 理由 |
| --- | --- | --- |
| D1 | 対象は読書（READING）のみ。資格試験（EXAM）は既に撤廃済み、仕事（WORK）は元々対象外（R-74） | 2026-12-17の資格試験撤廃と同じ方針を読書へも適用する |
| D2 | `resource_slot`・`resource_slot_weekday`・`goal_slot_allocation`・`reading_log_slot_time`の4テーブルを削除する（マイグレーション`3b598c8df0a6_remove_reading_resource_allocation`、`DATA_SCHEMA_VERSION` 1.12→1.13） | スロット・配分という概念自体を廃止するため、関連テーブルを丸ごと削除する。合計値（`reading_log.minutes_spent`）はそのまま使い回す |
| D3 | `allocation_service.py`・`slot_service.py`を削除する。`resource_service.py`は日種別の既定設定・1日の境界時刻・祝日の予備日扱いのみへ縮小する | スロット・配分のサービスは利用者が無くなったため丸ごと削除。日種別関連は`metrics_service`・`roadmap_service`・`notification_service`・`goal_service.resolve_today`が依存する独立機能のため存続 |
| D4 | 目標詳細画面（`GoalDetailPage.tsx`）の`READING_TABS`から`resourceAllocation`タブを削除する（EXAMは2026-12-17時点で既に削除済み） | D1と同じ理由。これにより全種別で「リソース配分」タブが無くなった |
| D5 | ダッシュボードの「本日利用可能な時間枠」表示（`available_slot_names`、`TodayScheduleItemsSection.tsx`の一部）を削除する | 配分対象のスロットが無くなったため、利用可能なスロット名の案内自体が意味を持たなくなった（利用者承認済み） |
| D6 | 「学習環境の設定」画面（`/resources`、`ResourceSettingsPage.tsx`）を廃止し、日種別の既定設定（`DayTypeDefaultsCard.tsx`）・1日の境界時刻（`DayBoundaryHourCard.tsx`）を設定画面（`SettingsPage.tsx`）のアコーディオン区画として移設する（`features/resource/`→`features/settings/`） | スロット・配分の設定が無くなったことで、このページに残る機能が2つの独立設定のみになり、独立ページを維持する理由が無くなった |
| D7 | 設定画面の全区画（9つの既存区画＋移設した2区画＋システム情報＋データ管理＋Web公開設定）を`CollapsibleSection`でラップし、既定で折りたたむ。画面上部にあった4つの遷移リンク（学習環境の設定・システム情報・データ管理・Web公開設定）とその専用ページ・専用ルート（`/settings/system-info`・`/settings/data`・`/settings/publish`）を廃止し、設定画面内の区画として統合する | 利用者方針「UIは極力シンプルに」。初期表示の縦スクロールを短縮し、画面遷移の起点を設定画面1つに一本化する。既存の`CollapsibleSection`（`BasicInfoTab.tsx`等で使用中）を再利用し、新規の開閉コンポーネントは作らない（CLAUDE.md DRYの原則） |

## 1. 影響範囲

### 1.1 バックエンド（変更した箇所）

| 領域 | 対象 | 変更の種類 |
| --- | --- | --- |
| マイグレーション | `backend/alembic/versions/3b598c8df0a6_remove_reading_resource_allocation.py`（新規） | `resource_slot`・`resource_slot_weekday`・`goal_slot_allocation`・`reading_log_slot_time`の4テーブル削除 |
| モデル | `app/models/resource.py`（削除）・`app/models/record.py`（`ReadingLogSlotTime`削除）・`app/models/goal.py`・`app/models/__init__.py` | スロット・配分関連モデルの削除 |
| サービス | `app/services/allocation_service.py`（削除）・`slot_service.py`（削除）・`resource_service.py`（縮小）・`goal_service_lifecycle.py`・`goal_service.py`・`record_service_common.py`・`record_service_reading.py`・`ai_context_common.py`・`exceptions.py`（`ResourceAllocationExceededError`削除） | 配分検証・スロット計算の除去、読書の投下時間を直接入力へ |
| スキーマ・API | `app/schemas/resource.py`・`app/schemas/dashboard.py`・`app/schemas/record.py`・`app/api/resources.py`（全面書き換え）・`app/api/goals.py`・`app/api/dashboard.py`・`app/api/records.py`・`app/api/errors.py` | スロット・配分エンドポイントの削除、`available_slot_names`の削除、読書の`minutes`直接入力 |
| その他 | `app/services/backup_service.py`（`DATA_SCHEMA_VERSION` 1.13）・`app/content/help_content.json`（生成物、`frontend/src/locales/ja.json`の`help`名前空間から再生成）・`backend/scripts/release_smoke.py`（`_INTENTIONALLY_DROPPED_OR_SHRUNK_TABLES`に4テーブル追加） | バージョン更新・ヘルプ本文追従・リリース前スモークの安全リスト更新 |
| テスト | `backend/tests/test_api_work.py`・`test_api_records_reading.py`・`test_api_books.py`・`test_api_resources.py`（全面書き換え）・`test_api_dashboard.py`・`test_migration_data.py`・`test_migration_schema.py`・`test_help_content.py`（再生成確認）・`tests/fixtures/help_assistant/question_set.json`（スロット関連の質問を改訂） | 既存テストの更新。`tests/api_allocation_helpers.py`・`tests/allocation_helpers.py`（いずれも削除モデル参照のため）を削除 |

### 1.2 フロントエンド（変更した箇所）

| 領域 | 対象 | 変更の種類 |
| --- | --- | --- |
| 日次報告 | `src/features/record/readingLogForm.ts`・`ReadingLogFields.tsx`・`ReadingReportSection.tsx`・`ProgressLogSections.tsx`・`useDailyReportData.ts` | スロット別入力欄（`SlotMinutesFields.tsx`・`slotMinutesForm.ts`・`useSlotNames.ts`、いずれも削除）を削除し、単一`minutes`欄へ置き換え（EXAMと同じ方式） |
| 画面 | `src/pages/DailyReportPage.tsx`・`ProgressOnlyPage.tsx`・`DashboardPage.tsx`・`GoalDetailPage.tsx` | 入力欄の簡素化、`slotNames`の配線削除、`resourceAllocation`タブの削除（D4） |
| ダッシュボード | `src/features/dashboard/TodayScheduleItemsSection.tsx` | `availableSlotNames`表示（D5）のみ削除。「本日の作業項目」機能自体は存続 |
| 設定画面統合 | `src/pages/SettingsPage.tsx`（全面書き換え）、新規`src/features/settings/SystemInfoSection.tsx`・`DataManagementSection.tsx`・`PublishSettingsSection.tsx`・`dayTypeOptions.ts`、移設`DayTypeDefaultsCard.tsx`・`DayBoundaryHourCard.tsx`（`features/resource/`→`features/settings/`） | D6・D7。14区画すべてを`CollapsibleSection`でラップ |
| 削除したページ・ルート | `src/pages/ResourceSettingsPage.tsx`・`SystemInfoPage.tsx`・`DataManagementPage.tsx`・`PublishSettingsPage.tsx`、`src/features/resource/`配下（`SlotList.tsx`・`SlotFormFields.tsx`・`AllocationStatusCard.tsx`・`slotOptions.ts`）、`src/features/goal/SlotAllocationTable.tsx`・`slotAllocationForm.ts` | `App.tsx`・`constants/routes.ts`から`resources`・`settingsData`・`settingsSystemInfo`・`settingsPublish`ルートを削除 |
| 文言・型 | `src/locales/ja.json`・`en.json`（スロット・配分・遷移リンク関連キーの削除、`dailyReport.readingLog.minutesLabel`等の新設、`help.sections`の本文改訂）、`src/types/api.d.ts`（`openapi-typescript`で再生成） | ゼロハードコーディング原則に基づく外部化の維持 |
| その他 | `src/constants/queryKeys.ts`・`errorCodes.ts`（`RESOURCE_EXCEEDED`削除）・`src/test/fixtures.ts` | 配線・フィクスチャの追従 |
| テスト | 上記ファイルに対応する`*.test.tsx`・`*.test.ts`（`readingLogForm.test.ts`・`resolveProgressOnlyInput.test.ts`・`DailyReportPage.test.tsx`・`ProgressOnlyPage.test.tsx`・`DailyReportViewPage.test.tsx`・`GoalDetailPage.test.tsx`・`TodayScheduleItemsSection.test.tsx`・`routes.test.ts`・`queryKeys.test.ts`、移設`DataManagementSection.test.tsx`・`PublishSettingsSection.test.tsx`等） | 既存テストの更新・移設 |

### 1.3 ドキュメント（変更した箇所）

| 文書 | 変更 |
| --- | --- |
| `docs/開発Todo_読書目標スロット撤廃・設定画面簡素化_v1.0.md`（本書） | 新規作成 |
| `frontend/src/locales/ja.json`の`help`名前空間 | ヘルプ本文の改訂（intro・goals・resources・dailyReport・settingsOther・dataManagementの各セクション）。`backend/app/content/help_content.json`は生成物のため本書から再生成した |

### 1.4 確認だけする箇所（変更不要と確認済み）

| 項目 | 状況 |
| --- | --- |
| 日種別の既定設定（計画日／予備日）・1日の境界時刻・祝日の予備日扱い（`DayTypeDefault`モデル・`calendar_service.resolve_day_types`） | スロット・配分とは独立した機能のため削除せず、設定画面へ移設のみ（D6） |
| `metrics_service.py`・`roadmap_service.py`・`notification_service.py`・`goal_service.resolve_today`の日種別依存処理 | 上記の存続により無改修 |
| Web公開（`publish`）・単語帳（`vocab`）・スケジュール（`schedule`）等の他機能 | リソース配分・スロットと無関係のため無改修（画面上の設置場所の変更のみ） |

## 2. 完了時点の検証結果（2026-12-30）

- バックエンド：`pytest`全件合格（3020件）、`ruff check .` 0件。
- フロントエンド：`npx tsc -b` 0件、`npx oxlint` 1件（`DayTypeDefaultsCard.tsx`の関数行数超過。移設前から存在する既存の指摘であり本変更による新規の指摘ではないことを`git diff`で確認済み。追って対応を検討）。
- `npx vitest run`全294ファイル合格（2264件）。

## 3. 作業Todo

凡例：`[x]` 完了。

- [x] マイグレーション`3b598c8df0a6`で4テーブルを削除し、`DATA_SCHEMA_VERSION`を1.13へ
- [x] `reading_log.minutes_spent`を書籍ごとの直接入力に変更（サービス層・API層・スキーマ・フロントエンド）
- [x] `allocation_service.py`・`slot_service.py`を削除、`resource_service.py`を日種別関連のみへ縮小
- [x] 目標詳細画面の`READING_TABS`から「リソース配分」タブを削除
- [x] ダッシュボードの「本日利用可能な時間枠」表示を削除
- [x] 「学習環境の設定」画面を廃止し、日種別の既定設定・1日の境界時刻を設定画面へ移設
- [x] 設定画面の全区画をアコーディオン化し、システム情報・データ管理・Web公開設定の専用ページ・専用ルートを設定画面内へ統合
- [x] ロケール（`ja.json`・`en.json`）・ヘルプ本文（`help.sections`、生成物`help_content.json`を再生成）の改訂
- [x] バックエンド・フロントエンドの既存テスト更新
- [x] 関連ドキュメント（本書）の作成

## 4. 検証の基準

### 4.1 観点別レビュー（コミット前チェック）

- DRY：設定画面のアコーディオン化は既存の`CollapsibleSection`をそのまま再利用し、新規コンポーネントを追加していない。
- ゼロハードコーディング：新設した文言（`dailyReport.readingLog.minutesLabel`等）はすべて`ja.json`・`en.json`へ外部化済み。
- テストカバレッジ：バックエンド3020件・フロントエンド2264件が全件合格（§2）。

### 4.2 影響範囲の横展開確認

資格試験（EXAM）は2026-12-17に先行して撤廃済みのため対象外、仕事（WORK）は元々対象外であることを`allocation_service.py`削除時点のコード検索で確認済み。日種別の既定設定・1日の境界時刻は削除せず設定画面へ移設したのみであり、これらに依存する`metrics_service.py`・`roadmap_service.py`・`notification_service.py`への影響が無いことをテスト（既存の該当テストファイルが全件合格）で確認済み。
