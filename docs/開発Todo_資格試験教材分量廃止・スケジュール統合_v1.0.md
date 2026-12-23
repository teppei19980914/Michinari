# 開発Todo：資格試験 教材分量エンジン廃止・スケジュール統合 v1.0

| 版 | 日付 | 内容 |
| --- | --- | --- |
| 1.0 | 2026-12-17 | 初版。技術検証・懸念点の洗い出しを経て決定事項を確定 |
| 1.1 | 2026-12-17 | 着手前の全ソースコード再スキャンで新規判明した依存（節目のお祝い機能・道のりマップ機能）を反映。D-13〜D-15・開発単位分割案を改訂 |

本書は、資格試験（EXAM）目標の教材が持つ「分量の単位」「総量（1周分）」「予定周回数」を廃止し、
日次ノルマ・進捗率・完了予測・リプランのすべてを「スケジュール・ガントチャート機能」
（`docs/開発Todo_スケジュール・ガントチャート_v1.1.md`、以下「スケジュール機能」）基準に
一本化するための決定事項をまとめたものである。本書と既存の設計書（要件定義書・仕様書・
設計書・技術選定書）が食い違う場合は、本書を正とする。既存の設計書は、各単位の実装と同時に
本書に合わせて改訂する。

各単位の着手時には、従来どおり次の順で進める。
1. 全ソースコードを走査し、影響範囲を確定する
2. 単位ごとの開発Todoを作成する
3. 開発Todoに沿って実装する（着手前に `/threat-model` でSTRIDE分析を行う）

---

## 1. 目的と背景

- **目的**：目標作成時の入力操作数を減らす。資格試験の目標作成ウィザード（ステップ3/5「教材」）
  にある「分量の単位」「総量（1周分）」「予定周回数」の入力をなくす。
- **経緯**：スケジュール機能（単位5、2026-11-12実装）により、ユーザーが作成したスケジュール
  （`ScheduleItem`）の遅れをAIが検知し修正案を提示、ユーザーが承認制で反映する仕組みが
  既に稼働している。これは「ガントチャートを基準にAIが進捗を調査し、リプランする」という
  利用者の意図を既に満たしている。一方、教材の分量・周回数は今も日次ノルマ・進捗率・
  完了予測・速度トレンド・教材ガント・AIフィードバック・ナレッジエクスポート・リプラン履歴
  （`PlanBaseline`）の計算根拠として残っており、二重の仕組みになっていた
  （`docs/開発Todo_スケジュール・ガントチャート_v1.1.md` D-03・11章で意図的に非連携と明記）。
- **対象**：資格試験（EXAM）目標のみ。読書（READING）・仕事（WORK）は教材
  （`Material`）を持たず無関係（影響範囲調査で確認済み）。

---

## 2. 決定事項一覧

| ID | 区分 | 決定内容 |
| --- | --- | --- |
| D-01 | 範囲 | 対象はEXAM目標のみ。READING・WORKの既存機能・データ構造は変更しない |
| D-02 | 存続範囲 | `Material`実体（教材名・対策科目の紐付け・品質指標設定・締切算出用の科目情報）は維持する。廃止するのは`unit_label`・`total_amount`・`planned_cycles`の3列のみ |
| D-03 | ノルマの再定義 | 数量ベースの「今日のノルマ」は廃止する。日次報告・ダッシュボードでは、本日が予定期間内、または遅延中の`ScheduleItem`の一覧（状況ベース、数量なし）を表示する |
| D-04 | 実績記録 | `StudyLog`の`amount_completed`・`cycle_number`を廃止する。残すのは`minutes_spent`（投下時間）と`quality_value`（品質指標、Materialの設定に依存・変更なし）のみ |
| D-05 | 既存データ | 既存DBの定量実績（`Material.total_amount`等、`StudyLog.amount_completed`等）は列削除に伴い失われてよい。移行・保全措置は設けない（破壊的マイグレーション） |
| D-06 | 計算エンジン | `cycle_service`・`quota_service`は廃止する。`metrics_service`・`speed_service`はMaterial依存の関数（進捗率・完了予測・速度算出）のみ削除し、カテゴリ共通関数（連続報告日数・直近報告率・バッファ使用率等、`milestone_service_common.py`等から呼ばれる）は維持する |
| D-07 | 教材ガント | 資格試験の分析画面にある教材ガント（ANL-04、`analytics.py` `/gantt`）は廃止する。ガントチャート表示はスケジュール機能の`ScheduleGanttPanel`に一本化する |
| D-08 | リプラン履歴 | `PlanBaseline`（教材変更時の基準値スナップショット）は廃止する。リプラン履歴は`ScheduleRevisionProposal`（スケジュール機能のAI修正案・承認履歴）で代替する |
| D-09 | AI・出力 | `ai_context_exam.py`・`export_service_exam.py`が埋め込んでいた教材分量（単位・総量・周回数）の文言は、スケジュール行ベースの文言（`schedule_revision_service._format_schedule_rows`と同様の形式）に差し替える |
| D-10 | リプランの起点 | 資格試験のリプランは、スケジュール画面＋AI修正案（`schedule_revision_service`、既存機能）に一本化する。新規の承認フローは追加しない |
| D-11 | ダッシュボード | `dashboard.py`のゴールカード組み立てで、Material依存部分（進捗率・ノルマ・完了予測の算出呼び出し）とカテゴリ共通部分（連続報告日数・直近報告率・バッファ使用率・週次実績集計）が同一関数内に混在しているため、切り分けてMaterial依存部分のみ削除する。READING/WORKのダッシュボード表示に影響を与えないことをテストで保証する |
| D-12 | 教材作成フォーム | 目標作成ウィザード・教材編集画面から、分量の単位・総量・予定周回数の入力欄を削除する |
| D-13 | 節目のお祝い | `EXAM_MATERIAL_CYCLE_COMPLETED`（教材1周完了）は周回という単位が無くなるため廃止する。`EXAM_OVERALL_PROGRESS`（目標全体の進捗率）は存続させ、算出元を「Material総量に対する累積完了量」から「その目標に属する`ScheduleItem`のうち`status=DONE`の件数÷全件数」（D-14と同じ比率、新設する共通ユーティリティを両機能で共有）に差し替える。`ScheduleItem`が1件も無い目標は進捗率0%として扱う |
| D-14 | 道のりマップ | 資格試験（EXAM）の「山」の可視化は、D-13と同じ「`ScheduleItem`の完了件数比率」を進捗指標として使う（総量ベースの累積完了率を置き換え）。READING/WORKの道のりマップは無関係・変更なし |
| D-15 | 周回別分析の整理 | `material_service.py`の周回ごとの速度・品質一覧APIは周回概念の廃止に伴い廃止する。`metrics_service.py`の周回ごとの品質トレンドは、グルーピング単位を「周回番号」から「記録日」に変更して存続させる（品質指標自体はD-02によりMaterialの設定として維持するため、傾向把握の価値は残す） |

---

## 3. 影響範囲（事前調査で判明した箇所）

### バックエンド：モデル・マイグレーション
- `backend/app/models/material.py`：`unit_label`・`total_amount`・`planned_cycles`列を削除
- `backend/app/models/record.py`：`StudyLog.amount_completed`・`cycle_number`列を削除
- `backend/app/models/material.py`（`PlanBaseline`）：テーブル自体を廃止
- 上記に対応するAlembicマイグレーションを新規作成（破壊的変更、D-05によりデータ保全なし）

### バックエンド：サービス層
- `backend/app/services/cycle_service.py`：廃止
- `backend/app/services/quota_service.py`：廃止
- `backend/app/services/metrics_service.py`：Material依存関数のみ削除（共通関数は維持）
- `backend/app/services/speed_service.py`：廃止（Material依存のみのため全体廃止見込み、着手時に要確認）
- `backend/app/services/material_service.py`：バリデーション・リプラン基準値記録ロジックを削除、教材CRUD（名称・科目紐付け・品質指標設定）のみ残す
- `backend/app/services/record_service_exam.py`：`StudyLogItem`・`_upsert_study_log`等を`minutes_spent`のみの形へ簡略化
- `backend/app/services/ai_context_exam.py`：教材分量の埋め込み（複数箇所）をスケジュール行ベースに差し替え
- `backend/app/services/export_service_exam.py`：エクスポート内容を同様に差し替え
- `backend/app/services/goal_service.py`：`record_baseline_for_material`等のPlanBaseline関連処理を削除
- `backend/app/services/milestone_service_exam.py`：`EXAM_MATERIAL_CYCLE_COMPLETED`判定を削除、`EXAM_OVERALL_PROGRESS`判定をD-13の新指標に差し替え
- `backend/app/models/milestone.py`：`milestone_key`の形式（`"{material_id}:{cycle_number}"`）を目標単位の進捗率節目用の形式に整理
- `backend/app/services/roadmap_service.py`：EXAM（山）セクションの進捗率算出をD-14の新指標に差し替え
- `backend/app/services/material_service.py`（320-360付近）：周回ごとの速度・品質一覧APIを削除（D-15）
- `backend/app/services/metrics_service.py`（362-408付近）：周回ごとの品質トレンドを記録日グルーピングに変更（D-15）

### バックエンド：API・スキーマ
- `backend/app/api/materials.py`・`backend/app/schemas/material.py`：3フィールド・派生フィールド（`total_work`/`current_cycle`/`remaining`/`progress_rate`等）を削除
- `backend/app/api/analytics.py`：`/analytics/gantt`・`/analytics/progress`を廃止または全面改修
- `backend/app/api/dashboard.py`：D-11のとおり切り分けて改修
- `backend/app/api/records.py`：日次報告の実績入力スキーマを`minutes_spent`中心に簡略化

### フロントエンド
- `frontend/src/features/goal/MaterialFormFields.tsx`・`examWizardDrafts.ts`・`examWizardValidation.ts`：3項目の入力欄・検証を削除
- `frontend/src/features/analytics/GanttTab.tsx`・`ganttGeometry.ts`・`ProgressTab.tsx`・`SpeedTrendTab.tsx`：教材ガント・進捗率・速度トレンド表示を削除
- `frontend/src/features/dashboard/TodayQuotaSection.tsx`：数量ベース表示をスケジュール行一覧表示に差し替え
- `frontend/src/features/record/StudyLogCard.tsx`・`StudyLogSummaryList.tsx`：分量入力欄を削除し、時間入力のみに簡略化
- `frontend/src/features/dashboard/StatsSummary.tsx`：節目のお祝い・進捗率表示をD-13の新指標に合わせて改修
- `frontend/src/types/api.d.ts`：`openapi-typescript`で再生成（手で編集しない）
- `frontend/src/locales/ja.json`・`en.json`：削除する文言の整理、新しい「今日のノルマ」表示文言の追加

### テスト
- バックエンド36ファイル・約236箇所、フロントエンド16ファイル・約84箇所（事前調査の概算）。
  Material生成を伴うテストの大半で型・デフォルト値の見直しが必要。
- `backend/tests/test_milestone_service_exam.py`・`backend/tests/test_roadmap_service.py`：
  着手前の全ソースコード再スキャンで判明した追加分（D-13・D-14対応）。

---

## 4. MVPの対象外（本書の範囲外）

- ScheduleItemへの`material_id`紐付け（教材・科目との構造的な連携）は見送る。必要なら
  ユーザーがタイトルに教材名を記載する運用で代替する（将来の拡張として別途検討）
- 品質指標（`quality_value`、`QualityMetricType`）の仕組み自体の見直しは対象外（変更なし）
- READING・WORKへの横展開（両カテゴリは元々この仕組みに依存していないため、横展開の対象にならない。[[horizontal_expansion_policy]]の例外として扱う）

---

## 5. 開発単位分割案（着手順）

1. **単位1：日次実績・教材モデルの簡略化**（D-02・D-04・D-05・D-12、マイグレーション含む）
2. **単位2：計算エンジンの廃止**（D-06・D-15、cycle_service・quota_service・speed_service廃止、metrics_serviceの切り分け）
3. **単位3：節目のお祝い・道のりマップの再定義**（D-13・D-14。`ScheduleItem`完了件数比率を算出する共通ユーティリティを新設し、milestone_service_exam・roadmap_serviceの両方から利用する。単位2完了後、cycle_service依存が無くなった状態で着手する）
4. **単位4：ダッシュボード・分析画面の作り直し**（D-03・D-07・D-11）
5. **単位5：AI・エクスポートの差し替え**（D-09）
6. **単位6：リプラン履歴の統合**（D-08、PlanBaseline廃止・ScheduleRevisionProposalへの一本化確認）

各単位の着手時に、本書2章の該当D-IDと影響範囲（3章）を入力として、単位ごとの開発Todoを
別途作成する。

---

## 6. 共通の注意事項

- 着手前に、`/threat-model`スキルでSTRIDE分析を行う（CLAUDE.mdの必須事項）。
- 破壊的マイグレーション（D-05）を伴うため、release.bat実行前のスモーク（起動・既存DBの
  移行確認）で、列削除後も起動・主要画面が壊れないことを必ず確認する。
- ドキュメント最新化（CLAUDE.md コミット前チェック7.）：`SPECIFICATION.md`・`DESIGN.md`・
  `REQUIREMENTS.md`・`docs/仕様書_ミチナリ_v1.1/06_画面仕様/`該当節・`backend/app/content/help_content.json`
  （`frontend/src/locales/ja.json`の`help`から再生成）を本書の決定事項に合わせて改訂する。
- 各単位の完了時に、コミット前チェック（CLAUDE.md）をすべて行う。
