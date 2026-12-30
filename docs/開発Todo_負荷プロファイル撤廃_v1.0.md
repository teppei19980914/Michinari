# 開発Todo：負荷プロファイルの完全撤廃

本書は、目標詳細画面の「負荷プロファイル」機能（期間ごとに負荷係数を設定し、日次ノルマの配分に反映する想定だった機能）を完全撤廃する作業の記録である。作業は`dev/2026-12-30`で実施し、`fff8265`（当日の作業ブランチ）を起点とする。

## 0. 決定事項

### 0.1 変更の理由

利用者から「現状の実装をそぎ落とし、よりシンプルで充実した機能を目指したい」との方針のもと、目標詳細画面の負荷プロファイルタブが実際に使われているかの調査を依頼された。調査の結果、以下が判明した。

- フロントエンドに負荷プロファイルの作成・編集導線（`LoadProfileTab.tsx`）は存在するが、日次ノルマ・残量・現在周回の算出はガントチャート／スケジュール機能の実績から都度算出する設計（CLAUDE.mdの保存禁止ルール）であり、負荷係数の値はその算出経路のどこにも参照されていなかった。
- 実際に負荷係数が影響していたのは、①AIプロンプト（`DAILY_FEEDBACK`・`DAILY_FEEDBACK_BRIEF`の`{{load_coefficient}}`変数としてAIに提示されるのみ）、②カレンダー画面の補助表示（`LOAD_ADJUSTED`マーカー）の2箇所のみであり、学習計画そのものには機能的な影響を与えていなかった（未運用）。
- 利用者はこの調査結果を受け、2回の技術検証（1回目：機能利用実態の調査、2回目：スケジュール・ガントチャートとの非連動の再確認）を経て、完全撤廃を決定した。

### 0.2 実装上の判断

| # | 決定 | 理由 |
| --- | --- | --- |
| D1 | `load_profile`テーブル・`LoadProfile`モデルをマイグレーション（`e7cebdebadbd_remove_load_profile`）で削除する | 未運用のテーブルを残す理由がない。`downgrade()`で全列を復元できる可逆マイグレーションとして実装した |
| D2 | `app/schemas/load_profile.py`・`app/services/goal_service_load_profile.py`を削除し、`GoalDetailRead.load_profiles`・4本のAPIエンドポイント（`GET/POST /goals/{id}/load-profiles`・`PATCH/DELETE /load-profiles/{id}`）を撤去する | D1に伴う自然な帰結。サービス層・API層・スキーマのいずれにも負荷プロファイルの痕跡を残さない |
| D3 | `calendar_service.resolve_load_coefficients`／`resolve_load_coefficient`を削除する | D1により参照先の`load_profile`が無くなるため |
| D4 | `prompt_builder.DailyFeedbackContext.load_coefficient`、`daily_feedback_service`の負荷係数算出ブロックを削除し、`prompt_texts_exam.py`の`DAILY_FEEDBACK`・`DAILY_FEEDBACK_BRIEF`から`{{load_coefficient}}`の行を削除する。あわせて「【軽度】特定期間の負荷係数を下げる」を「【軽度】特定期間の学習量を減らす」に改める（マイグレーションで`is_customized=False`の既存行も更新） | 変数自体が参照先を失うため削除する。軽減提案の文言はAIが存在しない機能（負荷係数）を提案し続けないよう、実在する操作（学習量を減らす）に置き換える |
| D5 | カレンダーの補助表示（`AuxiliaryMarker`）から`LOAD_ADJUSTED`を削除し、`EXAM_DATE`・`EXAM_PERIOD`の2種のみとする | D1・D3に伴う自然な帰結 |
| D6 | `backend/scripts/release_smoke.py`の`_INTENTIONALLY_DROPPED_OR_SHRUNK_TABLES`に`load_profile`を追加する | 意図的なテーブル削除であることをスモークテストの許可リストに明記し、配布前チェック（`release.bat`）が誤検知で止まらないようにする |
| D7 | ロジック・プロンプト編の旧5章「負荷係数の解決」を削除し、番号は欠番のまま残す（17.10「半期評価レポート」削除時の前例に合わせる） | 章全体が負荷プロファイル専用の内容であり、個別の文単位の改訂では対応できないため |

## 1. 影響範囲

### 1.1 バックエンド（変更した箇所）

| 領域 | 対象 | 変更の種類 |
| --- | --- | --- |
| マイグレーション | `backend/alembic/versions/e7cebdebadbd_remove_load_profile.py`（新規） | `load_profile`テーブルの削除、`prompt_template`（`DAILY_FEEDBACK`・`DAILY_FEEDBACK_BRIEF`、`is_customized=False`の行のみ）の本文更新。可逆（`downgrade()`でテーブル・旧文面を復元） |
| モデル | `app/models/goal.py`・`app/models/__init__.py` | `LoadProfile`モデル・`Goal.load_profiles`リレーションの削除 |
| スキーマ | `app/schemas/load_profile.py`（削除）・`app/schemas/goal.py` | `LoadProfileCreate`/`Update`/`Read`の削除、`GoalDetailRead.load_profiles`の削除 |
| サービス | `app/services/goal_service_load_profile.py`（削除）・`goal_service.py`・`calendar_service.py`・`daily_feedback_service.py`・`book_service.py`・`work_service.py` | 負荷プロファイルCRUD・負荷係数解決ロジックの削除、docstringの追従 |
| API | `app/api/goals.py` | 4エンドポイント（一覧・追加・更新・削除）と`_serialize_goal_detail`内の参照を削除 |
| AI | `app/ai/prompt_builder.py`・`app/init/prompt_texts_exam.py` | `{{load_coefficient}}`変数・プロンプト本文の削除、軽減提案の文言改訂（D4） |
| 配布 | `backend/scripts/release_smoke.py` | `load_profile`を意図的な削除テーブルの許可リストへ追加（D6） |
| テスト | `test_phase3_service_guards.py`・`test_models_crud.py`・`test_migration_schema.py`・`test_calendar_service.py`・`test_api_goals.py`・`test_ai_prompt_builder.py`・`test_migration_prompt_texts_consistency.py`・`test_seed_data.py` | 関連テストの削除・更新。`test_seed_data.py`はプロンプト文面変更に伴うSHA-256ハッシュの更新を含む |

### 1.2 フロントエンド（変更した箇所）

| 領域 | 対象 | 変更の種類 |
| --- | --- | --- |
| 画面 | `src/features/goal/LoadProfileTab.tsx`（削除）・`GoalDetailPage.tsx` | タブ本体の削除、`EXAM_TABS`からの除外、READING/WORK向けdocstringの追従 |
| カレンダー | `src/features/calendar/resolveAuxiliaryMarkers.ts`・`CalendarGrid.tsx` | `LOAD_ADJUSTED`マーカーの削除（D5） |
| API・型 | `src/api/goals.ts`・`src/types/api.d.ts`（再生成） | `LoadProfileRead`等の型・CRUD関数の削除、OpenAPI再生成 |
| 文言 | `src/locales/ja.json`・`en.json` | タブ名・ツールチップ・ウィザード文言・カレンダーマーカー・ヘルプ本文・プロンプト変数一覧から負荷プロファイル関連を削除 |
| コメント | `src/features/goal/examWizard/Step5Confirm.tsx`・`src/pages/CalendarPage.tsx`・`vite.config.ts` | docstring・カバレッジ対象リストの追従（`LoadProfileTab.tsx`削除に伴う記述訂正） |
| テスト | `CalendarGrid.test.tsx`・`resolveAuxiliaryMarkers.test.ts`・`CalendarPage.test.tsx`・`GoalDetailPage.test.tsx`・`src/test/fixtures.ts`・`LoadProfileTab.test.tsx`（削除） | 関連テストの削除・更新 |

### 1.3 ドキュメント（変更した箇所）

| 文書 | 変更 |
| --- | --- |
| `docs/要件定義書_ミチナリ_v1.1.md` | R-13を廃止、R-23・R-33・R-92・4.1・用語集の記述を改訂（1.1改70） |
| `docs/仕様書_ミチナリ_v1.1.md`系 | 03機能一覧（GOL-09廃止）・04画面一覧・06画面仕様（6.1・6.2・6.4・6.8）・08AI連携仕様・10バリデーション方針を改訂（1.1改92） |
| `docs/設計書_データ構造編_ミチナリ_v1.1.md`系 | 03設計方針・04エンティティ関連・5.3目標系（`load_profile`テーブル定義削除）・5.6インデックス定義・06API設計・08ディレクトリ構成を改訂（1.1改88） |
| `docs/設計書_ロジック・プロンプト編_ミチナリ_v1.1.md`系 | 旧5章「負荷係数の解決」を削除（D7）、02記号定義・07日次ノルマの算出・17.2日次報告フィードバック・20検証仕様を改訂（1.1改87） |
| `docs/CODING_RULES.md`・`docs/OPERATIONS/07_デプロイ/7.6_開発環境セットアップ.md` | `goal_service_load_profile.py`・`LoadProfileTab.tsx`を例示に用いていた箇所を訂正 |

### 1.4 変更不要と確認した箇所

| 項目 | 状況 |
| --- | --- |
| 日次ノルマ・残量・現在周回の算出（スケジュール・ガントチャート機能） | 負荷係数を一切参照していなかったため、撤廃による算出ロジックへの影響はない（0.1の調査結果） |
| 全データエクスポート（`backup_service.py`、`DATA_SCHEMA_VERSION`） | `load_profile`はエクスポート対象に含まれていなかったため、スキーマ版数（1.12）への影響はない |

## 2. 完了時点の検証結果（2026-12-30）

- バックエンド：`pytest`全件合格（3057件）、`ruff check .` 0件。
- フロントエンド：`vitest run`全298ファイル・2314件合格、`tsc --noEmit` 0件。
- マイグレーション：`alembic upgrade head`→`downgrade -1`→`upgrade head`が全て成功し、可逆性を確認済み。`alembic check`で`load_profile`関連の新規ドリフトが無いことを確認済み。

## 3. 作業Todo

凡例：`[x]` 完了（本書は実装・テストが完了した後に作成した記録のため、全項目完了済み）。

- [x] マイグレーション`e7cebdebadbd`で`load_profile`テーブルを削除し、`DAILY_FEEDBACK`・`DAILY_FEEDBACK_BRIEF`の既存行を更新
- [x] モデル・スキーマ・サービス・APIから負荷プロファイルCRUDを削除
- [x] AIプロンプト変数`{{load_coefficient}}`と軽減提案の文言を削除・改訂
- [x] カレンダーの補助表示から`LOAD_ADJUSTED`を削除
- [x] `release_smoke.py`の許可リストへ`load_profile`を追加
- [x] フロントエンドのタブ・API型・文言・テストを追従
- [x] 要件定義書・仕様書・データ構造編・ロジック・プロンプト編・CODING_RULES・OPERATIONSを改訂
