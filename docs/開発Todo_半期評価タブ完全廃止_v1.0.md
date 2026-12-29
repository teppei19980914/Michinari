# 開発Todo：仕事目標「半期評価」タブの完全廃止

本書は、仕事目標（WORK）の「半期評価」タブ（`GOAL_RETROSPECTIVE_WORK_SEMIANNUAL`）を完全廃止する開発作業の正（Single Source of Truth）である。作業自体は2026-12-27に`dev/2026-12-27`で実施・完了し、PR#187・#188でmainへマージ済みだが、本書はその時点で起票されておらず、マイグレーション`68928cb0614a`のdocstringが参照する本書名（`開発Todo_半期評価タブ完全廃止_v1.0`）に対応する実体が存在しないという記録漏れが2026-12-29に判明したため、完了済みの内容を遡って記録する。

## 0. 経緯・決定事項

利用者から、仕事目標の「半期評価」タブが形骸化・未使用であるため完全廃止したいとの依頼があった（2026-12-27）。既存データの扱いについて確認し、以下を決定した。

| # | 決定 | 値・理由 |
| --- | --- | --- |
| D1 | 既存データ（`goal_retrospective`の`period_type=SEMI_ANNUAL`行、関連する`ai_conversation`・`ai_log`） | **物理削除する（推奨）**。利用者が選択。`prompt_template`・`app_setting`の該当行（起動時シードの固定値）はdowngradeで復元できるが、実データ（`goal_retrospective`・`ai_conversation`・`ai_log`）はdowngradeでも復元しない |
| D2 | 「半期」という期間区分自体（3月〜8月＝H1、9月〜翌2月＝H2） | **存続する**。道のりマップ（25章）・節目のお祝い「半期を通して月次報告を継続した」（26章）が引き続き依存するため、期間計算の実装は`work_report_service.py`から新設の`semiannual_period.py`へ分離したうえで残した |
| D3 | 月次報告（`GOAL_RETROSPECTIVE_WORK_MONTHLY`） | 影響なし。従来どおり存続する |

## 1. 影響範囲（実施結果、PR#187の差分より）

### 1.1 バックエンド

| 領域 | 対象 | 変更の種類 |
| --- | --- | --- |
| API | `app/api/closure.py` | `POST/GET/PATCH /goals/{id}/semiannual-review`を削除 |
| サービス | `work_report_service.py` | `generate_semiannual_review`／`update_semiannual_review`等の半期評価専用関数を削除（275行の大半を占めていた半期評価分岐を除去）。半期の期間計算（`_semiannual_period_range`相当）は新設の`semiannual_period.py`へ分離し、道のりマップ・節目のお祝いからの依存を維持 |
| プロンプト初期文面 | `app/init/prompt_texts_work.py` | `GOAL_RETROSPECTIVE_WORK_SEMIANNUAL`文面を削除。`WEEKLY_SUMMARY_WORK`等、他文面中に残っていた「半期評価」への言及も削除 |
| 列挙型 | `app/constants/enums.py`（`RetrospectivePeriodType`）、`app/schemas/retrospective.py` | `SEMI_ANNUAL`を削除し`MONTHLY`のみに縮小 |
| 設定キー | `app/constants/app_setting_keys.py`、`app/schemas/setting.py`、`settings_service.py` | `assistant_uid_goal_retrospective_work_semiannual`を削除 |
| マイグレーション | `68928cb0614a_remove_work_semiannual_review.py`（新規） | 既存DBの`goal_retrospective`（`period_type=SEMI_ANNUAL`）・関連する`ai_conversation`／`ai_log`・`prompt_template`／`app_setting`の該当行を物理削除（D1）。downgradeは`prompt_template`・`app_setting`の既定値のみ復元 |
| その他 | `ai_context_common.py`・`ai_context_work.py`・`export_service_common.py`・`milestone_service_work.py`・`roadmap_service.py`・`retrospective_service.py`・`ai/prompt_builder.py`・`constants/export_markdown.py`・`init/seed_data.py`・`models/retrospective.py`・`models/work.py` | 半期評価への参照・分岐を削除 |
| 配布前スモーク | `scripts/release_smoke.py` | 半期評価エンドポイントの疎通確認を削除 |
| テスト | `test_api_work_report.py`・`test_export_service_work.py`・`test_migration_prompt.py`・`test_retrospective_service.py`・`test_seed_data.py`・`test_work_model.py`・`test_work_report_service.py`・`test_work_service.py` | 半期評価関連アサーションを削除。新規`test_semiannual_period.py`を追加（分離した期間計算の単体テスト） |

### 1.2 フロントエンド

半期評価タブのUIコンポーネント・API呼び出しを削除（詳細は仕様書1.1改89参照）。

### 1.3 ドキュメント

| 文書 | 変更 |
| --- | --- |
| `docs/要件定義書_ミチナリ_v1.1.md` | R-79を廃止。R-80・R-81・R-82・R-83・R-96・R-126から「半期評価」の記述を削除。改訂履歴1.1（改67） |
| `docs/仕様書_ミチナリ_v1.1.md` | 3.機能一覧CLS-11・CLS-12を廃止、6.2（SC-03）から半期評価タブを削除、6.10・6.5・7・8・13の該当記述を整理。改訂履歴1.1（改89） |
| `docs/設計書_データ構造編_ミチナリ_v1.1.md` | 5.1の`RetrospectivePeriodType`から`SEMI_ANNUAL`を削除、6.API設計・`AiConnectionSettings`から半期評価の項目を削除。改訂履歴1.1（改86） |
| `docs/設計書_ロジック・プロンプト編_ミチナリ_v1.1.md` | 17.10「半期評価レポート」を削除、22.4・22.6から半期評価の記述を削除。22.5の期間計算は存続（実装は`semiannual_period.py`へ分離）。改訂履歴1.1（改84） |
| `README.md` | 半期評価への言及を削除 |

## 2. 作業Todo

凡例：`[x]` 完了（2026-12-27実施、2026-12-29に本書を遡って起票）。

- [x] B-01 API（`POST/GET/PATCH /goals/{id}/semiannual-review`）の削除
- [x] B-02 `work_report_service.py`から半期評価専用関数を削除、期間計算を`semiannual_period.py`へ分離
- [x] B-03 `prompt_texts_work.py`から`GOAL_RETROSPECTIVE_WORK_SEMIANNUAL`を削除
- [x] B-04 `RetrospectivePeriodType`から`SEMI_ANNUAL`を削除
- [x] B-05 既存DBのデータ移行マイグレーション（`68928cb0614a`）を追加（D1）
- [x] B-06 関連テストの削除・更新、`test_semiannual_period.py`の新規追加
- [x] F-01 フロントエンドの半期評価タブUI・API呼び出しの削除
- [x] D-01〜D-04 要件定義書・仕様書・設計書（データ構造編・ロジック/プロンプト編）の改訂
- [x] E-01 `dry-reviewer`／`style-reviewer`／`label-checker`の観点別レビューで検出された片手落ち（AI送信プロンプト・docstring・エラーメッセージ・`release_smoke.py`の定数名に残っていた「半期評価」言及、`WorkReportTab`の期間プレースホルダのハードコード）を是正（PR#188、コミット`cdb3d87`）
- [x] E-02（2026-12-29追記）本書の遡及起票。マイグレーション`68928cb0614a`のdocstringが参照する本書名に対応する実体が存在しなかった記録漏れを解消

## 3. 完了報告

全項目完了。PR#187（本体、`225b512`でmainへマージ）・PR#188（観点別レビュー指摘の是正、`aec040c`でmainへマージ）の2段階で実施済み。「半期」の期間区分自体（道のりマップ・節目のお祝いが依存）は影響を受けず存続している。

本書の起票自体が遅れたこと以外に、未完了・未反映の項目は無い（2026-12-29、月次報告テキスト形式整理の作業中に記録漏れとして発見・是正）。
