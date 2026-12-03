# 開発Todo：今日の復習の目標限定・DBロック対策・日次報告チャットの材料化

本書は、以下3点をまとめて対応した開発作業の記録である。作業は `dev/2026-11-26` で行った。

1. **目標の絞り込み・資格試験限定**：「今日の復習」が選択中の目標以外のクイズも出題していた不具合の修正
2. **DBロック対策**：起動時バッチでの復習クイズ生成が、目標単位の一括コミットのために1テーマの失敗で他テーマの生成結果まで失っていた問題の修正
3. **日次報告チャットの材料化**：資格試験の目標で、日次報告チャットの利用者発言を「今日の復習」と「単語帳の登録提案」の材料に含める新規開発

## 0. 決定事項

### 0.1 利用者に確認し、回答を得て確定した事項

| # | 決定 | 値 |
| --- | --- | --- |
| U1 | 判断3：日記が空でもチャットがある日の扱い | 利用者の回答により**recap側も拡張して範囲を広げる**。`recap_service.collect_pending_entries`／`entry_texts`を拡張し、分類・テーマ本文更新・テーマ詳細表示・ナレッジエクスポート（`entry_texts`を経由する箇所すべて）にも日次報告チャットの発言を含める。当初の依頼は「今日の復習」「単語帳の登録提案」の2機能限定だったが、この回答により振り返りテーマ累積（6.1.3）自体の材料も広がることを利用者が承知した上での選択 |
| U2 | 判断4：提案・生成タイミングの前提 | 利用者の回答により**確定済み＝不変という前提で進める（推奨案）**。日次報告が確定（finalize）された後にチャットが追加されることは想定しない。したがって「生成済みならAI呼び出しをスキップする」既存の最適化（D-D3等）を変更する追加の安全策は設けない |

### 0.2 実装上の判断（利用者確認は不要な技術的決定。根拠を併記）

| # | 決定 | 理由 |
| --- | --- | --- |
| D1 | 新規`RecapSourceKind`（例：CHAT）を設けず、既存のDIARY種別へ統合する | チャット専用の種別だと、1日分のチャットを指す安定した`source_id`が無い。`daily_record_id`は目標をまたいで共有されるため、これを`source_id`に使うと`RecapEntry`の`UniqueConstraint("source_kind", "source_id")`が複数目標間で衝突する。DIARY種別は既に`DailyGoalDiary.id`という goal×日付で一意なIDを持つため、ここへ統合する方が変更が小さく安全（新規Alembicマイグレーション不要、`native_enum=False`のため列変更も不要） |
| D2 | 日記が無い（または空の）日でチャットがある場合は、空の`DailyGoalDiary`行を補って作る（`recap_service._synthesize_chat_only_diary_rows`） | 既存の`collect_pending_entries`はDIARY種別の`source_id`を`DailyGoalDiary.id`前提で扱う。フロントエンドは空の日記を送信しない（`buildDiaryEntriesPayload`が空エントリを除外）ため、チャットのみの日はDailyGoalDiary行が存在しない。D1の方式を成立させるには、この行を用意する必要がある |
| D3 | 共通関数は`app/services/exam_chat_text_service.py`に新設し、`collect_user_chat_texts(session, goal_id, start, end) -> dict[date, str]`の1関数のみ公開する | `recap_service`（分類・材料収集）と`vocab_term_suggestion_service`（用語提案）の両方が同じ絞り込み条件（`DAILY_FEEDBACK`／`DAILY_FEEDBACK_BRIEF`、`ChatRole.USER`、`goal_id`一致）を必要とするため1箇所に集約する（CLAUDE.md DRYの原則）。日付範囲で一括取得するバッチ向けの形にし、単発利用（単語帳の用語提案は1日分のみ）は`start=end=record_date`で呼ぶ |
| D4 | 文字数予算は新設しない。連結後の文字列（`material_text`）に既存の`recap.classify_chunk_chars`・`AI_MAX_PROMPT_CHARS`等をそのまま適用する | 判断5。チャット分だけの別予算を設けると、同じ「報告本文」という材料に二重の予算管理が生まれ、CLAUDE.md DRYの原則に反する。連結を本文取得の時点（`entry_texts`・`_get_diary_learned`相当の呼び出し元）で行えば、既存のチャンク化・上限チェックが素通しで効く |
| D5 | 単語帳の用語提案のプロンプト変数名`{{diary_text}}`は変更しない | `prompt_template`のシードは「未登録時のみ投入」であり、既存インストールの本文は更新されない。変数名を変えると、既存インストールの本文プレースホルダーと不整合を起こし置換に失敗する。値（渡す文字列）だけを日記＋チャットの連結済みテキストに変える |
| D6 | 読書目標のテーマでは復習クイズを生成しない（`ThemeQuizGoalCategoryError`を新設） | 「今日の復習は資格試験目標に限る」（本対応の主目的）を反映すると、読書目標のテーマクイズは生成しても出題先が無くなる。起動時バッチ（`quiz_generation_service.run_all`）・手動操作（テーマ詳細ページの「クイズを作る」）の両方で読書目標への生成を拒否し、無駄なAI呼び出し・孤立データを防ぐ。テーマ詳細ページには`RecapThemeDetailRead.can_generate_quiz`を追加し、読書目標ではボタン自体を表示しない |
| D7 | 復習クイズの起動時バッチ（`quiz_generation_service.run_all`）は、目標単位の一括コミットからテーマ単位のコミットへ変更する | DBロック対策（下記1.3）。`recap_generation_service.run_for_goal`は既にチャンク単位でコミットしており、同じ目標の1チャンクの失敗が他チャンクを巻き込まない設計だったが、`quiz_generation_service.run_all`だけが目標単位の一括コミットになっていた（非対称）。テーマ単位に揃えることで、1テーマのAI呼び出し失敗が同じ目標の他テーマの生成結果まで失わないようにする |

## 1. 影響範囲（フルスキャンの結果）

### 1.1 目標の絞り込み・資格試験限定

| 領域 | 対象 | 変更の種類 |
| --- | --- | --- |
| サービス | `app/services/quiz_service.py` | `_ELIGIBLE_CATEGORIES`をEXAM単独へ。`_due_theme_questions`・`_due_vocab_questions`・`get_due_questions`に`goal_id`引数を追加 |
| API | `app/api/quiz.py` | `GET /quiz/today` → `GET /goals/{goal_id}/quiz/today`（目標の絞り込み） |
| スキーマ | `app/schemas/dashboard.py` | `today_quiz_count: int` → `today_quiz_counts: list[GoalQuizCountRead]`（目標ごとの件数。他の目標別項目と同じ設計に統一） |
| API | `app/api/dashboard.py` | `today_quiz_counts`の算出（資格試験の進行中の目標のみ） |
| フロントエンド | `src/api/quiz.ts`・`src/constants/routes.ts`・`src/constants/queryKeys.ts`・`src/pages/QuizPage.tsx`・`src/features/dashboard/QuizTodaySection.tsx`・`src/pages/DashboardPage.tsx` | `goalId`を経由させる一連の変更 |

### 1.2 読書目標への復習クイズ生成の抑止（1.1で判明した横展開漏れ）

| 領域 | 対象 | 変更の種類 |
| --- | --- | --- |
| 例外 | `app/services/exceptions.py` | `ThemeQuizGoalCategoryError`新設 |
| エラー変換 | `app/api/errors.py` | `THEME_QUIZ_GOAL_CATEGORY`（400）を追加 |
| サービス | `app/services/quiz_generation_service.py` | `generate_for_theme`が読書目標のテーマで例外を送出。`run_all`は資格試験の目標のみを対象に |
| スキーマ・API | `app/schemas/recap.py`・`app/api/recap.py` | `RecapThemeDetailRead.can_generate_quiz`追加 |
| フロントエンド | `src/features/recap/RecapThemeEditCard.tsx`・`src/pages/RecapThemeDetailPage.tsx` | `canGenerateQuiz`がfalseのとき「クイズを作る」ボタンを表示しない |

### 1.3 DBロック対策（起動時バッチのコミット粒度）

| 領域 | 対象 | 変更の種類 |
| --- | --- | --- |
| サービス | `app/services/quiz_generation_service.py` | `run_all`を目標単位の一括コミットからテーマ単位のコミットへ変更 |
| 確認のみ | `app/services/recap_generation_service.py`（チャンク単位で既に対応済み）・`app/services/weekly_summary_service.py`（週単位で既に対応済み）・`app/services/vocab_quiz_generation_service.py`（デッキ単位で既に十分に小さい） | 変更不要（既存の粒度で十分と確認） |
| 運用ドキュメント | `docs/OPERATIONS/08_トラブルシューティング.md` | 事象・原因・対処を追記 |

### 1.4 日次報告チャットの材料化

| 領域 | 対象 | 変更の種類 |
| --- | --- | --- |
| 新規サービス | `app/services/exam_chat_text_service.py` | `collect_user_chat_texts`新設 |
| サービス | `app/services/recap_service.py` | `collect_pending_entries`に`_synthesize_chat_only_diary_rows`を追加（資格試験の目標のみ）。`entry_texts`に`_merge_exam_chat_text`を追加 |
| サービス | `app/services/vocab_term_suggestion_service.py` | `generate_suggestions`で日記とチャットを連結した`material_text`を材料にする |
| テストヘルパー | `tests/diary_helpers.py` | `finalize_without_diary`・`add_user_chat`新設 |
| テスト | `tests/test_recap_service.py`・`tests/test_vocab_term_suggestion_service.py`・`tests/test_quiz_generation_service.py` | 日記が空でもチャットがあれば対象に含める／AIの返信・他用途・他目標・旧データ（goal_id=NULL）・読書目標は対象外、の各テストを追加 |
| 設計書 | `17.14_振り返りテーマ累積.md`・`17.15_復習クイズ.md`・`30_単語帳の判定・出題ロジック.md` | 材料化の仕組みを追記 |

### 1.5 確認だけする箇所（変更不要と確認済み）

- `app/services/ai_context_exam.py`：日次フィードバック（`DAILY_FEEDBACK`）直接プロンプトの構築用で、`recap_service`の収集・分類系とは別経路（`RecordState.REPORTED`フィルタのみ使用）。本対応と無関係
- `app/services/publish_snapshot_builder.py`：単語帳由来の`QuizQuestion`（`vocab_card_id`）のみを参照し、テーマ由来（`theme_id`）は対象外。読書目標の生成停止の影響を受けない
- `app/services/daily_feedback_service.py`：チャット絞り込みの絞り込み条件（`daily_record_id`・`purpose`・`goal_id`一致）の参照元。本対応で複製はせず、同じ条件を`exam_chat_text_service`に再実装（モジュールが異なるため直接の呼び出し共有はしない。D3参照）

## 2. 現状のベースライン（開発前、`dev/2026-11-26`）

- 「今日の復習」は`quiz_service.get_due_questions(session, today)`が全目標横断で問題を返し、選択中の目標以外の問題も出題されていた（不具合）
- 対象カテゴリは資格試験・読書の両方だった
- `quiz_generation_service.run_all`は目標単位の一括コミットで、1テーマの失敗が同じ目標の他テーマの生成結果も失っていた（DBロック競合の実機ログで確認）
- 日次報告チャットの発言は、今日の復習・単語帳の登録提案のいずれの材料にも使われていなかった

## 3. 検証の基準

- バックエンド：`ruff check .` → `pytest`（全件）。全てグリーンで確認済み
- フロントエンド：`tsc --noEmit`（型チェック）→ 全テストスイート。全てグリーンで確認済み
- 新規テストの内容：
  - 選択中の目標以外のクイズ・読書目標のクイズが出題されないこと（`test_api_quiz.py`・`test_quiz_service.py`）
  - 読書目標のテーマでは復習クイズを生成しない（手動・起動時バッチ双方、`test_quiz_generation_service.py`・`test_api_quiz.py`・`test_api_recap.py`）
  - 1テーマの生成失敗が同じ目標の他テーマの結果を失わないこと（`test_run_all_one_theme_failure_does_not_roll_back_sibling_themes_of_the_same_goal`）
  - 日記が空でもチャットがあれば今日の復習・単語帳の登録提案の対象になること、日記とチャットが両方あれば連結されること、2件目以降の発言も対象になること
  - AIの返信・他用途の対話（目標相談チャット等）・他目標の発言・`goal_id=NULL`の旧データ・読書目標は対象に含まれないこと
  - 禁止語チェックがチャット側の材料に適用されること（単語帳の登録提案・振り返りテーマ累積の双方、`_merge_exam_chat_text`）
  - 文字数予算（`AI_MAX_PROMPT_CHARS`）がチャットのみの材料でも既存の仕組みで働くこと

## 4. 既知のリスクと今後の課題

- `vocab_quiz_generation_service.run_all`・`weekly_summary_service.run_retroactive_generation`は確認の結果、既にDBロック対策として十分に小さい単位（デッキ単位・週単位）でコミットしている。本対応では変更していない
- `recap_service.entry_texts`の拡張は、テーマ詳細ページの表示・ナレッジエクスポートにもチャット内容が混在する（U1で利用者が承知済み）。エクスポートされる文章に報告チャットの発言が含まれる点は、将来利用者から問い合わせがあれば本書を参照して説明する
- 既存インストールの`prompt_template`（VOCAB_TERM_EXTRACT）の本文は「日記」を前提にした文言のままであり、チャット材料化後も自動更新されない（シードは未登録時のみ投入）。機能的には変数の値が変わるだけで動作に問題はないが、表現の正確さを優先するなら利用者が設定画面から本文を手動で更新する必要がある
- **`{{entries}}`へのnonce区切り非導入（injection-reviewerのレビュー・独立再検証で確認、2026-12-03）**: `RECAP_CLASSIFY`・`RECAP_THEME_BODY`・`QUIZ_GENERATE`の`{{entries}}`／`{{new_entries}}`（`recap_service.entry_texts`が返す本文）に、`QUIZ_GENERATE`の`{{glossary_reference}}`ブロックのようなnonce区切り・防御文言を適用しない方針は、本対応より前から`17.15_復習クイズ.md`17.15.1「受容したリスク」・B-D12で明示的に決定済み（`git log -S`で2026-11-06・11-17の既存コミットと確認）。日次報告チャットの材料化で`{{entries}}`に合流するチャット文について、独立したinjection-reviewerの再検証では「何も変わっていない」ではなく「チャットは日記より指示文混入リスクが高く悪用面はわずかに広がったが、禁止語チェックという比例した補完策と、単一利用者・ローカル運用という脅威モデル上の上限により、総合的な残存リスクは元のMEDIUM評価の範囲内に収まる」と評価された（禁止語チェックは既知の明白なフレーズ約14語のブロックリスト方式で、言い換え・他言語表現への耐性は無い部分的緩和）。また出典検証（`quiz_generation_service._parse_blocks`）による実害遮断はクイズ生成経路（本章）に限られ、`RECAP_CLASSIFY`・`RECAP_THEME_BODY`には同種の検証が無い既存の非対称性がある（日記のみの時点からの既存ギャップ）。nonce区切りの全面導入は、日記本文を含む既存のプロンプト設計全体の方針転換（3つのプロンプトテンプレート・`theme_ai_dispatch.send_theme_scoped_prompt`の改修、既存インストールの`prompt_template`が未登録時シードのみ更新される制約への対応を要する）であり、「今日の復習の資格試験限定・チャット材料化」という本対応の範囲外（対応するなら利用者の了承を得たうえでリスク評価自体の見直しとして別対応）

## 5. 作業記録

- 2026-12-03：目標の絞り込み・資格試験限定を実装（バックエンド・フロントエンドとも）。レビューで読書目標への復習クイズ生成が出題先の無いまま残ることを検出し、`ThemeQuizGoalCategoryError`・`can_generate_quiz`で対応
- 2026-12-03：`quiz_generation_service.run_all`のコミット粒度をテーマ単位へ変更（DBロック対策）。他の起動時バッチ（recap・週次要約・単語帳由来クイズ）は既存の粒度で十分と確認
- 2026-12-03：日次報告チャットの材料化を実装。`exam_chat_text_service`新設、`recap_service`・`vocab_term_suggestion_service`を拡張。バックエンド全件テスト・フロントエンド全件テストがグリーンであることを確認
- 2026-12-03：コミット前レビュー（dry-reviewer・style-reviewer・label-checker・injection-reviewer・test-coverage-reviewer・performance-reviewer）を実施。DRY・命名・ハードコーディングは問題なし。injection-reviewerの指摘を受け、`_merge_exam_chat_text`へ禁止語チェックを追加（チャット文が禁止語を含む日は連結せず読み飛ばす。`{{entries}}`へのnonce区切り非導入自体は17.15.1の既存の受容リスクの継承であり新規対応は不要と確認）。test-coverage-reviewerの指摘を受け、`exam_chat_text_service`に専用テストファイルを追加し空白のみの発言を除外する分岐のテストを追加。`_merge_exam_chat_text`の目標カテゴリ再チェック（`exam_goal_ids`）は、DIARY種別のRecapEntryが資格試験の目標からしか作られない（`record_service_exam.py`・`_synthesize_chat_only_diary_rows`のみが作成元）という既存の不変条件により到達不能なコードと判明したため削除し、カバレッジギャップそのものを解消した。performance-reviewerの指摘でHIGH（`_merge_exam_chat_text`の禁止語チェックがエントリ件数分`ai_forbidden_term`へ再クエリするN+1、2026-11-17確立済みの「ループ外で`list_enabled_forbidden_term_keys`を1回だけ呼ぶ」パターンからの後退）を検出・修正し、回帰テスト（`test_entry_texts_checks_forbidden_terms_once_per_goal_not_per_entry`）を追加。LOW（`_synthesize_chat_only_diary_rows`で新規行ごとに`session.flush()`していた点）も、ループ外で1回のflushにまとめて修正した
- 2026-12-03：マージ（PR #159）後、injection-reviewerの再分類（「既存の受容済みリスクの継承であり新規ギャップではない」）を別のinjection-reviewerで独立再検証。git履歴の裏付けは妥当と確認されたが、「何も変わっていない」という言い切りは、チャットが日記より指示文混入リスクが高いという前提弱化を軽視する過大評価だと判明。severityはMEDIUMのまま維持（単一利用者・ローカル運用という脅威モデル上の上限、禁止語チェックという比例した補完策により）で妥当だが、出典検証（`quiz_generation_service._parse_blocks`）による実害遮断がクイズ生成経路に限られ`RECAP_CLASSIFY`・`RECAP_THEME_BODY`には及ばない既存の非対称性も明記すべきとの指摘を受け、17.14・17.15.1・本書の記述をより正確な表現へ修正した
