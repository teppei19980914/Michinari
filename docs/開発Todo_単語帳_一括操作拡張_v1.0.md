# 開発Todo：単語帳カード一覧・一括登録の一括操作拡張（重複上書き・全選択・一括削除・一括エクスポート）

**ステータス: 実装完了（2026-12-30）。実環境での最終確認は未実施**

## 0. 背景（2026-12-30 利用者依頼）

単語帳タブ（SC-22 6.20.2）に、複数のカードをまとめて扱う機能が不足しているとの指摘を受けた。調査の結果、以下が判明した。

- 一括登録で重複（既存カードと一致）と判定された行は、取り込み対象から除外されるのみで、既存カードの更新手段にはならなかった。
- カード一覧の「チェック」は個別にしか付けられず、全選択は無い。
- 一括物理削除・一括エクスポートの機能自体が存在しない（登録済みカードの書き出し機能は`開発Todo_単語登録画面UI刷新_v1.0`で一度廃止済み、R-220）。

利用者から次の4点の実装依頼があり、システム整合性・デグレの観点で検証のうえ実装した。

1. 一括登録：重複行は確認ダイアログで差分表示のうえ、確定操作で全項目を上書き（新規作成とは別に処理）。
2. カード一覧に全選択機能（絞り込みが掛かっていれば絞り込み後の表示件数のみが対象）。
3. チェックしたカード（無ければ絞り込み中の全件）の一括物理削除（削除前に対象一覧を表示して確認）。
4. チェックしたカード（無ければ絞り込み中の全件）のCSV一括エクスポート。

## 1. 検証・設計判断

| ID | 内容 |
| --- | --- |
| D-01 | 選択状態（全選択・個別選択）は、既存の`is_checked`（チェック）を流用せず、画面内限定の一時的な新規state（永続化しない）として実装する。`is_checked`は①カード一覧の「チェック付きのみ」絞り込み、②AIの日次フィードバック・目標相談への参考用語の優先順位付け、③Web公開のカード同期判定、④出題結果画面の「間違えた用語にまとめてチェックを付ける」ボタンの4箇所で既に意味を持っており、流用すると既存機能と衝突し意図しないデータ変化を招く。利用者には流用可否の判断を委ねられたが、上記のリスクを説明のうえ新規stateとした |
| D-02 | 一括登録の重複上書きは、一致キー（用語／シチュエーションの見出し）を含む全項目を新データで上書きする（利用者の明示選択、全項目上書きが推奨）。上書き対象はデッキのカード数上限（`vocab.deck_max_cards`）の算定に含めない（新規作成の行数のみでカウント） |
| D-03 | 一括削除で「チェックが無い場合にすべて削除する」対象範囲は、フィルターが掛かっていればフィルター後のカード、掛かっていなければ保存されている全カードとする（利用者の明示指示） |
| D-04 | 一括エクスポートはフロントエンドのみで完結させ、新規バックエンドAPIを設けない。カード一覧は既にページングなしで全件を取得済みのため、取得済みのデータからCSVを組み立てれば十分であり、新規エンドポイントによる攻撃面の拡大を避けられる |
| D-05 | 一括削除のエンドポイント（`POST /vocab-decks/{deck_id}/cards/bulk-delete`）は、渡された`card_ids`のいずれか1件でも対象デッキに属さない場合は全体を拒否する（部分削除をしない、IDOR対策）。同様の対象デッキ検証を一括登録の重複上書き（`existing_card_id`）にも追加した |
| D-06 | CSVエクスポートはOWASP CSVインジェクション対策として、セルの先頭が`=`・`+`・`-`・`@`のいずれかの場合に`'`を前置する（`sanitizeCsvFormulaPrefix`、`frontend/src/utils/csv.ts`） |

簡易脅威分析（STRIDE、`.claude/skills/threat-model.md`に沿って実施）：Tampering（他デッキのカードIDを指定した一括削除・重複上書き）はD-05のサーバー側検証で対策済み。Denial of Service（一括削除の行数）は既存のデッキ内カード数上限（`vocab.deck_max_cards`）で事実上制限される。Information Disclosure（CSVエクスポートの内容）は画面に表示済みの自分のデータのみで新規の露出は無い。Spoofing・Repudiation・Elevation of Privilegeはローカル単一利用者のアプリのため対象外。

## 2. 影響範囲（確認結果）

- バックエンド：`backend/app/services/vocab_service.py`（`parse_bulk_import`・`confirm_bulk_import`の重複処理変更、`delete_cards`新設）、`backend/app/services/quiz_service.py`（`delete_questions_for_vocab_cards`新設、複数カード分の出題中問題を一括削除。既存の`delete_questions_for_vocab_card`は変更なし）、`backend/app/schemas/vocab.py`、`backend/app/api/vocab.py`（`bulk-delete`エンドポイント新設）。DBスキーマ・マイグレーションの変更は無い（既存テーブル・既存のON DELETE CASCADEをそのまま利用）。
- フロントエンド：`VocabBulkImportPanel.tsx`（重複差分の表示）、`VocabCardList.tsx`（全選択・一括削除・一括エクスポートのUIと状態管理）、`frontend/src/features/vocab/vocabExport.ts`（新設、CSV組み立て）、`frontend/src/utils/csv.ts`（CSVインジェクション対策の追加）、`frontend/src/api/vocab.ts`、ロケールファイル（`ja.json`・`en.json`）、`frontend/src/types/api.d.ts`（`openapi-typescript`で再生成）。
- Web公開機能（`publish_local_service.py`）：同期判定が都度DBから現在の状態を再構築する方式のため、本件による追加改修は不要と確認した。
- TERM／SITUATIONの2種類は一括登録・一覧とも既存コードが共通で扱っており、本件の4機能とも種類をまたいで横展開済み（追加の作業不要）。

## 3. 作業項目

- [x] バックエンド：一括登録の重複上書き（`VocabImportDuplicate`・`VocabBulkImportResult`・`confirm_bulk_import`改修）
- [x] バックエンド：一括削除（`delete_cards`・`bulk_delete_vocab_cards`エンドポイント）
- [x] バックエンド：重複上書きで内容が変わったカードの出題中問題を削除（`delete_questions_for_vocab_cards`、N+1を避けて一括クエリ）
- [x] バックエンド単体テスト追加（`test_vocab_service.py`・`test_api_vocab.py`・`test_quiz_service.py`、IDOR拒否・デッキ上限算定除外・カスケード削除の確認を含む）
- [x] `openapi-typescript`でのAPI型再生成
- [x] フロントエンド：一括登録の重複差分表示（`VocabImportDuplicateList`）
- [x] フロントエンド：全選択・個別選択・一括削除確認・一括エクスポート（`VocabCardList.tsx`）
- [x] フロントエンド単体テスト追加（`VocabBulkImportPanel.test.tsx`・`VocabCardList.test.tsx`、既存の`findByRole('checkbox')`があいまいになった既存テスト2件の修正を含む）
- [x] ロケールファイル（ja/en）への文言追加
- [x] ドキュメント更新（要件定義書R-221〜R-224、仕様書6.20、設計書 ロジック・プロンプト編30章、本Todo）
- [ ] 実環境（ローカルPC起動）での動作確認（Phase18等の既存の「実環境検証のみ未完了」案件と同様、別セッションでの実施を想定）

## 4. 既知の限定事項

- 一括エクスポートのCSVは用語・シチュエーションを1つの列構成（種類列＋両方の項目）にまとめて出力する。一括登録のテンプレート（種類ごとに列構成が異なる）とは列構成が異なり、そのまま再取り込みする用途は想定していない（カード一覧は両種類が混在して表示され得るため、単一ファイルで書き出す設計とした）。

## 5. 観点別レビュー（2026-12-30、dry-reviewer・style-reviewer・label-checker・injection-reviewer・xss-reviewer・secret-reviewer・performance-reviewer・test-coverage-reviewerを並列実行）

| 観点 | 指摘 | 対応 |
| --- | --- | --- |
| DRY | `quiz_service.delete_questions_for_vocab_card`（既存）と新設`delete_questions_for_vocab_cards`が同じクエリ・削除ロジックを2箇所に持っていた | 単一カード版を複数カード版への委譲（`delete_questions_for_vocab_cards(session, [vocab_card_id])`）に変更し、ロジックを一本化（30.1参照） |
| セキュリティ（CSVインジェクション、xss-reviewer） | `sanitizeCsvFormulaPrefix`（`frontend/src/utils/csv.ts`）が値の先頭1文字のみを検査しており、先頭に空白・タブを挟んだ`=`等（表計算ソフトがトリムしてから数式と解釈しうるバイパス経路）を見逃していた | 正規表現を`/^[=+\-@]/`から`/^\s*[=+\-@]/`に変更。`csv.test.ts`（新規）で空白・タブを挟むケースを含めて単体テストを追加 |
| テストカバレッジ | ①`VocabBulkImportPanel.tsx`の`duplicateFieldDiffs`のSITUATIONカード分岐、②`VocabCardList.tsx`の行選択チェックボックスを外す操作（`toggleSelect`のfalse分岐）が未テストだった | ①SITUATIONカードの重複差分表示テストを追加、②既存テストに選択解除の確認を追記 |
| スタイル（LOW、対応不要） | `vocabExport.ts`にファイル先頭の役割コメントが無い | 同ディレクトリの既存ファイル（`vocabImportTemplate.ts`）も同様の慣習のため許容 |
| パフォーマンス・インジェクション・機密情報 | — | いずれも問題なし |

上記のうちDRY・CSVインジェクション・テストカバレッジの3件は本書公開時点で修正・テスト追加済み。バックエンド全体テスト・フロントエンド全体テスト（lint/tsc含む）を再実行し、回帰が無いことを確認した。
