# CODING_RULES.md — コーディングルール

本ドキュメントは `dry-reviewer` / `style-reviewer` / `label-checker` エージェントが判定基準として参照する
**唯一の情報源（Single Source of Truth）** です。CLAUDE.md や各エージェント/スキルにはルールの詳細を複製せず、
本ファイルへの参照のみを記載してください（重複記述はDRY違反であり、無駄なトークン消費の原因になります）。

---

## 最重要の2原則

### ① DRYの原則（同じ処理を2箇所に書かない）

同じ処理をコピペすると「片方だけ直して直し忘れる」事故が起きる。共通処理は1つの関数にまとめて呼び出す。

- **判断の目安**: 同じような処理を2回書きそうになったら、コピペ前に「共通関数にできないか」を考え、既に似た処理がないか軽く探す
- **良い実装例**: <!-- 例: src/utils/storage.js の readJSON / writeJSON -->
- 定数・ID・設定値の直書きも対象（値の重複＝ロジックの重複と同じリスク）
- 検出は `dry-reviewer` エージェントが担当

### ② ゼロハードコーディング（画面の文字・値を直接コードに書かない）

ラベルや文言・画面ID等の「コード上の名前」を1箇所にまとめ、そこから参照する。

- 検出は `label-checker` エージェントが担当（対象: ユーザー向け文字列）
- 定数・IDの重複は `dry-reviewer` エージェントが担当（対象: コード上の名前の重複）

**サービス層の例外メッセージ（`raise XxxError("...")` の文字列）は英語で書く**（2026-10-08、
バージョン2.0.0で104+箇所を移行）。画面表示文は例外の型→`code`（`app/api/errors.py`の
`_STATUS_AND_CODE`）→`frontend/src/locales/ja.json`の`errors.<code>`、または型に
`reason`属性がある場合は`errors.reasons.<reason>`で解決し、例外メッセージの文字列自体は
画面に出さない（`frontend/src/api/client.ts`の`apiErrorMessage()`）。英語メッセージは
サーバログと、画面の「詳細」欄に出す任意の技術的補足（`apiErrorDetail`）にのみ使われる。
新しい例外を追加する際も、画面文言が必要なら専用の`code`または`reason`を増やし、
メッセージ文字列自体の翻訳では対応しない。

---

## テストカバレッジ

追加実装・変更を行う場合は、必ずテストコードを実装する。例外処理（想定外エラーのフォールバック等）を除き、
カバレッジ100%を目指す。

- **判断の目安**: 新しい分岐（if/switch/早期return等）を追加したら、その分岐を通るテストケースを追加する
- **除外可**: 例外処理・想定外エラーのフォールバック等、意図的に発生させにくい異常系は対象外としてよい（除外理由をテストのdescribe/コメントに明記する）
- **機械的に計測する**: フロントエンドは `npm run test`（Vitest + v8）が閾値100%未満で失敗する。バックエンドは `pytest --cov` が計測のみを行い、100%の強制は `--cov-fail-under=100` を渡す側で行う（リリースゲート `build_package.run_tests()` と Stop Hook のデプロイチェックが渡している。`pyproject.toml` の `addopts` に入れないのは、部分実行が常に閾値割れで失敗するのを避けるため）。計測対象・除外範囲とその理由は `OPERATIONS.md`「フロントエンドのテストとカバレッジ」、リリース時に実行されるテストは同「リリース時に必ず実行されるテスト」を参照
- **フロントの分岐は `.ts` へ切り出す**: 判定ロジックは純粋関数として `.ts` に置き、コンポーネントは描画と通信に専念させる。`.tsx` も `@testing-library/react` で描画テストを書けるが（環境は jsdom）、分岐を純粋関数側に寄せたほうが検証が速く安定する。「押した結果どう送信されるか」までを守りたいものは `.tsx` 側もテストし、カバレッジ対象に個別追加する
- **バックエンドの実時間レースに注意する**: `threading.Event.wait(interval)` と `while` 条件の組み合わせを、確認間隔を`0`にして高速化したテストで検証すると、停止要求がどちらの分岐（`wait()`が`True`を返す／`while`条件が先に偽になる）で検出されるかが実行のたびに入れ替わり、`--cov-fail-under=100`がまれに失敗する（2026-09-14、`app/desktop/scheduler.py`の`ReminderScheduler._run`で発生）。間隔を短くして高速化する代わりに、①「`wait()`中に確実に`stop()`が届く」ことを保証するテストは間隔を長めに固定する、②「`wait()`を呼ぶ前に条件が偽になる」経路は、`tick()`自体に`stop()`を仕込んでコード構造で順序を固定する、の2つを分けて書く（`backend/tests/test_desktop_scheduler.py`の`TestLifecycle`を参考にする）。実時間の当たり外れに検証を委ねないこと
- 検出は `test-coverage-reviewer` エージェントが担当

### DBマイグレーションのテスト（既存データに対する安全性）

既存テーブルへの列追加・変更を伴うAlembicマイグレーション（`backend/alembic/versions/`）
を追加する場合、そのテーブルに既存データがある状態で当該マイグレーションを適用し、
エラーにならず・データが保持されることを検証するテストを必ず追加する。空のDBに対する
`upgrade head`だけでは検出できない不具合があるため（下記理由）、通常のテストカバレッジ
とは別に明記する。

- **理由**: 2026-08-29、`exam_subject.passing_score_type`列追加マイグレーションが、
  SQLiteのbatch mode（`env.py`の`render_as_batch=True`）でのテーブル再作成時に
  `server_default`を失い、既存行のコピーがNOT NULL制約違反になる不具合を含んだまま
  配布された。既存のテスト（`conftest.py`のセッション単位フィクスチャ）は常に空DBへ
  `upgrade head`するだけで、既存データに対する適用は一度も検証していなかったため
  検出されなかった
- **判断の目安**: 新規テーブルの`create_table`のみのマイグレーションは対象外（コピー元
  データが存在しないため、この種の不具合は起きない）。既存テーブルへの`add_column`/
  `alter_column`等が対象
- **書き方**: `backend/tests/migration_helpers.py`（`upgrade_to`/`drop_alembic_version_table`）
  を使い、対象マイグレーションの1つ前のリビジョンまでDBを構築 → 対象テーブルへ生SQLで
  代表的な行を挿入 → 対象リビジョンへ`upgrade` → エラーが起きないこと・挿入した行が
  保持されていることを検証する（`backend/tests/test_bootstrap.py`の
  `test_upgrade_database_schema_migrates_legacy_unversioned_database_without_data_loss`
  を参考にする）

### タイムスタンプでの並び替え（生成時刻の同時発生対策）

「生成時刻順で最新を取得する」クエリ（`order_by(...generated_at.desc())`）は、
生成時刻カラム（`created_at`/`generated_at`等、`app.models.base.utcnow`由来）**単独**を
ソートキーにしない。必ず主キー（`id`、autoincrement）を第2キーとして加える
（`.order_by(Model.generated_at.desc(), Model.id.desc())`）。

- **理由**: `utcnow()`はマイクロ秒精度だが、短時間で連続生成すると同一マイクロ秒に
  丸まることが実測で確認されている（Phase40、`work_evaluation_service.
  list_evaluation_reports`で発覚。テストがタイミング依存で間欠的に失敗する形で顕在化した）。
  生成時刻カラムが同値の行が複数あるとSQLiteの`ORDER BY`のタイブレークが不定になり、
  再生成直後でも古い版を「最新」として返しうる
- **判断の目安**: 「最新の1件を取得」（`.first()`）または「新しい順に並べて表示」する
  クエリで、同一グレイン（同じ親レコードに対する再生成等）の行を複数回・短時間で
  生成しうる場合に適用する。カレンダー日付・期間キー等、業務上の粒度が既に一意で
  同時発生し得ないキー（例: `week_start_date`、`period_key`）は対象外
- 既に対策済みの前例: `baseline_service.py`・`goal_service.py`の
  `.order_by(PlanBaseline.effective_from.desc(), PlanBaseline.id.desc())`
- **テストの書き方**: 実際のタイミングに依存させず、生成時刻を明示的に同一値へ固定した
  複数行を直接構築して検証する（`backend/tests/test_work_evaluation_service.py`の
  `test_list_evaluation_reports_breaks_generated_at_ties_by_id`を参考にする。
  実時間の当たり外れに検証を委ねないという点で上記「バックエンドの実時間レースに注意する」
  と同じ方針）

---

## 保守性（複雑度）

DRY違反（重複）とは別に、単一のファイル/関数が肥大化・複雑化すること（いわゆるスパゲッティコード）を防ぐ。

- **目安**: 1関数は1画面に収まる程度（大まかな目安として100行以内）、ネストは3階層以内
- **単一責任**: 1つの関数/コンポーネントが担う責務は1つに絞る。「〜と〜をする」関数は分割を検討
- **機械的検知を優先**: 循環的複雑度（cyclomatic complexity）や関数行数の上限は、可能な限りLintルールで機械的に検知する。LLMレビューの主観判断より優先する
- **フロントエンドの設定**: `frontend/.oxlintrc.json` で `max-lines-per-function`（100行。コメント・空行は除外）と `max-depth`（3階層）を**warn**で有効化している。導入時（2026-09-13）に洗い出した超過13件はすべて解消済みで、現在の `npm run lint` は**両ルールとも0件**である。新たに超過を出さないための歯止めとして使う（`warn` のためビルドは止まらないが、0件を維持すること）。テストファイルは `describe` のコールバックが1関数として数えられてしまうため `overrides` で対象外にしている
- **超過を解消するときの手順**: 画面の分割は振る舞いを壊しやすい。`frontend/src/pages/DailyReportPage.tsx` では ①現状の振る舞いを固定する描画テストを先に書く → ②意図的に不具合を注入してテストが落ちることを確認する（落ちなければ網が不十分） → ③分割する、の順で進めた。テストの無いコンポーネントを行数だけを理由に分割しないこと
- **不具合注入は1件ずつ行う**: 複数の不具合をまとめて入れると、互いに打ち消し合ってテストが通ってしまい「網がある」と誤認する（実例: 確認ダイアログを素通りする不具合と、ファイル未選択のガードを外す不具合を同時に入れると、どちらのテストも通った）。1件入れて→落ちることを確認→戻す、を繰り返すこと
- **「落ちないテスト」に注意する**: ミューテーション（TanStack Query）は同期的には走らないため、操作直後に `expect(api).not.toHaveBeenCalled()` を書くと、送信してしまう不具合でも通る。送信の**不**実行を検証する場合は一度待ってから確認すること
- **切り出し先を計測対象から漏らさない**: `features/` 配下へ切り出した `.tsx` はテストから読み込まれるため自動的にカバレッジ計測対象に入る。閾値100%（集計値）を割らないよう、切り出し元と同じ水準まで描画テストで到達させる（詳細は `OPERATIONS.md`「フロントエンドのテストとカバレッジ」）
- 検出は `dry-reviewer` エージェントが重複コードと合わせてレビューする（機械的Lintの補完）

---

## AI通信とトランザクション

データベースはSQLite（単一書き込み）である。AI応答を待つ間に書き込みトランザクションを開いたままにすると、他の書き込み（月次報告・起動時バッチ等）が書き込みロックを取れず「database is locked」で失敗する（2026-10-04実機障害。振り返りバッチが目標1件分約4分間ロックを保持していた）。

- **AI呼び出しの前に、そのセッションへ未確定の業務書き込みを残さない。** 会話行の作成（`ai/conversation.py` の `ensure_conversation`）と通信記録（`ai/orchestration.py` の `send_and_log`）は、それぞれ前後でコミットする。新しいAI呼び出しを追加する場合も、必ず `ensure_conversation` と `send_and_log` を経由する
- **分類と本文などの一体の更新は、AI呼び出しをすべて終えてから一括で書き込み、同じトランザクションでコミットする。** 途中まで確定すると、分類済みの報告が本文へ統合されないまま残るため（振り返りは `recap_generation_service.run_for_goal` のチャンク単位）
- **AI系の短い書き込み区間（会話行の作成・送信後の記帳・後始末）は `app/database.py` の `serialize_writes()` で直列化する。** 個々の区間が短くても、複数のAI機能が並行すると重なるタイミング次第でSQLite自身のbusy_timeout（30秒）を超えて失敗しうるため（2026-10-09実機障害。ヘルプAIアシスタントの質問中に「今日の一言」のAI呼び出しが重なり、取得できていた回答が失われた）。アプリ内ロックで先に待たせることで、この競合自体の発生を減らす。新しい書き込み区間を追加する場合も同様に包む
- **それでも競合した場合は、既に得られたAI応答を失わない。** `send_and_log` の記帳・ログ記録や `help_assistant_service._discard_conversation` の後始末は、ロック競合（`OperationalError`）が起きてもロールバックして処理を継続し、呼び出し元へは正常な結果を返す。これらの処理を `finally` 節から呼ぶ場合、ここで例外を外に出すと呼び出し元の正常な戻り値ごと失われるため、関数内で例外を閉じ込める
- **テスト:** `backend/tests/test_ai_write_lock.py` は、AI呼び出しの瞬間に別接続から書き込みロックを取れることを一時ファイルDBで確かめるほか、`serialize_writes()` の直列化・タイムアウト時の挙動、`send_and_log` のロック競合耐性を検証する。新しいAI経路・新しい書き込み区間を足したら、同様の検証を加えること

---

## 置き場所ルール

| 何を置くか | 置き場所 |
|---|---|
| 画面のラベル・ボタン文言 | `frontend/src/locales/ja.json`。英語は同じキー構造で`en.json`に追加する（キーの片方だけ追加するとテスト`localeKeyUsage.test.ts`が落ちる）。数値により語形が変わる文言（単数/複数）は値を`{ "one": "...", "other": "..." }`の形にする。呼び出し側は`vars`が数値を1つだけ持てば`count`の明示指定は不要（`t.ts`の`resolveCount`がその値を暗黙のcountとして使う）。複数の数値を同時に渡す場合のみ`vars.count`で基準の値を明示する |
| NewtonXへ送る応答言語の指示文（日英i18n対応） | `app_setting`（`ai.language_directive.ja`/`.en`）。`prompt_template`には置かない（設定画面のプロンプトテンプレート一覧が全行を無条件に編集可能として表示するため、意図せず露出する） |
| 画面ID・APIパス等「コード上の名前」 | `backend/app/constants/`、`frontend/src/constants/` |
| キャッシュキー（TanStack Query） | `frontend/src/constants/queryKeys.ts`（取得と無効化が必ず同じキーを指すよう1箇所へ集約。前方一致に依存する組み合わせも同ファイルに明記） |
| 複数画面で使う共通処理 | `backend/app/services/`（業務ロジック）、`frontend/src/hooks/`（フロント共通処理） |
| 複数画面で使う共通部品 | `frontend/src/components/` |
| 閾値・パラメータ | `app_setting` テーブル（画面から変更可能。ソースコードへの直接記述を禁止） |
| プロンプト文面 | `prompt_template` テーブル（画面から変更可能。ソースコードへの直接記述を禁止） |
| 1画面でしか使わない処理・値 | その画面のファイル内でOK（無理に切り出さない） |
| 1ファイルが肥大化・複数カテゴリ（資格試験・読書・仕事等）を1ファイルで扱っている場合 | 共通処理を`<元の名前>_common.py`、カテゴリ固有処理を`<元の名前>_<カテゴリ>.py`（例: `ai_context_common.py`／`ai_context_exam.py`／`ai_context_reading.py`／`ai_context_work.py`）へ分割する。接頭語（`<元の名前>`）は元のファイル名をそのまま使う（`ai_context_service.py`→`ai_context_*`のように末尾の`_service`を省く例もあるが、`record`・`export`のように省くと`app/models/record.py`等の他モジュールと混同する場合は、元のファイル名全体を接頭語にする。例: `record_service_common.py`／`record_service_exam.py`／`record_service_reading.py`／`record_service_work.py`）。`backend/app/services/`配下は既存どおりフラット配置とし、新規サブパッケージ化はしない。公開関数の名前・引数・振る舞いは変えず、全呼び出し元のimportのみ更新する（実装フェーズ分割計画書S01・S02） |
| 1ファイルが肥大化しているが、複数カテゴリの分岐がほとんどの関数内に混在しており上記のカテゴリ別分割が馴染まない場合（例: `goal_service.py`は目標CRUD・状態遷移が中心で、各関数内でカテゴリ分岐を抱える構造） | 処理の段階別に分割する。元のファイル名を残し共通ガード・CRUD等の中心部分を元のファイル名のまま残し（`goal_service.py`）、処理の段階ごとに`<元の名前>_<処理の段階>.py`（例: `goal_service_lifecycle.py`＝状態遷移、`goal_service_load_profile.py`＝負荷プロファイルCRUD）へ分割する。複数の分割先から共通して呼ばれる関数（例: `_append_status_history`は`create_goal`からも直接呼ばれる）は、呼び出し元の分布を確認したうえで元のファイル（中心部分）側に残す（実装フェーズ分割計画書S02） |
| 色・配色（UIリッチ化、明暗・アクセントカラー対応） | `frontend/src/index.css`のセマンティックトークン（`bg-surface`/`text-text-primary`/`bg-accent`等）を使う。`bg-white`・`text-gray-900`・`bg-blue-600`等Tailwind標準パレットの直書きは禁止（ダークモードで背景・文字が同化する不具合の原因になるため）。目標種別バッジ等「意味を持つ固定色」は例外として明暗共通の直書きで良い |
| Web公開サービス（別プロセス・別デプロイ単位として動く新規サブシステム） | リポジトリ直下に新規トップレベルディレクトリ（例: `publish_server/`）を切り、`backend/`とは別の`pyproject.toml`・別の`.venv`（uv管理）・別のAlembic・別のドメイン例外/エラーコード実装を持つ。`backend/app/*`からimportしない（別デプロイ単位のため依存を作らない）。配布物（PyInstaller、`backend/scripts/build_package.py`）には同梱しない（開発Todo_Web公開_v1.0 D-12・D-23・D-24） |
| Web公開ビューア（公開物の閲覧・回答専用フロントエンド、単位3） | リポジトリ直下に新規トップレベルディレクトリ`publish_viewer/`を切る。`publish_server`とは別オリジン（別デプロイ単位）として分離し、`frontend/`の画面コードを直接importしない。配布物（PyInstaller）には同梱しない |
| フロントエンド2プロジェクト間で共有する処理（二重実装の回避、単位3） | npm workspaces（ルート`package.json`の`workspaces`）配下の`packages/<name>/`へ切り出し、両プロジェクトの`package.json`から依存として参照する（`"<name>": "*"`）。元の配置場所には再エクスポートのみのシム（1行）を残し、既存の呼び出し元のimportは変更しない。依存関係のインストールはリポジトリ直下で行う（`OPERATIONS.md`「開発環境セットアップ」参照） |
| Web公開ビューアのビルド済み静的ファイル（publish_serverが同一オリジンで配信する既定構成、単位7・D-30） | `publish_server/static_viewer/`へ配置する。`frontend/dist/`等の他のビルド成果物とは異なり**例外的にコミット対象**とする（publish_serverのホスティング先〈RenderのPython Native Environment〉にNode.js/npmが無く、デプロイ時に現地ビルドできないため）。`publish_server/scripts/build_viewer.py`で生成・更新する |

詳細なディレクトリ構成は設計書 データ構造編 第8章を参照。

---

## 命名規則

| 対象 | 規則 | 例 |
|---|---|---|
| テーブル名 | 単数形スネークケース | `daily_record` |
| 列名 | スネークケース | `amount_completed` |
| APIパス | 複数形ケバブケース | `/api/v1/load-profiles` |
| Pythonモジュール | スネークケース | `quota_service.py` |
| Reactコンポーネント | パスカルケース | `DailyReportForm.tsx` |
| ロケールキー | ドット区切り | `dashboard.todayQuota.title` |
| 設定キー | ドット区切り | `threshold.warning_ratio` |

- 省略しすぎない名前にする（例: `d` より `data`、`data` より `userProfile`）

---

## コメントの書き方

1. ファイル先頭に役割と背景を書く（仕様書の該当番号があれば添える）
2. 専門用語は使う場所でカッコ書きの説明を添える
3. 公開関数には引数・返り値・使用例を書く
4. 「なぜこうしたか」は省略しない（不自然・遠回りに見えるコードほど厚めに。ライブラリ不具合の回避策などが典型例）
5. コードを読めば分かることは最小限でよいが、迷ったら書く方が安全（未経験者基準で判断）

検出は `style-reviewer` エージェントが担当。

---

## 秘密情報の扱い

パスワード・APIキー等は `.env` に書き、コードに直書きしない。`.env` はGit管理対象外。
新しい環境変数を追加したらチームに共有する。

詳細な多層防御の仕組み（Hook / Agent）は CLAUDE.md「コミット前チェック」を参照。
