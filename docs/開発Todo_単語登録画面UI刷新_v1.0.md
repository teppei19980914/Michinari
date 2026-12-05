# 開発Todo：単語帳カード登録画面のUI刷新（手動登録の前面化・一括登録のテンプレート化・書き出し廃止）

**ステータス: 完了（2026-12-05、観点別レビュー対応済み）**

## 0. 背景（2026-12-01 利用者指摘、2026-12-04 全ソースコードのフルスキャンを経て着手）

単語帳タブ（目標詳細「単語帳」タブ、SC-22 6.20.2）の画面が複雑との指摘を受けた。

1. 画面上部に、ユーザーが単語を1件ずつ手動登録できるUIが無い（既存の「カードを追加」ボタンはカード一覧の最下部にあり目立たない）。
2. 一括登録は自由形式のテキスト貼り付け欄のみで、非エンジニアには形式が分かりにくい。あらかじめ列見出し付きのテンプレートファイルをエクスポートし、そこへ記入してインポートする方式にしたい。
3. 「書き出す（タブ区切りテキスト）」ボタンは、登録済みカードをTSVへ書き出す機能（再インポート用途ではない、新規登録には使えない）であり、非エンジニアには扱いにくいため廃止する。

2026-12-01時点の技術検証（本書§1）で実現可否を確認済み。本書は、2026-12-04に実施した全ソースコードのフルスキャンによる影響範囲の再確認（3日間の他機能のマージ〈Web公開PR#158〜161、復習クイズのEXAM限定化〉が対象領域に影響していないことの確認を含む）と、対応方針・作業項目を記録する。

## 1. 全ソースコードのフルスキャン結果（影響範囲の確定）

### 1.1 変更対象の画面・コンポーネント構成

`VocabDeckWordsTab.tsx`（目標詳細「単語帳」タブ本体）が以下を束ねる。

- `VocabDeckAiSection.tsx`：AI連携設定（変更なし）
- `VocabImportExportPanel.tsx`：一括登録（貼り付け）＋書き出し（**本件で全面刷新・`VocabBulkImportPanel.tsx`へ改名**）
- `VocabCardList.tsx`：カード一覧＋末尾に手動追加フォーム（内部の`VocabCardForm`）（**追加フォームを切り出し**）

バックエンドは `backend/app/api/vocab.py`・`backend/app/services/vocab_service.py`・`backend/app/schemas/vocab.py` の一括登録系3エンドポイント（`import-preview`／`import`／`export`）が対応する。`_read_import_records`（[backend/app/services/vocab_service.py:726-738](../backend/app/services/vocab_service.py#L726-L738)）が貼り付け全文を`csv`モジュールでタブ/カンマ自動判定して解析するため、**入力元をテキスト欄からファイルへ変えてもサーバー側の解析・検証・プレビュー・確定ロジックは無改修で流用できる**ことを確認した。

### 1.2 変更対象外であることを確認した箇所

- `AddVocabTermButton.tsx`／`VocabTermFields.tsx`：日次報告画面（`DailyReportViewPage.tsx`）専用の別の手動追加導線（デッキ選択あり、種類分岐なし）。本件の対象画面（単語帳タブ）とは別物であり、変更しない。
- `export_deck`／`GET /vocab-decks/{deck_id}/export`：`publish_local_service.py`・`backup_service.py`・`data.py`等、他のどのサービスからも参照されていない（全文検索で確認）。削除してもWeb公開機能・データ管理機能に影響しない。
- 2026-12-01以降にマージされた他機能（Web公開 PR#158〜161、復習クイズのEXAM限定化）は、`frontend/src/features/vocab/`・`backend/app/api/vocab.py`・`backend/app/services/vocab_service.py`・`backend/app/schemas/vocab.py`・`frontend/src/api/vocab.ts`のいずれも変更しておらず（`git diff --stat`で無差分を確認）、コンフリクトの懸念はない。Web公開機能は単語帳由来の問題を公開対象に含むが、公開の仕組みはカードの内容を読むだけで一括登録・書き出しのAPIを呼ばないため無関係。

### 1.3 ドキュメント上の参照箇所（更新対象）

- 要件定義書：R-171（一括登録・書き出しの原記述）／R-201（書き出しへの言及）／R-206（書き出しの改行対応への言及）
- 仕様書：`docs/仕様書_ミチナリ_v1.1/06_画面仕様/6.20_SC-22_単語帳.md` 6.20.2（一括登録・書き出しの箇条書き、カードを追加の記載位置）
- `CODING_RULES.md`・`OPERATIONS.md`・`README.md`・`INFRASTRUCTURE.md`・`DESIGN.md`相当（設計書）：本件固有の記述なし、変更不要と判断

## 2. 対応方針（決定事項）

| ID | 内容 |
| --- | --- |
| D-01 | 画面最上部に、単語を1件ずつ登録できるトグル式フォームを配置する。既存の`VocabCardForm`（`VocabCardList.tsx`内）をexportし、新設の`VocabCardAddPanel.tsx`から再利用する（CODING_RULES.md①DRYの原則。フォーム本体は複製しない）。`VocabCardList.tsx`からは末尾の追加ボタン・フォームを削除する（命名：当初`VocabCardAddCard.tsx`としたが、style-reviewerレビューで既存の`Card`コンポーネントと紛れる名称と指摘され、同種コンポーネントの`Panel`接尾辞の慣例に合わせ`VocabCardAddPanel.tsx`へ改名、2026-12-05） |
| D-02 | 一括登録の自由形式テキスト貼り付け欄を廃止し、「テンプレートをダウンロード」→Excel等で記入→「ファイルを選んで取り込む」の3手順に変更する。テンプレートの列見出しは既存の項目ラベル（`vocab.deckDetail.termLabel`等）をそのまま再利用し新規文言を増やさない（DRYの原則）。アップロードされたファイルの1行目は見出し行として常に読み飛ばす。読み込んだ本文はサーバーの既存`previewVocabImport`／`confirmVocabImport`へそのまま渡す（バックエンド無改修） |
| D-03 | 既存の「書き出す（タブ区切りテキスト）」機能を、フロントエンド導線・バックエンドAPI（`GET /vocab-decks/{deck_id}/export`）・サービス関数（`vocab_service.export_deck`）・スキーマ（`VocabExportRead`）・関連テストとも全廃する（死蔵コードを残さない） |
| D-04 | テンプレート形式はCSV（UTF-8 BOM付き、Excelでの文字化け対策）を採用する。xlsx化は`openpyxl`等の新規依存追加とPyInstaller配布物のサイズ増を伴うため見送る（利用者確認済み、2026-12-01） |
| D-05 | ファイル名は`VocabImportExportPanel.tsx`→`VocabBulkImportPanel.tsx`へ改名する（「書き出し」を含まない名称にする。CODING_RULES.md命名規則） |
| D-06 | 要件定義書R-171／R-201／R-206の「書き出し」関連の記述を削除・是正し、新規要求事項R-218〜R-220（テンプレート方式の一括登録、手動登録UIの画面最上部配置）を追加する。仕様書6.20.2を改訂する |

## 3. 作業手順

- [x] T-01 バックエンド：`export_deck`（service）・`GET /vocab-decks/{deck_id}/export`（api）・`VocabExportRead`（schema）と関連テストを削除
- [x] T-02 フロントエンド：`VocabCardForm`を`VocabCardList.tsx`からexportし、`VocabCardAddPanel.tsx`を新設（D-01）。`VocabCardList.tsx`・`VocabCardList.test.tsx`の追加UI関連部分を移設
- [x] T-03 フロントエンド：`VocabBulkImportPanel.tsx`を新設（旧`VocabImportExportPanel.tsx`を置き換え）。テンプレート生成・ファイル読み込み・見出し行除去・既存プレビュー/確定フローへの接続（D-02〜D-05）
- [x] T-04 `VocabDeckWordsTab.tsx`の構成変更（手動登録を画面最上部へ）とテスト更新
- [x] T-05 ロケール更新（`ja.json`／`en.json`）：旧文言（`bulkImportPlaceholder*`／`bulkImportPreviewButton`／`exportButton`／`exportCardTypeLabel`）の削除、新規文言の追加
- [x] T-06 `npm run generate:api-types`でOpenAPI型を再生成（手書き禁止、CODING_RULES.md）
- [x] T-07 ドキュメント更新：要件定義書（R-171/201/206是正、R-218〜220追加）・仕様書6.20.2改訂（D-06）
- [x] T-08 バックエンド`ruff check`・`pytest`（カバレッジ100%維持）、フロントエンド`tsc -b`・`vitest`（カバレッジ維持）
- [x] T-09 観点別レビュー（dry-reviewer・style-reviewer・label-checker・test-coverage-reviewer を並列実行、2026-12-05）。検出事項は全件対応済み：命名の一貫性（`VocabCardAddCard`→`VocabCardAddPanel`へ改名、D-01参照）、`CardTypeFilterSelect.tsx`の旧コンポーネント名への言及是正、UTF-8 BOM定数の二重管理是正（`stripVocabImportHeaderRow`が`UTF8_BOM`定数を参照するよう変更）、「取り込む種類」選択の重複配列を`vocabCardFilters.ts`の`VOCAB_CARD_TYPES_WITHOUT_ALL`へ集約（`VocabCardForm`・`VocabBulkImportPanel`の双方で使用）、プレビュー/確定失敗時のトースト表示テストを追加

## 4. 完了条件

- [x] 手動登録UIが単語帳タブの画面最上部から1件ずつ登録できること
- [x] 一括登録がテンプレートファイルのダウンロード→記入→インポートで完結し、自由形式のテキスト貼り付け欄が画面上に存在しないこと
- [x] 「書き出す（タブ区切りテキスト）」機能（画面・API・サービス・スキーマ）が完全に削除されていること
- [x] 既存のプレビュー・確定・重複判定・エラー表示の挙動（用語／シチュエーション双方）が退行していないこと
- [x] バックエンド・フロントエンドのテストが全件合格し、カバレッジが既存水準を維持していること
- [x] 要件定義書・仕様書に変更内容が反映されていること
