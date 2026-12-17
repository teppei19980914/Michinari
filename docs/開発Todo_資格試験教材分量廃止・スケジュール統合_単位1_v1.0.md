# 開発Todo：資格試験 教材分量エンジン廃止・スケジュール統合 単位1（日次実績・教材モデルの簡略化） v1.0

本書は `docs/開発Todo_資格試験教材分量廃止・スケジュール統合_v1.0.md`（以下「親文書」）5章の
単位1を具体化したものである。対象決定事項：D-02・D-04・D-05・D-12。

---

## 1. 脅威分析（STRIDE、簡易）

`/threat-model` スキルが本セッションで利用不可のため、手動でSTRIDE分析を実施（前例：
`開発Todo_スケジュール・ガントチャート_単位1_v1.0.md`と同じ扱い）。

- **データフロー**：認証済み利用者（ローカルデスクトップアプリ、単一ユーザー想定）→
  `PUT /materials/{id}`・`PUT /records/{date}`（既存エンドポイント、入力フィールドを削減する
  だけで新規の入力受け口は増えない）→ サービス層 → SQLite（`material`・`study_log`テーブル）。
  新しい信頼境界は発生しない。
- **S（なりすまし）**：変更なし。既存の認証機構（開発キット、ブラウザ記憶領域に認証情報を
  保持しない原則）を維持。
- **T（改ざん）**：`amount_completed`・`cycle_number`という数値の組み合わせ検証ロジックが
  無くなり、むしろ入力検証は単純化される。`minutes_spent`の範囲検証（0以上、上限値）は
  既存の`StudyLogItem`バリデーションパターンを踏襲すれば十分で、新たな改ざん経路は生じない。
- **R（否認）**：変更なし。`CreatedAtMixin`等の既存の監査証跡は維持。
- **I（情報漏洩）**：削除する列は利用者自身の学習量データであり、他ユーザー・外部への
  送信は発生しない（単一ユーザーのローカルDB）。新たな漏洩経路は無い。
- **D（サービス停止）**：マイグレーションがALTER TABLE（列削除）を伴う。対策：release.bat
  の既存のスモーク手順（起動・既存DBの移行確認、`OPERATIONS.md` 7.4）をそのまま適用し、
  追加対策は設けない（既存の仕組みで十分と判断）。
- **E（権限昇格）**：変更なし。

**対策の決定**：既存DBの定量データ喪失（D-05）は **Accept（受容）** とする。利用者本人が
明示的に承認済み（本文書作成時点のセッションで確認）。入力検証の簡略化は実装に含める
（**Mitigate**）。マイグレーションのサービス停止リスクは既存のrelease.batスモークで
**Mitigate**（追加対策不要）。

---

## 2. 変更対象ファイル（全ソースコード再スキャン済み、2026-12-17時点）

### モデル・マイグレーション
- `backend/app/models/material.py`：`unit_label`・`total_amount`・`planned_cycles`列、
  `PlanBaseline`クラスを削除（D-08の対象だが、Materialモデルと同一ファイルのため列削除は
  本単位でまとめて行う。`PlanBaseline`を参照するサービス層の呼び出し元の削除は単位6で行う
  ため、本単位ではモデル定義のみ削除せず残し、未参照化は単位6に委ねる。
  **→ 方針変更**：`PlanBaseline`はテーブル自体の削除は単位6で行い、本単位ではMaterialの
  3列削除のみを行う）
- `backend/app/models/record.py`：`StudyLog.amount_completed`・`cycle_number`列を削除
- 新規Alembicマイグレーション1本：上記2点の列削除（`downgrade`は提供するが、D-05により
  データの復元は保証しない旨をdocstringに明記）

### スキーマ・API
- `backend/app/schemas/material.py`：`unit_label`・`total_amount`・`planned_cycles`と
  派生フィールド（`total_work`/`current_cycle`/`remaining`/`progress_rate_in_cycle`/
  `progress_rate`）を削除
- `backend/app/schemas/record.py`：`amount_completed`・`cycle_number`を削除
- `backend/app/api/materials.py`・`backend/app/api/records.py`：上記に合わせて応答・
  リクエスト組み立てを修正

### サービス層（本単位の範囲でコンパイルを通すための最小修正）
- `backend/app/services/record_service_exam.py`：`StudyLogItem`から`amount_completed`・
  `cycle_number`を削除、`_upsert_study_log`を`minutes_spent`・`quality_value`のみに簡略化
- `backend/app/services/material_service.py`：3列のバリデーション（`total_amount<0`・
  `planned_cycles<1`・完了済み周回数を下回る変更の拒否）を削除。教材CRUD
  （名称・科目紐付け・品質指標設定）は維持

### 重要な方針修正（文書化時点で判明）
Pythonは動的型付けのため、Materialの列削除・StudyLogの列削除は、それらを参照する
`cycle_service`・`quota_service`・`metrics_service`・`speed_service`・`goal_service`
（PlanBaseline）・`milestone_service_exam`・`roadmap_service`・`dashboard.py`・`analytics.py`
を**同時に**修正しない限り、インポート時・実行時エラーとしてただちに表面化する
（`ruff check`では検出できない実行時属性エラーが大半）。そのため、**単位1〜単位4（D-02・
D-04〜D-09・D-11・D-13〜D-15）はバックエンドを常にテストが通る状態に保ったまま、1回の
継続した実装作業として一緒に進める**（本書・単位2〜単位4の文書は決定事項の整理のための
区分であり、コミット単位・作業の中断単位とは一致させない）。フロントエンド（単位4の一部・
openapi-typescript再生成）とAI・エクスポートの文言調整（単位5）は、バックエンドが
グリーンになった後に続けて進める。単位6（PlanBaseline廃止）も同様にバックエンドの
一連の作業に含める。

---

## 3. 完了条件

- 新規マイグレーションがローカルDBに適用でき、アプリが起動できる（release.bat相当の
  スモークの簡易版として、`alembic upgrade head`のみ実行して確認する）。
- `backend/app/models/material.py`・`record.py`・`schemas/material.py`・`schemas/record.py`・
  `api/materials.py`・`api/records.py`・`services/record_service_exam.py`・
  `services/material_service.py`の変更箇所に対応するテストを更新する（旧フィールドを
  使うテストの削除・置換。新規に失われた分岐のテストカバレッジは不要＝削除のみのため）。
- `ruff check .`が単位1の変更ファイルについて通ること（cycle_service等の後続未修正ファイルの
  エラーは単位2着手まで許容する）。
