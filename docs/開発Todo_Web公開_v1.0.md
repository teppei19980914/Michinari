# 開発Todo：Web公開機能（MVP）v1.0

| 版 | 日付 | 内容 |
| --- | --- | --- |
| v1.0 | 2026-11-28 | 初版（調査・設計・開発Todo作成のみ。ソースコード変更なし） |
| v1.1 | 2026-11-28 | 単位1・単位2のソースコード実装を反映（状況・観点別レビュー結果・変更ファイル一覧を各単位の節に記載。本書自体の決定事項・データモデル・STRIDE分析は変更なし） |
| v1.2 | 2026-11-29 | 単位3のソースコード実装を反映。単位1・2への小さな補強（`holidays_json`・`GET /auth/session`）、npm workspaces新設、`publish_viewer/`新規実装を記載。10章7節（単位5）を「実施する」で確定 |
| v1.3 | 2026-11-29 | 単位4のソースコード実装を反映。D-19（APIトークン保管方式）をDPAPI直接呼び出し（新規依存ゼロ）で確定。セッション中に追加確定した拡張要件「ローカル解答実績のWeb同期」（D-08前提変更、単位1・2・3への補強としてpublish_server・publish_viewerも変更）を反映 |
| v1.4 | 2026-11-30 | 単位5のソースコード実装を反映。`GET /publish/quiz/answers`をアカウント単位（デッキ単位にできない理由あり）で新設。本文に無かった2点をセッション中に決定：(1) 削除済み・差し替え済みの問題への回答は個別スキップ（全体は失敗させない）、(2) PCとWebで同じ問題に回答した場合の適用順は`answered_at`の時系列順に再計算する（割り込みがある場合は全履歴を再生）。フロントエンドに「Web回答を取り込む」ボタンを追加（本文に無かったがUIが必要なため実装） |
| v1.5 | 2026-12-01 | 単位6（横断の最終確認・ドキュメント更新・3.0.0リリース準備）を実施。10章項目10（CRITICAL）を解消：`BIND_HOST`をループバック限定化＋Origin検証ミドルウェア新設（利用者指示「脆弱性は根本から解決」に基づく2段対策）。最終セキュリティレビューでCRITICAL1件・HIGH2件を追加発見し修正（`PATCH /settings`経由のSSRF検証バイパス、DNS解決によるSSRFバイパス、Originヘッダ不正形式での500エラー化）。10章項目3（Dockerfile不要で確定）・項目4（ドメイン未確定のままプレースホルダ記載で確定）を解消。影響範囲一覧と実差分の突き合わせ・横展開確認（対象外データの非混入・差分検知の網羅性）はいずれも問題なし。要件定義書・仕様書・設計書（データ構造編・ロジック・プロンプト編）・技術選定書・ヘルプ本文・README.md・OPERATIONS.md関連文書を更新（単位1〜5実装時には一度も更新されていなかったことが判明したため、本単位で遡及反映）。バージョンを3.0.0へ更新、`docs/release-notes/v3.0.0.md`を作成。詳細は7章単位6節参照 |
| v1.7 | 2026-12-03 | 単位7（公開ビューアの同一オリジン配信化）を追加。実際のRenderデプロイ作業で、単位3の別オリジン構成（独自ドメイン必須）が無料ホスティングのPublic Suffix List登録ドメインでは機能しないことが判明（D-30）。利用者の「ドメイン取得はしない・コストを抑える・セキュリティ最優先」という条件に基づき、publish_server自身が公開ビューアを同一オリジンで配信する構成を既定とした。実機デプロイで判明したSupabase接続（IPv6→Session pooler）・RenderのBuild/Start Command設定の問題も反映 |
| v1.6 | 2026-12-02 | セッション中断（レート制限）からの再開に伴う後続対応。dry/style/test-coverage/dependency-reviewerの再実行により、テスト品質上の指摘HIGH3件・MEDIUM2件を追加発見し修正：(1)`connect_with_existing_account`のSSRF拒否が未検証だった点、(2)DNS複数レコード時の`any()`判定が単一要素モックでしか検証されていなかった点、(3)IPv6ゾーンID手動split処理が実機検証の結果死んだコードだったため削除し`ipaddress`のネイティブ対応へ一本化、(4)`origin_guard`のPATCHメソッド個別テスト欠落、(5)DNS解決モックの呼び出し引数未検証。テストヘルパー`_mock_public_dns`の重複（dry-reviewer指摘）を`tests/publish_local_helpers.py`へ共通化。デグレ確認で本単位と無関係な既存の不具合（`test_api_schedule_revision.py`の日付リテラル依存、実際のカレンダー日付が進んだことで発覚）を発見したが、Web公開機能とは無関係のため修正せず記録のみ |
| v1.8 | 2026-12-05 | 実デプロイで判明した2事象への対応。(1) `publish_client_service.py`の全HTTP呼び出しが固定10秒タイムアウトだったため、Render無料プランのスリープ起動待ち（数十秒）と衝突し、サーバ側は処理を完了しているのにローカル側だけ`PUBLISH_SERVER_UNREACHABLE`（502・ReadTimeout）として失敗表示される不整合が発生（553語のPMP試験単語帳で実際に発生、`michinari.log`で確認）。タイムアウト秒数を`app_setting`（`publish.http_timeout_seconds`、既定60秒）へ外部化し、十分な値に変更。既存の公開処理はupsert前提のため、この修正後に利用者が再度「公開」操作をやり直すだけでローカルの公開状態（`enabled`・`last_published_at`）も実態に追いつく（新規の整合性回復コードは追加していない）。(2) Web公開ビューアの「復習クイズに挑戦する」ボタンが、事前にローカルでAI生成・アップロード済みの問題（`published_quiz_question`）にのみ依存しており、利用者の想定（ローカルの単語帳タブ「出題をはじめる」と同様、公開済み単語から即座に出題する）と異なっていたため、`publish_viewer`側のみの変更で、公開済み単語データ（`GET /view/vocab/{deckId}`）からその場で選択式クイズを生成する方式へ置き換えた（バックエンドAPI変更なし。回答はビューアのローカル状態のみで完結し、サーバへは送信しない）。既存のAI復習クイズ生成・アップロード・回答同期（`PUT /publish/quiz/*`・`GET /publish/quiz/answers`・「Web回答を取り込む」ボタン）はバックエンド側はそのまま残しており、ビューア側が呼ばなくなったことで未使用になった点は別途要判断として記録する |
| v1.9 | 2026-12-06 | 「単位8：常時起動化とDB移行」をTodoとして追加（D-31〜D-39、本文7章）。実運用で判明した3つの課題への対応：(1) 同じRenderワークスペースの別サービス（Defrago）と無料インスタンス時間（750時間/月・ワークスペース共有）を分け合うと枠を超える、(2) Supabase Freeは約1週間アクセスが無いとプロジェクトが一時停止し手動再開が必要、(3) 既存の`GET /health`はDBへ`SELECT 1`する実装のままcron・Renderヘルスチェックの宛先にすると、Neon Free移行後にコンピュートが自動停止できず月100 CU時間の無料枠を使い切る。本リポジトリが`gh repo view`でPublicと確認できたため、GitHub Actions schedule の60日非活動無効化ルール（D-35）が確実に適用される前提に修正。利用者への(a)方針賛否・(b)影響範囲・(c)判断事項・(d)作業手順書の提示に対し、D-33（環境変数2本化）・D-35（外部cron併用）・D-36（データ移行せず作り直す）・D-37（軽量pg_dump追加）・D-39（Supabase削除は動作確認後すぐ）を利用者確認済みとし、11章「利用者作業手順書」を新設。現時点ではソースコード変更なし（公式ドキュメント確認・影響範囲調査・Todo作成・利用者確認のみ。承認後に本書7章単位8・11章に沿って実装する） |
| v1.10 | 2026-12-06 | 単位8のソースコード実装を反映（PR #164で`main`へマージ済み）：`GET /healthz`新設、DB接続プール設定の外部化（`PUBLISH_DB_POOL_*`）、プーリング/直接接続の2環境変数化と`resolve_migration_database_url()`の切り出し（Alembicが使用）、起動維持ワークフロー（`.github/workflows/publish-server-keepalive.yml`）新規作成、`docs/INFRASTRUCTURE.md` v2.1改訂。実装後のdry-reviewer／secret-reviewer／test-coverage-reviewerレビューで発見した指摘を反映：(1) **CRITICAL**（secret-reviewer）：本リポジトリはPublicのため、未作成のバックアップワークフローの設計にGPG対称暗号化（`PUBLISH_BACKUP_PASSPHRASE`）を追加し平文`pg_dump`のartifact保存を回避する方針へ見直し（D-37、6章・11章手順8）。(2) DRY（dry-reviewer）：プール設定のモジュール定数直書きを`Settings`フィールドへ外部化し、Alembicの接続先解決ロジックを`resolve_migration_database_url()`として切り出し重複を解消。(3) テストカバレッジ（test-coverage-reviewer）：上記2点に対する直接テストを追加（このDRY修正分のみで`test_config.py`に3件追加。初回実装分の2件と合わせた`test_config.py`全体の新規数は後述の単位8節の内訳〈計5件〉参照）。11章の利用者作業手順書に、GitHub Actions Secrets登録（バックアップ用）の手順が欠落していたため手順8として追加し、以降を再採番（旧8〜11→新9〜12）。publish_server既存182件＋新規11件＝193件すべて合格、カバレッジ100%。`.github/workflows/publish-server-backup.yml`は自動化ツールの権限判定により本セッションでは作成できず、利用者対応待ち |
| v1.11 | 2026-12-06 | バックアップ設計の最終補強（secret-reviewer再レビューMEDIUM2件反映、PR #167）に続き、単位8の全変更に対し`dry-reviewer`・`test-coverage-reviewer`の最終レビューを実施。(1) DRY（dry-reviewer・MEDIUM）：`/health`・`/healthz`のパス文字列が`app/api/health.py`（ルート定義）と`app/middleware/security_headers.py`（CSP判定）の2箇所に直書きされ、片方だけ変更した場合の追従漏れリスクがあったため、`app/constants/paths.py`に`HEALTH_PATH`・`HEALTHZ_PATH`を追加し両方から参照する形に統一。(2) テストカバレッジ（test-coverage-reviewer・HIGH）：`app/database.py`のプール設定を`Settings`から動的に読む変更（単位8実装時）に`tests/test_database.py`が追従しておらず、`max_overflow`の配線が未検証、かつ既存テストの既定値が「設定を無視して元のハードコード値に戻す誤修正」でも通り続けてしまう穴があったため、`max_overflow`の直接assertと、環境変数で既定値と異なる値を与えて動的反映を確認する新規テストを追加。publish_server既存182件＋新規12件＝194件すべて合格、カバレッジ100%。ソースコードの実質的な変更はパス定数化のみ（挙動変更なし） |
| v1.12 | 2026-12-07 | 前回セッションで自動化ツールの権限判定（Sensitive Information Leakage／Undermining Oversight）により作成できなかった`.github/workflows/publish-server-backup.yml`を、利用者の明示的な指示を受けて新しいセッションで作成。内容はこれまでドキュメントへ提示していたGPG対称暗号化付きの設計のまま（`docker run -e`での接続文字列渡し・`--no-password`オプション・Docker/PostgreSQL公式ドキュメントの引用コメントも含む）。`docs/INFRASTRUCTURE.md` 6章・`docs/開発Todo_Web公開_v1.0.md`（本節・11章手順8）・`docs/OPERATIONS/07_デプロイ/7.7`の「未作成」状態表記をすべて「作成済み」へ更新。これにより単位8のソースコード・ワークフロー実装はすべて完了し、残る作業は利用者によるGitHub Secrets登録・デプロイ・動作確認（11章手順1〜13）のみとなった |
| v1.14 | 2026-12-11 | D-04・D-27の追加改訂を実装。利用者から「PMP試験目標でガントチャートだけ公開されていない」との報告を受けて調査した結果、原因は不具合ではなくUIの不備（GANTT/VOCABが同じ目標名の行として並列表示され判別できない）と判明。これを機に利用者と設計を協議し、(1) D-04改訂：公開機能を**EXAM×ACTIVE限定**に変更（仕事目標・読書目標・非ACTIVEのEXAM目標は候補一覧にすら含めない。境界検証として`PUBLISH_TARGET_NOT_ELIGIBLE`をバックエンドにも新設）、(2) D-27改訂：自動公開停止のトリガーに**一時停止**を追加（ACTIVE限定〈D-04改訂〉と整合させるため）。公開停止は「個別のチェックを外した状態で公開する」操作では発生しないため、個別の「公開停止」ボタンは維持。一時停止・完了・中断いずれも、対象目標にWeb公開中のデータがある場合は確認ダイアログに公開停止＋Web上のデータの物理削除を警告する文言を重ねて表示する（新規共通ロケール`goals.publishCascadeWarning`、一時停止には新規`PauseConfirmModal`を追加）。フロントエンドは目標一覧→目標ごとの詳細設定（ガント・単語帳が既定で両方選択済み）→確認→公開の2階層UIへ再設計（`PublishTargetsSection`・`usePublishTargets`／`usePublishTargetMutations`・`PublishGoalRow`・`publishTargetKey.ts`の`groupTargetsByGoal`等）。本セッション中に発生したインシデント（作業ブランチ`dev/2026-11-11`が`origin/main`から213コミット遅れていたまま放置されていた）を受け、「作業着手前に`origin/main`の最新性を確認し、確認できなければ開発しない」旨をCLAUDE.md・OPERATIONS.mdへ標準ルールとして追記した上で、最新の`main`から本ブランチ（`dev/2026-12-11`）を作り直して本改訂を実装した。影響範囲（`is_work_goal`フィールド除去に伴うフロントエンド型・テストの追従、OpenAPI型再生成、ロケールキー整理）を確認し、backend・frontend双方の既存テストが全件合格することを確認済み（新規テスト追加分を含む）。詳細は6.21（SC-23）参照 |
| v1.13 | 2026-12-07 | 11章手順9（動作確認）の実施中、利用者がログイン情報の登録でWeb接続に失敗する不具合が発生。`michinari.log`の調査により、`backend/app/services/publish_url_validation.py`のSSRF対策（`validate_server_url`）が原因と判明（D-40）。修正をPR #170で`main`へマージ済み。マージ後のコミット前チェックで、本修正とは無関係な既存バグ2件（`test_api_schedule_revision.py`6件・`test_publish_client_service.py`の`ruff F811`重複定義2件、D-41）を発見し、backend全体の`ruff check .`→`pytest`を合格させるため両方修正（固定日付リテラルを動的日付へ統一／重複テストの削除）。11章手順9の実施者（利用者）は本修正後に再度動作確認を行う |
| v1.15 | 2026-12-29 | 利用者から「単語帳の公開が件数上限（600件、現在898件）で失敗する」との報告を受け、調査・設計協議を実施。上限（D-20）はDoS対策として維持しつつ、publish_server側が超過分を複数チャンク（`published_vocab_deck.chunk_index`）へ自動分割保存し、公開ビューアでは1つの統合された単語帳として見せる方針で合意（D-42〜D-44、`/threat-model`スキルによるSTRIDE分析を5章へ反映）。本版時点ではソースコード変更なし（設計のみ、実装は次版で反映）。あわせて`docs/INFRASTRUCTURE.md`の単語帳上限値記載（500件のまま）が実コード（`publish_server/app/config.py`の`max_vocab_cards`、既定600）と乖離していたドキュメント不整合を発見、本版で修正した |
| v1.16 | 2026-12-29 | 単位10（D-42〜D-44）のソースコード実装を反映。publish_server・backend・frontendいずれも全件合格・カバレッジ100%、`ruff check .`合格を確認済み。詳細は7章単位10節参照 |

本書はミチナリ v3.0.0「Web公開機能（MVP）」の実装前調査・設計・開発Todoである。本セッションでは
ソースコード・依存パッケージ・移行ファイルの変更は一切行っていない（調査結果とドキュメント作成のみ）。

## 0. 本書の位置づけと前提

### 0.1 読み込んだ文書（一次情報源）

- `CLAUDE.md`／`docs/CODING_RULES.md`／`docs/OPERATIONS.md`＋`docs/OPERATIONS/`配下全文書
- `docs/技術選定書_ミチナリ_v1.0.md`
- `docs/要件定義書_ミチナリ_v1.1.md`
- `docs/仕様書_ミチナリ_v1.1.md`＋分割フォルダ（`06_画面仕様/6.2_SC-03_目標詳細・編集.md`等）
- `docs/設計書_データ構造編_ミチナリ_v1.1/`配下（`02_技術構成.md`／`05_テーブル定義/5.2〜5.4・5.8`／`06_API設計.md`／`08_ディレクトリ構成.md`／`09_未決事項.md`）
- `docs/開発Todo_スケジュール・ガントチャート_v1.1.md`＋単位1〜4、`開発Todo_単語帳_v1.0.md`、`開発Todo_復習クイズ_v1.0.md`、`開発Todo_エラーのコード化_v1.0.md`（書式調査）
- `backend/app/`・`backend/tests/`・`frontend/src/`の該当ソース（4並列エージェントによるfile:line単位の調査。詳細は各章に引用）
- `argon2-cffi`公式ドキュメント（https://argon2-cffi.readthedocs.io/ ／ PyPI https://pypi.org/project/argon2-cffi 、2026-11時点最新25.1.0・Argon2idを既定とする一次情報源で確認済み）
- `keyring`（PyPI https://pypi.org/project/keyring ）のWindowsバックエンド挙動・PyInstaller同梱時の既知の不具合報告（Web検索、二次情報源。**本書D-19の判断に必要な一次ソース未検証**、単位4着手前に実機で要検証）

### 0.2 本書の構成

系統A（親文書＋単位分割型、`開発Todo_スケジュール・ガントチャート_v1.1.md`）の構成に倣い、決定事項（D-ID）・データモデル・STRIDE分析を先に固定し、単位1〜6の詳細を1ファイルにまとめる（分割ファイル化はしない。単位ごとの実装時に本書該当章を入力として進める）。

---

## 1. 目的とMVPの範囲

資格試験・読書等の目標でローカル（Windows）作成したガントチャート・単語帳・問題の一部を、本人がボタンで「公開」すると、インターネット経由でPC以外（スマホ等）から閲覧・回答できるようにする。複数人が使う前提とし、利用者ごとに公開先アカウントを分ける。

| 対象 | Web側でできること | Web側でできないこと |
| --- | --- | --- |
| ガントチャート | 閲覧のみ | 作成・編集（ローカルのみ） |
| 単語帳 | 閲覧のみ | 作成・追加・編集（ローカルのみ） |
| 問題（単語帳由来のみ） | 閲覧・回答（正誤・解説が返る） | 作成・追加・編集（ローカルのみ）、出題間隔の進行（MVPでは進めない） |

役割分担：サーバ（ホスティング・DB・ドメイン・TLS・秘密情報投入）の構築は利用者本人。Claude Codeはアプリ（ローカル公開機能＋Web公開サービスのコード）を開発し、サーバ構築者向け環境変数・構成・デプロイ手順を文書化する（付録A）。インフラ作成作業そのものは行わない。

---

## 2. 決定事項一覧（D-ID）

| ID | 決定事項 | 根拠・備考 |
| --- | --- | --- |
| D-01 | 公開対象はローカルの選択済みデータの**スナップショット（コピー）**のみ。日次報告・目標相談・`ai_log`・PAT・振り返り（テーマ）由来の問題は送らない | 利用者決定事項 |
| D-02 | Web側からNewtonXを一切呼ばない。問題はローカルで生成済みのものだけを公開。PATはPCの外に出さない | 利用者決定事項 |
| D-03 | 公開する問題は`quiz_question.vocab_card_id`が入っている行のみ。`theme_id`由来は対象外 | `app/models/quiz.py:28-31`のCHECK制約`ck_quiz_question_single_source`で両カラムは排他的（`(theme_id IS NOT NULL) <> (vocab_card_id IS NOT NULL)`）であることを確認済み。`vocab_card_id IS NOT NULL`で一意に絞り込める |
| D-04 | ~~ガントは目標単位で公開対象を選ぶ。仕事目標は既定で対象外、選ぶと注意文を表示~~ → **2026-12-11利用者確認済み（単位9）：公開機能を資格試験（EXAM）かつ進行中（ACTIVE）の目標に限定する。仕事目標・読書目標・非ACTIVEのEXAM目標は選択肢にすら出さない（候補一覧から完全除外）。社外に見せる想定の無い業務情報を誤って選べる状態そのものがリスクであるとの利用者判断による** | 利用者決定事項。改訂の経緯は単位9節参照 |
| D-05 | 祝日の土日色分け算出は「同じロジックを二重実装しない」を最優先。曜日（土日）判定と色分け合成（`computeDayTypeRuns`）はフロント側で、公開ビューアも同じ関数を再利用する（`packages/schedule-gantt-shared/`、単位3実装）。**祝日の個別日付は、当初「公開ビューアがローカルと同じ`GET /holidays`相当を叩く」としていたが、publish_serverには祝日データの取得元が無いため実現できないと単位3着手時に判明し、公開時にスナップショットへ同梱する方式へ変更した**（`published_gantt_snapshot.holidays_json`、2026-11-29利用者確認済み） | バックエンド・フロントエンド両エージェントの調査で一致（曜日判定部分）。祝日データの持たせ方は単位3着手時に変更 |
| D-06 | Webは閲覧・回答専用。**Web画面上でガントチャート・単語帳の内容を編集する機能は作らない**（双方向同期なしの意味は編集UIを作らないことであり、解答実績のデータ連携を禁じるものではない。2026-11-29利用者確認済み、単位4拡張着手時に誤解を解消） | 利用者決定事項 |
| D-07 | 正誤判定はpublish_serverで実施。回答前のレスポンスに正解番号・解説を含めない | 利用者決定事項。単位2のテストで情報漏洩チェックを必須化 |
| D-08 | Web回答はpublish_serverに履歴記録（一意ID・回答日時・元の問題ID）。~~ローカル取込は単位5（任意）。MVPではWeb上で出題間隔を進めない~~ → **2026-11-29利用者確認済み（単位4拡張）：出題間隔の自動進行（次回出題日の更新）は行わない方針は変更しないが、ローカルの解答実績（正誤件数）もWebの表示に反映する（新規）。ローカル→Web方向の解答実績アップロードを単位4で追加実装した（`PUT /publish/quiz/{local_deck_id}/answers`）。Web→ローカル取込は単位5（実施する、10章7節）のまま** | 利用者決定事項。前提変更の経緯は単位4節参照 |
| D-09 | Webの「今日」はサーバが返す論理日を使う（クライアント側で論理日を判断しない） | CLAUDE.md規約。既存ローカルAPI`GET /records/today`と同じ設計思想をpublish_server側にも用意 |
| D-10 | ローカルから公開を止めると、サーバ上の該当データを削除する | 利用者決定事項 |
| D-11 | 共有リンクはMVP対象外。ただしテーブル設計だけ用意（公開物ごと・有効期限・取り消し・権限つき） | 利用者決定事項。3章データモデルで`share_link`テーブルを設計のみ先行させる |
| D-12 | 新規トップレベルディレクトリ`publish_server/`に配置 | **既存`CODING_RULES.md`置き場所ルール表には新規トップレベルディレクトリの言及なし（確認済み・要追記、単位1タスク）** |
| D-13 | 技術はPython 3.12 / FastAPI / SQLAlchemy 2.0 / Alembic、DBはPostgreSQLを初期案。接続先・秘密情報は環境変数 | 利用者決定事項 |
| D-14 | ~~Web画面は既存frontendの部品（ガント表示・ロケール）を再利用できる構成で、別エントリとしてビルドしサーバが配信する~~ → **2026-11-29利用者確認済み（単位3着手時AskUserQuestion）：新規トップレベルディレクトリ`publish_viewer/`として実装し、publish_serverとは別オリジンの静的サイトとして分離デプロイする（サーバによる配信ではない）。既存部品の再利用はnpm workspaces（`packages/schedule-gantt-shared/`）経由に変更した（ロケールは独立デプロイを優先し複製）** | `frontend/vite.config.ts`は単一エントリーのみのため、別エントリー方式ではなく新規パッケージ方式を採用した |
| D-15 | DockerfileをWeb公開サービス専用に置いてよいかは**要確認**（10章） | CLAUDE.md「Dockerは使わない」はデスクトップ配布（PyInstaller前提）の既存ルールで、publish_serverはサーバ側コンポーネントで配布方式が異なる。ルールの上書きに相当するため利用者確認必須 |
| D-16 | Web公開アカウントは1人1つ。ローカルの「公開」画面で初回にID・パスワードを設定してアカウントを作る | 利用者決定事項 |
| D-17 | パスワードはArgon2idでハッシュ化。ログイン試行回数制限と一時ロックを入れる | `argon2-cffi`公式ドキュメントでArgon2idを既定とすることを確認済み（0.1節）。具体的な回数・ロック時間は要確認（7章） |
| D-18 | セッションはCookieにHttpOnly・Secure・SameSiteを付与。状態変更リクエストにCSRF対策。CSPを設定 | 利用者決定事項。具体的な実装ライブラリ・フラグ名は単位1着手時にFastAPI/Starlette公式ドキュメントで確認してから選定する（本セッションでは未検証、CLAUDE.md情報源信頼性ルール） |
| D-19 | ローカルアプリはパスワードを保存しない。公開用APIトークンはサーバ側（ローカルPC側）に保管し、ブラウザの記憶領域には置かない。~~保管方式は**要確認**（10章）~~ → **2026-11-29確定：`keyring`+`pywin32`は不採用。Windows DPAPI（`CryptProtectData`/`CryptUnprotectData`、`crypt32.dll`）を`ctypes`で直接呼ぶ（`backend/app/services/publish_token_storage.py`）。新規サードパーティ依存ゼロのため、PyInstaller同梱時の`NoKeyringError`リスクも無い。フラグ`CRYPTPROTECT_UI_FORBIDDEN`の値（0x1）はWindows 10 SDKヘッダ（`Windows Kits/10/Include/10.0.26100.0/um/dpapi.h:135`、公式一次ソース）で確認済み。実機検証済み：開発機でのラウンドトリップ、および実際にPyInstallerで最小構成を凍結した実行ファイル（`sys.frozen=True`環境）でのラウンドトリップの両方を確認した** | 既存のNewtonX PATは`newtonx_adk/config.py`の実装確認により`~/.newtonx/config.json`へ**平文**保存（暗号化なし、Windows資格情報マネージャー未使用）であることを確認済み。`設計書_データ構造編_ミチナリ_v1.1/05_テーブル定義/5.8_認証情報の保管.md`によれば**v1.0ではOS資格情報ストアへ保管する方針だったが、v1.1で開発キット一本化に変更**した経緯がある（二重管理による不整合を避けるため）。本機能はNewtonXとは無関係の独自トークンのため、同じ制約は無い |
| D-20 | 公開APIで受け取るデータにサイズ・件数・文字数の上限を設ける。値はpublish_server側設定に外部化 | 既存の`app_setting`は閾値外部化の既存パターン（`設計書_データ構造編_ミチナリ_v1.1/05_テーブル定義/5.2_設定・マスタ系.md`）だが、publish_serverはローカルDBと別プロセスのため**ローカル`app_setting`を直接参照できない**。publish_server側に同じ思想の設定機構（環境変数＋DBテーブル）を新設する（単位1）。初期値案は7章 |
| D-21 | すべての取得・回答処理をログイン中のアカウントに限定する（他人のIDを指定しても見えない） | 利用者決定事項。既存ローカルAPIは単一利用者前提で認可境界が無い（`06_API設計.md`6.4「既存エンドポイント全てが無認証」）ため、**publish_serverは既存コードに存在しない認可機構をゼロから設計する**必要がある |
| D-22 | バージョンはメジャーを上げて3.0.0として公開する | 利用者決定事項。`backend/pyproject.toml`（現在2.12.0）・`frontend/package.json`（現在0.0.0、要確認）を単位6で更新 |
| D-23 | publish_serverのDBは既存ローカルSQLiteと完全に別（別プロセス・別エンジン）。既存のSQLite `PRAGMA foreign_keys=ON`依存のCASCADE機構は引き継がず、PostgreSQL側で個別にON DELETE CASCADEを設計する | バックエンド調査で確認：既存`Goal`モデルは`vocab_deck`/`vocab_card`/`quiz_question`/`schedule_revision_proposal`へのORM relationshipが無く、カスケードはSQLite接続ごとの`PRAGMA foreign_keys=ON`（`app/database.py:73`）のみに依存する設計 |
| D-24 | publish_server側のエラーコード体系は、既存`app/api/errors.py`の`_STATUS_AND_CODE`パターン（ドメイン例外→HTTPステータス・コードへの一元変換）と同じ設計思想で、**別実装として**新設する（publish_serverは別ディレクトリ配置のため既存モジュールを直接importしない） | CODING_RULES.md「サービス層でのHTTP例外送出禁止」の方針をpublish_serverにも適用 |
| D-25 | 公開ビューアの画面文言は既存`frontend/src/locales/ja.json`の命名パターン（`<機能>.<画面>.<項目>`）に従い新規キー（`publish.*`等）を追加。`en.json`にも同時追加 | 既存命名規則（`CODING_RULES.md`「命名規則」表）の横展開 |
| D-26 | publish_server用APIにも`openapi-typescript`による型自動生成を適用する | 既存の`generate:api-types`スクリプト（`frontend/package.json:13-14`）と同じ仕組みをpublish_server用に新設 |
| D-27 | ~~目標の削除・アーカイブが公開済みデータに連動するかは要確認（既定は非連動＝利用者が明示的に「公開停止」する）~~ → **2026-11-29利用者確認済み：削除（物理削除）・完了（CLOSED_WITH_RESULT）・中断（CLOSED_WITHOUT_RESULT）の3つは連動して公開停止する。アーカイブ（論理削除）は連動しない。** 削除は履歴を残さない（ローカルの元データ自体が消え復元できないため、削除確認ダイアログで明示的に警告する）。完了・中断・手動停止の3経路は軽量な履行ログ（`publish_unpublish_history`）を残す（スナップショット本体は保存せず、再公開時は現在のローカルデータから作り直す）。→ **2026-12-11利用者確認済み（単位9、D-04改訂に伴う追加）：一時停止（PAUSED）も連動して公開停止する（履行ログを残す。理由はGOAL_PAUSED）。PAUSEDはACTIVEではない状態であり、公開対象はEXAM×ACTIVE限定〈D-04改訂〉のため整合させる必要がある。削除・完了・中断・一時停止のいずれも、対象目標にWeb公開中のデータがある場合は確認ダイアログに「公開を停止し、Web上のデータも完全に削除される。再開・再公開すれば再度公開できる」旨の警告を重ねて表示する** | 7章「未確定事項」参照。具体的な実装は単位4・単位9節参照 |
| D-28 | 単語帳デッキ単体の削除（目標自体は削除しない、`DELETE /vocab-decks/{deck_id}`）でも、そのデッキに紐づくVOCAB公開対象を連動して公開停止する | `publish_target.local_id`（deck_id）にはFK制約を付けていない（GANTT/VOCABで参照先テーブルが異なるため）ため、目標の物理削除時のON DELETE CASCADEには乗らない。単位4実装レビュー時に発覚した設計漏れ（孤立した`publish_target`行が残り続ける不具合）への対応として追加した |
| D-29 | ローカルの解答実績（単語帳由来の問題のみ、D-03と同じ対象）をpublish_serverへアップロードし、Web側の表示（正誤件数）に反映する機能を追加する（「同期」ボタン） | 2026-11-29利用者確認済み。D-08・10章7節の前提変更に伴う追加。`quiz_answer_record.local_question_id`・`published_quiz_question.local_question_id`は元から単位5のローカル取込用に用意されていたキーで、対称的にローカル→Web方向でも同じキーで実現できた（作り直し不要）。ローカルの`QuizAnswerLog`は選択した選択肢（`chosen_index`）を保存していないため、アップロード時に正解/不正解から再構成する（正解時は`correct_choice_index`、不正解時は`(correct_choice_index + 1) % 4`。Web側は正誤件数の集計表示にしか使わないため実害がない簡略化） |
| D-30 | 公開ビューアは**既定でpublish_server自身が同一オリジンで配信する**（単位3時点の「別オリジンの静的サイトとして分離デプロイする」構成〈D-14〉は、独自ドメインを持つ利用者向けの代替構成として維持する） | 2026-12-02実際のデプロイ作業で判明・利用者確認済み。D-14の別オリジン構成は、publish_serverのセッションCookieが`SameSite=Strict`（D-18）であるため、両者が同一の登録可能ドメイン（eTLD+1）の別サブドメインである必要があった。しかし無料ホスティング（Render等）の既定ドメイン（`*.onrender.com`等）はPublic Suffix Listに登録されており、同じ親ドメイン配下でも別サイト扱いになるため、**独自ドメインを持たない利用者はログイン後の閲覧・回答が一切できなかった**（ログイン自体は成功するが、後続のCookie送信がSameSite=Strictによりブロックされ401になる）。利用者から「ドメイン取得はしない・コストは極力かけない・セキュリティは最優先」という条件が示されたため、同一オリジン配信（追加コスト・ドメイン不要）を既定の構成として単位7で追加した |
| D-31 | 既存`GET /health`（DBへ`SELECT 1`する実装、`publish_server/app/api/health.py:14-23`）はデプロイ後確認用としてそのまま残す。別に、DBへアクセスしない軽量な起動維持・死活監視専用の`GET /healthz`を新設する。Renderのヘルスチェックパス・起動維持cronの宛先はいずれも`/healthz`に変更する | 2026-12-06 利用者方針。根拠：既存`/health`を宛先にすると、cron・ヘルスチェックのアクセスのたびにNeonのコンピュートが起動し、scale to zeroが働かなくなる（[Neon公式](https://neon.com/docs/introduction/scale-to-zero)で5分アイドル後に停止する挙動を確認済み）。`/healthz`も認証不要とするが、内部情報（DB状態・バージョン等）を返さない固定レスポンスとする |
| D-32 | `publish_server/app/database.py`のSQLAlchemyエンジン作成（19-32行目、現状プール設定なし＝デフォルトQueuePool）に、`pool_size=2`・`max_overflow=3`・`pool_pre_ping=True`・`pool_recycle=280`を追加する | Defrago（`src/study_python/gtd/web/database.py`）でNeon Free運用済みの設定を踏襲。Neonのscale to zeroは既定5分アイドルで発生し（[Neon公式](https://neon.com/docs/introduction/scale-to-zero)）、アプリ側がアイドル接続を保持し続けると停止を妨げる懸念があるため、5分より短い280秒で接続を切り直す。この相関について現時点でNeon公式ドキュメントに直接の明記は無い（要確認、Defragoの実績値に基づく経験的対策である旨を10章に記録） |
| D-33 | アプリ本体（publish_server起動時の接続）はNeonのプーリング接続（`-pooler`付きホスト名）を使う。Alembicマイグレーション（`alembic/env.py`、既存`NullPool`）は直接接続を使う。~~環境変数を1本のままにするか2本に分けるかは要確認~~ → **2026-12-06利用者確認済み：環境変数を2本に分ける（`PUBLISH_DATABASE_URL`＝プーリング接続・`PUBLISH_DATABASE_URL_DIRECT`＝直接接続）** | [Neon公式](https://neon.com/docs/connect/connection-pooling)："Use a pooled connection by default."、スキーママイグレーションとpg_dump/pg_restoreは直接接続を推奨。Alembic個別の言及はドキュメントに無く、一般のマイグレーション指針を適用した（一次ソース未検証） |
| D-34 | DBをSupabaseからNeon（Freeプラン）へ移行する。既存のNeonプロジェクト「mindflow」（Defrago用）とは別に、ミチナリ専用の新規プロジェクトを作る | 利用者決定事項。理由：Supabase Freeは約1週間アクセスが無いと一時停止し手動再開が必要（[Supabase公式](https://supabase.com/docs/guides/platform/free-project-pausing)）だが、Neon Freeはアイドル時に自動停止（scale to zero）してもアクセスがあれば自動で再起動し、手動操作が不要 |
| D-35 | 常時起動の維持は、GitHub Actionsのscheduleトリガー（`*/5 * * * *`、宛先は`/healthz`、D-31）を第一候補とする。本リポジトリ（`teppei19980914/Michinari`）は**Public**であり（`gh repo view`で確認済み）、60日間動きが無いとscheduleワークフローが自動的に無効化されるルールが確実に適用されるため（[GitHub公式](https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows#schedule)）、~~外部cronサービスを併用するかは要確認~~ → **2026-12-06利用者確認済み：外部cronサービス（cron-job.org等）を併用する** | GitHub公式ドキュメントでは、schedule実行は高負荷時に遅延・ドロップされ得ると明記されているが具体的な分数の記載はなかった（Defragoのワークフローコメントにある「最大15分程度」は一次ソース未検証、経験則） |
| D-36 | ~~既存データ（Supabase上の実データ）の移行要否は利用者確認事項~~ → **2026-12-06利用者確認済み：実データは少ない/無いため移行は行わず、Neon側に新規にスキーマだけ作成し、各利用者が再度「公開」操作をやり直す** | 利用者決定事項 |
| D-37 | Neonの履行保持（history window）はFreeプランで6時間（[Neon公式](https://neon.com/docs/introduction/plans)）。`quiz_answer_record`等、publish_server側にしか存在しないデータ（ローカルへは一方向取込のみ、`fetch_quiz_answers`）について、~~バックアップ方針は要確認~~ → **2026-12-06利用者確認済み：GitHub Actionsによる軽量な定期`pg_dump`を追加する**。→ **2026-12-06secret-reviewer指摘反映：本リポジトリはPublicのため、`pg_dump`出力は平文のままartifact保存せず、GPG対称暗号化（`PUBLISH_BACKUP_PASSPHRASE`）した上で保存する（11章手順8）** | 利用者決定事項 |
| D-38 | 問題発生時にSupabaseへ戻す手順（環境変数のロールバック含む）を整備し、11章手順書に明記する | 利用者決定事項に基づく安全策。D-39の削除タイミングはこの手順が機能する間に限る（11章参照） |
| D-39 | 新環境（Neon・`/healthz`・起動維持cron）の安定稼働を利用者が確認した後に、元のSupabaseプロジェクトを削除する。~~削除のタイミング・判断基準は要確認~~ → **2026-12-06利用者確認済み：移行直後（11章手順9の動作確認が通った直後）に削除する**。D-38のロールバック手順は、この削除より前の時点でのみ有効（削除後は新規Supabaseプロジェクトの再作成が必要になる） | 利用者決定事項 |
| D-40 | 11章手順9の実機動作確認中、IPv6専用ネットワーク（DNS64リゾルバがRender等IPv4専用ホストへの経路をRFC 6052 Well-Known Prefix〔`64:ff9b::/96`〕のIPv4埋め込みIPv6アドレスとして合成する環境）から接続すると、`validate_server_url`のSSRF対策が正規の公開IPv4ホストを内部アドレスと誤認し拒否していた。埋め込まれた末尾32bitのIPv4アドレスを取り出して同じ基準で再判定するよう`backend/app/services/publish_url_validation.py`を修正（PR #170） | [RFC 6052](https://www.rfc-editor.org/rfc/rfc6052) §3.1、[Python公式`ipaddress.IPv6Address.is_reserved`](https://docs.python.org/3/library/ipaddress.html#ipaddress.IPv6Address.is_reserved)。実機で`nslookup`により`64:ff9b::d818:3912`等がRenderの実アドレス`216.24.57.18`等を指すことを確認済み |
| D-41 | デグレ確認で、本単位（単位8）・D-40とは無関係な既存の不具合2件を発見。Stop Hookのコミット前チェック（CLAUDE.md「デプロイチェック」：backend全体の`ruff check .`→`pytest`）が通らない状態だったため、**両方修正した**：(1) `tests/test_api_schedule_revision.py`の6件が失敗 — 原因は`2026-12-01`〜`2026-12-15`の固定日付リテラルが、`NOT_STARTED`行の「新しい予定開始日は本日以降」制約（`app/services/schedule_revision_service.py`の`_invalid_planned_date_reason`）に対し、実際のカレンダー日付（2026-12-07）が追いついたことで過去日と判定され失敗していた。同ファイル内に既に記録されていた過去の同種の不具合（PR #148）と同じ原因・同じ対策で、`dt.date.today()`基準の動的な日付（`_ITEM_START_ISO`等）へ統一し解消。(2) `tests/test_publish_client_service.py`の289〜298行目と301〜332行目に同一の2テストが丸ごと重複しており（`ruff check .`の`F811`で検出）、後者（`timeout_seconds`引数が欠落した古い実装）が前者を上書きして実行され失敗していた。後者（古い重複）を削除し解消。修正後：backend全体`ruff check .`合格、対象2ファイルのpytest全件合格、OSVスキャン問題なし（backend全体pytestの最終確認は実行中、結果判明後に追記） | 原因はいずれも`git worktree`で`origin/main`単体を検証し、本PR（#170）以前から存在する既存バグであることを確認済み |
| D-42 | 単語帳デッキが`max_vocab_cards`件（既定600、D-20）を超える場合、ローカル側のデッキ構造・アップロードI/F（1回のPUTで全カード送信）は変更せず、publish_server側が受信したカードを上限件数ごとに複数チャンク行（`published_vocab_deck.chunk_index`列を新設）へ分割保存する。公開ビューアでは利用者から分割が見えないよう、一覧・閲覧・出題・回答のすべてでチャンクを`local_deck_id`単位に横断統合して1つの単語帳として扱う | 利用者決定事項（2026-12-29）。ローカル側のデッキ構造は2026-11-26マイグレーション（`f9acb1463cf0_consolidate_vocab_decks_per_goal.py`）で「1目標（EXAM）=1デッキ」に統一済みのため、分割を機に再分割可能な構造へ戻すことはしない方針とした |
| D-43 | 正答率・弱点判定の集計キーを`vocab_deck_snapshot_id`（チャンク行ID単位）から`account_id + local_card_id`へ変更する | 利用者決定事項（2026-12-29）。既存は`PublishedVocabAnswerRecord.vocab_deck_snapshot_id`経由でチャンク行（FK）に一意に紐づく集計だったが、D-42によりカードが属するチャンク行は再公開のたびに変わりうるため、集計基準をカード単位（アカウント内で一意）に変更し、再公開でカードがチャンクを移動しても回答実績の集計が壊れないようにする |
| D-44 | 分割保存（D-42）は1回のPUTリクエストにつき1つのDBトランザクションで完結させ、途中で失敗した場合は何もコミットしない。ローカル側（backend）が複数回に分けてPUTする設計は採らない | 利用者からの「公開処理中にエラーが発生した場合のロールバック設計」の確認を受けて決定（2026-12-29）。既存の`publish_targets`（対象ごとの逐次PUT、失敗時は即中断するがそれまでに成功した対象はサーバに残る既存の挙動）とは別次元の話で、単語帳1件のアップロード内部の原子性を担保するための決定 |

---

## 3. データモデル設計（publish_server・新規）

スナップショット方式（D-01）に基づき、既存ローカルテーブルの列を参照しつつ、publish_server独自のテーブルとして設計する（下記は初期案。実装時にSQLAlchemy 2.0・Alembic・選定したPostgreSQLドライバの公式ドキュメントで構文を確認してから確定する＝本セッションでは未検証）。

| テーブル | 主な列 | 備考 |
| --- | --- | --- |
| `publish_account` | id(PK) / username(UNIQUE) / password_hash(Argon2id) / failed_login_count / locked_until / created_at / updated_at | 1アカウント=1利用者（D-16） |
| `publish_api_token` | id(PK) / account_id(FK→publish_account, CASCADE) / token_hash(SHA-256等) / created_at / revoked_at(NULL可) / last_used_at | 平文トークンは発行時のみ返す。保存はハッシュのみ |
| `publish_session` | id(PK, セッショントークンのハッシュ) / account_id(FK, CASCADE) / csrf_token / created_at / expires_at / last_seen_at | Cookieに入れる値はこのidに対応する乱数（D-18） |
| `published_gantt_snapshot` | id(PK) / account_id(FK, CASCADE) / local_goal_id / goal_name / items_json / columns_json / cells_json / holidays_json / published_at / updated_at | `schedule_item`/`schedule_column`/`schedule_cell`相当の内容をJSONでスナップショット。`holidays_json`は公開範囲に含まれる祝日の個別日付（単位3で追加。当初はD-05で「祝日データ自体は含めず公開ビューア側で既存`GET /holidays`相当を叩く」としていたが、publish_serverに祝日データの取得元が無いため単位3着手時に変更した） |
| `published_vocab_deck` | id(PK) / account_id(FK, CASCADE) / local_deck_id / deck_name / cards_json / published_at / updated_at | `vocab_card`の`card_type`別フィールド流用規則（`backend/app/models/vocab.py:62-75`相当）を踏襲してJSON化 |
| `published_quiz_question` | id(PK) / account_id(FK, CASCADE) / local_question_id / vocab_deck_snapshot_id(FK) / question_text / choices_json / correct_choice_index / explanation / published_at | `correct_choice_index`・`explanation`は回答完了まで応答に含めない（D-07、API層で制御） |
| `quiz_answer_record` | id(PK, 一意ID) / account_id(FK, CASCADE) / question_id(FK→published_quiz_question) / chosen_index / is_correct / answered_at / client_answer_uuid(重複送信対策) | ローカル取込（単位5）時の照合キーとして`local_question_id`・`answered_at`を使う |
| `share_link`（**MVP範囲外・テーブル設計のみ**） | id(PK) / account_id(FK, CASCADE) / target_type(GANTT/VOCAB/QUIZ) / target_id / token_hash / expires_at(NULL可) / revoked_at(NULL可) / permission(VIEW/ANSWER) / created_at | D-11。実装（API・画面）は本MVPに含めない |

既存ローカルDB側の変更は**無い**（`app_setting`に公開サーバURL等の接続設定キーのみ追加。D-20の上限値はpublish_server側設定のため、ローカル`app_setting`には追加しない）。

---

## 4. API設計（概要）

| 区分 | エンドポイント（案） | 認証 | 備考 |
| --- | --- | --- | --- |
| ローカル→公開API | `PUT /api/v1/publish/gantt/{local_goal_id}` 等、種別ごとに差し替え（アップロード=全置換） | APIトークン（Bearer） | D-20の上限超過は400系＋専用コード |
| ローカル→公開API | `DELETE /api/v1/publish/{type}/{local_id}` | APIトークン | 公開停止（D-10）。該当データを即削除 |
| ブラウザ→一覧・閲覧 | `GET /api/v1/view/goals`、`GET /api/v1/view/gantt/{id}` 等 | セッションCookie | account_idで常にフィルタ（D-21） |
| ブラウザ→回答 | `POST /api/v1/view/quiz/{id}/answer` | セッションCookie＋CSRFトークン | 応答に`is_correct`・`explanation`を初めて含める（D-07） |
| 認証 | `POST /api/v1/auth/account`（作成）／`POST /api/v1/auth/login`／`POST /api/v1/auth/logout` | - / セッション | ログイン試行制限（D-17） |
| 今日の論理日 | `GET /api/v1/today` | セッションCookie | D-09。既存ローカルAPI`GET /records/today`と同じ設計思想 |
| ヘルスチェック | `GET /health` | 無し | 単位1 |

---

## 5. 脅威分析（STRIDE、`/threat-model`スキルに基づく）

対象：ローカル→公開API、ブラウザ→閲覧・回答API、アカウント作成、ログイン、トークン失効、公開停止。

| フロー | 脅威種別 | 具体的脅威 | 対策 | 対応方針 | 実装箇所（予定） |
| --- | --- | --- | --- | --- | --- |
| ローカル→公開API | S なりすまし | 漏洩したAPIトークンでの不正アップロード | トークンはハッシュ保存・失効可能、ログへ平文出力しない、TLS必須（サーバ構築者） | Mitigate | `publish_server/app/api/publish.py`／`token_service.py` |
| ローカル→公開API | T 改ざん | 通信経路上でのスナップショット改ざん（MITM） | TLS必須（Transfer：サーバ構築者）、サーバ側で受信後にスキーマ検証 | Mitigate/Transfer | デプロイ手順（付録A） |
| ローカル→公開API | D サービス停止 | 巨大ペイロード送信によるリソース枯渇 | サイズ・件数・文字数上限（D-20）、リクエストボディサイズ制限 | Mitigate | `publish_server/app/api/publish.py` |
| ローカル→公開API | I 情報漏洩 | `theme_id`由来の問題や機微な学習記録が誤って送信される | D-03のフィルタをクライアントだけでなくサーバ側でも二重検証（`vocab_card_id`必須チェック） | Mitigate | `publish_service.py` |
| ブラウザ→閲覧・回答API | S なりすまし | セッションCookie盗難によるハイジャック | HttpOnly/Secure/SameSite、TLS必須 | Mitigate | `publish_server/app/api/auth.py` |
| ブラウザ→閲覧・回答API | T 改ざん | CSRFによる意図しない回答送信・公開停止操作 | 状態変更リクエストにCSRFトークン必須 | Mitigate | 全POST/PUT/DELETEエンドポイント |
| ブラウザ→閲覧・回答API | I 情報漏洩 | 回答前レスポンスに正解番号・解説が含まれる設計ミス | 回答前後でレスポンススキーマを分離し、専用テストで固定（D-07） | Mitigate | `publish_server/app/schemas/quiz.py` |
| ブラウザ→閲覧・回答API | E 権限昇格 | 他アカウントのID推測による閲覧・回答 | 全クエリにaccount_idフィルタを必須化（D-21）。IDの推測困難性も検討 | Mitigate | `view_service.py`／`answer_service.py` |
| ブラウザ→閲覧・回答API | D サービス停止 | 大量回答リクエストによるDB肥大化 | レート制限、回答の冪等性制御（`client_answer_uuid`） | Mitigate | `answer_service.py` |
| アカウント作成 | S なりすまし | ユーザー名列挙攻撃 | 重複確認のレスポンスタイミング差を抑える | Mitigate | `account_service.py` |
| アカウント作成 | R 否認 | 作成記録が残らない | `created_at`記録（監査ログの拡充はMVP範囲外） | Accept | - |
| ログイン | S なりすまし | ブルートフォース・クレデンシャルスタッフィング | 試行回数制限＋一時ロック（D-17） | Mitigate | `account_service.py` |
| ログイン | I 情報漏洩 | エラーメッセージからユーザー存在有無が判別可能 | 「ユーザー名またはパスワードが正しくありません」に統一 | Mitigate | `api/auth.py` |
| トークン失効 | S なりすまし | 失効後もキャッシュされたトークンで操作継続 | 都度DBルックアップ（ハッシュ比較）、即時反映 | Mitigate | `token_service.py` |
| トークン失効 | R 否認 | 失効操作の記録が無い | `revoked_at`記録 | Mitigate | `token_service.py` |
| 公開停止 | T 改ざん | 停止操作後もデータが残存し復元されるリスク | 停止時に該当データを即時削除（D-10）、トランザクション境界を明確化 | Mitigate | `publish_service.py` |
| 公開停止 | D サービス停止 | 削除中の再公開によるレースコンディション | アカウント単位の直列化（既存ローカル`serialize_writes`パターンを参考に検討） | Mitigate | `publish_service.py` |
| ローカル→公開API（単語帳分割保存、D-42） | T 改ざん | クライアントが`chunk_index`を指定できると、既存チャンクの意図しない上書き・欠番が起こる | `chunk_index`はAPIリクエストスキーマに含めず、サーバ側が受信したカード配列の順序から機械的に採番する | Mitigate | `publish_server/app/schemas/vocab.py`／`publish_service.py` |
| ローカル→公開API（単語帳分割保存、D-42・D-44） | T／D 改ざん・サービス停止 | 分割保存の途中で例外が発生し、一部チャンクのみ更新された壊れた状態がコミットされる | 全チャンクのadd/update/delete操作をまとめてから1回の`db.commit()`で確定し、例外時は何もコミットしない設計を徹底、専用テストで固定 | Mitigate | `publish_service.py` |
| ブラウザ→閲覧API（単語帳統合表示、D-42） | E 権限昇格 | 複数チャンクをlocal_deck_id単位に横断統合するクエリで`account_id`条件を書き漏らすと、他アカウントの同一`local_deck_id`／`local_card_id`を持つデータが混入する | 全クエリに`account_id ==`を必須条件として明記し、他アカウントの同一IDが混入しないことを専用テストで固定（D-21の踏襲） | Mitigate | `view_service.py` |
| ブラウザ→回答API（単語帳統合表示、D-42） | E 権限昇格 | `local_deck_id`＋`local_card_id`から実際のチャンク行を解決する新ロジックで、`account_id`検証を欠いたまま検索すると他アカウントのカードに回答を記録できてしまう | チャンク解決は必ず`account_id`で絞り込んだ上で行い、該当なしは`VocabCardNotFoundError`（既存IDOR対策パターンの踏襲） | Mitigate | `answer_service.py` |
| ブラウザ→閲覧API（正答率集計方式変更、D-43） | I 情報漏洩 | 集計キーを`account_id + local_card_id`へ変更した際に`account_id`条件を欠くと、他アカウントの回答ログ（`local_card_id`はアカウントをまたいで数値が衝突しうる）が自分の正答率計算に混入する | 集計クエリは必ず`PublishedVocabAnswerRecord.account_id == account.id`を含める。他アカウントの同一`local_card_id`の回答が混ざらないことを専用テストで固定 | Mitigate | `vocab_card_filter_service.py` |
| ローカル→公開API（再公開によるチャンク削減、D-42） | I 情報漏洩（学習データの意図しない喪失） | 再公開でカード数が減りチャンク数も減ると、削除される旧チャンク行にON DELETE CASCADEで紐づく回答記録が物理削除される | 正答率集計（D-43）は`local_card_id`ベースのため残存カードの統計には影響しないが、削除されたチャンクに属していた回答行自体は消える旨をヘルプ本文に明記する | Accept（文書化） |
| 全体 | E 権限昇格 | publish_server DBの管理者権限とアプリ用接続権限の分離不足 | 最小権限のDBユーザーを使う（サーバ構築者の責務） | Transfer | 付録A |

---

## 6. 影響範囲表（既存コードへの影響）

### 6.1 CASCADE・既存削除経路（バックエンド調査結果の要約）

| 項目 | file:line | 内容 |
| --- | --- | --- |
| `Goal`モデル | `backend/app/models/goal.py:92-100` | `vocab_deck`/`vocab_card`/`quiz_question`/`schedule_revision_proposal`へのORM relationshipは無い。DB層CASCADEのみに依存 |
| スケジュール系CASCADE | `backend/app/models/schedule.py:39,57,81,99,102,117` | `goal_id`等すべて`ondelete="CASCADE"` |
| スケジュール改訂CASCADE | `backend/app/models/schedule_revision.py:40,70,73` | CASCADE設定済みだが、**goal削除時のカスケードを検証するテストが見当たらない**（リスク） |
| quiz排他制約 | `backend/app/models/quiz.py:28-31` | `ck_quiz_question_single_source`（D-03の根拠） |
| goal削除カスケードテスト | `backend/tests/test_goal_service.py:596-646` | vocab_deck/vocab_card/quiz_question/quiz_answer_logのカスケードを実機検証済み |
| スケジュールCASCADEテスト | `backend/tests/test_models_crud.py:609-657` | goal_schedule/schedule_item/schedule_column/schedule_cell/schedule_item_historyを検証済み |
| SQLite FK有効化 | `backend/app/database.py:73` | `PRAGMA foreign_keys = ON`を接続ごとに実行。これが無いと既存CASCADEは効かない（publish_server側はPostgreSQLのため直接の影響は無いが、**ローカル側で公開対象を読む際の接続もこの前提に乗っていることを確認する**） |
| 単語帳削除 | `backend/app/services/vocab_service.py:158-160,452-454` | `delete_deck`/`delete_card`はDB CASCADE依存のシンプルな削除 |
| カード編集時のクイズ削除 | `backend/app/api/vocab.py:282-288`、`backend/app/services/quiz_service.py:139-150` | カード内容変更時は`delete_questions_for_vocab_card`で旧クイズを削除 |
| クイズ「作り直す」 | `backend/app/services/quiz_generation_service.py:157-160`、`quiz_service.py:153-166` | `regenerate_for_theme`は未出題分のみ削除（`only_unanswered=True`） |
| テーマ再構築 | `backend/app/services/recap_generation_service.py:130-147` | `rebuild_theme`はquiz_questionを削除しない（本文のみ更新） |
| スケジュール改訂承認 | `backend/app/services/schedule_revision_service.py:608-760` | `decide()`がstale判定・不正日付判定を行い承認/却下を記録 |

### 6.2 バックアップ・エクスポート/インポート

- `backend/app/services/backup_service.py:180-186` `_ordered_table_names()` — `Base.metadata.sorted_tables`を動的取得（特定テーブルのハードコードなし）。公開対象9テーブルは自然に含まれる
- `import_all_data()`（232-266行）は全削除→全INSERTを単一トランザクションで実施。**新規に追加するpublish関連のローカル側テーブル（秘密情報を除く）をエクスポート対象に含めるかはD-27・7章で要確認**
- `backend/app/main.py:192-197` `upgrade_database_schema()`時の安全退避コピー（`create_safety_copy`）はSQLiteファイルコピー方式のため、**publish_server側PostgreSQLには直接関係しない**（別途`pg_dump`等が必要、付録A）

### 6.3 起動処理・設定・エラーコード・配布

| 項目 | file:line | 内容 |
| --- | --- | --- |
| 起動処理 | `backend/app/main.py:210-233,354-384` | `lifespan`→`bootstrap_database`。publish接続設定は既存の`run_all`初期データ投入と同じ仕組み（`app_setting`）に乗せられる |
| 設定API | `backend/app/api/settings.py:67-92` | `GET/PATCH /settings`。公開サーバURL等のローカル設定キーをここに追加 |
| エラーコード | `backend/app/api/errors.py:51-110` | `_STATUS_AND_CODE`。publish_server側は別実装（D-24） |
| client_logs | `backend/app/api/client_logs.py:24-46` | ログインジェクション対策済み（`_sanitize_single_line`）。publish_server側でも同様の対策が必要 |
| PyInstaller同梱 | `backend/Michinari.spec:8-9`、`backend/scripts/build_package.py` | 新規依存（例：D-19でpywin32を採用する場合）を追加する際は同梱設定の見直しが必要 |
| フロントエンドビルド | `backend/app/main.py:81-89`、`backend/app/constants/bundle.py`、`backend/scripts/build_package.py:566-568,602-603` | 単一`frontend_dist`前提。公開ビューア用の別ビルドを同梱する場合は定数・同梱パスの追加が必要（単位3・4） |

### 6.4 フロントエンド既存実装

| 項目 | file:line | 内容 |
| --- | --- | --- |
| 祝日・曜日判定 | `frontend/src/features/schedule/scheduleGanttGeometry.ts:108-154` | `computeDayTypeRuns()`。D-05で公開ビューアも再利用する前提 |
| openapi-typescript | `frontend/package.json:13-14` | `generate:api-types`。publish_server用に同様のスクリプトを新設（D-26） |
| ロケール構造 | `frontend/src/locales/ja.json`（vocab例:1879-1944行、quiz例:1863-1878行） | `<機能>.<画面>.<項目>`パターン（D-25） |
| Vite単一エントリー | `frontend/vite.config.ts`（全164行、複数エントリー設定なし） | D-14の根拠 |
| エラー表示共通化 | `frontend/src/api/client.ts:31-87` | `ApiError`/`apiErrorMessage`/`apiErrorDetail`。publish_server用クライアントも同じパターンを踏襲 |
| ブラウザ記憶領域 | 全文検索済み | 認証情報の書き込みは無し（表示設定のみ`localStorage`使用）。公開ビューアも同方針を踏襲 |

### 6.5 主なリスク（確認済み・要対応）

1. `schedule_revision_proposal`系のgoal削除カスケードにテストが無い（6.1参照）。ガント公開対象には影響するため、単位1〜4着手前に追加するか要検討
2. NewtonX PATが平文保存されている現状に対し、本機能の新規トークンは同じ轍を踏まない設計にする（D-19）
3. `quiz_question.explanation`等、AI生成の学習記録由来の内容が意図せず露出するリスク（D-03で`vocab_card_id`由来のみに限定することで対応済みだが、サーバ側二重検証が必要）
4. `vocab_card.card_type`による列の意味の違い（TERM/SITUATION）を公開APIが誤って解釈するリスク（既存`vocab_service`のロジックを参照・共有する）
5. 新規トップレベルディレクトリ`publish_server/`の置き場所ルールが`CODING_RULES.md`に未整備（単位1で追記）

---

## 7. 開発単位

各単位の実装時は、本書該当章（D-ID・データモデル・STRIDE・影響範囲表）を入力として進める。

### 単位1：Web公開サービスの基盤

**状況（2026-11-28 実装完了）**：下記の変更ファイル一覧どおり実装済み。`publish_server/`配下で
`uv run pytest --cov-fail-under=100`が82件全テスト合格・カバレッジ100%（行・分岐とも）、
`ruff format --check`／`ruff check`も通過。既存`backend/`は無変更で、`uv run pytest`が
2951件合格（既知の`test_desktop_tray`断続フレーク1件を除く、記憶`test_desktop_tray_intermittent_flake`
参照、本変更とは無関係）。単位2以降（公開API・閲覧/回答API等）は未着手。

**観点別レビュー（auth/injection/secret/dependency/dry/style/test-coverage-reviewer、2026-11-28
並列実行）の結果と対応**：

| 指摘元 | 重大度 | 内容 | 対応 |
| --- | --- | --- | --- |
| auth-reviewer | CRITICAL | ログインロック中（423 ACCOUNT_LOCKED）と不在ユーザー（401）で応答が区別でき、ユーザー名列挙のオラクルになっていた | 修正済み：ロック中も`InvalidCredentialsError`（401・INVALID_CREDENTIALS）に統一し、`AccountLockedError`自体を削除した |
| auth-reviewer | HIGH | ロック解除後も`failed_login_count`がリセットされず、15分おきに1回失敗を送るだけで対象アカウントを恒久的にロックし続けられた（永続DoS） | 修正済み：ロック期間が過ぎた時点でカウンタも解除する（`_release_expired_lock`） |
| auth-reviewer / secret-reviewer / test-coverage-reviewer | MEDIUM | CSRFトークンの比較が非定数時間（`!=`） | 修正済み：`secrets.compare_digest`に変更 |
| auth-reviewer | HIGH（受容） | アカウント作成APIがユーザー名重複を400で直接返すため列挙オラクルになる | **対応せず受容**：STRIDE分析5章「アカウント作成」の対策はタイミング平準化のみと明記されており、実装はこれに合致する。D-16によりこのAPIは主にローカルアプリ（単位4）から呼ばれる想定 |
| auth-reviewer | HIGH（保留） | ログイン・登録ともIPベースのレート制限が無い（アカウント単位ロックのみ） | **単位1では対応せず**：付録A・INFRASTRUCTURE.mdの前提どおり、Render等のリバースプロキシ層でのレート制限に委ねる方針とする。アプリ層追加（`slowapi`等）が必要か単位2着手前に要確認 |
| secret-reviewer | HIGH | `session_secret`が未使用の死んだ設定値で、存在しない`validate_for_production`をdocstringが参照 | 修正済み：セッション・CSRFとも署名不要（DB側ハッシュ照合のみ）な設計のため`session_secret`・`is_production_like`を削除。INFRASTRUCTURE.mdから該当環境変数を削除 |
| secret-reviewer | MEDIUM | 未分類例外ハンドラがDB接続例外の生メッセージ（接続情報を含みうる）をログに残す可能性 | 修正済み：`SQLAlchemyError`専用ハンドラを追加し、型名のみをログに残す（`exc_info`を使わない） |
| dry-reviewer | HIGH | `_hash_token`が`session_service.py`と`token_service.py`に同一実装で重複 | 修正済み：`app/services/token_hashing.py`へ共通化 |
| style-reviewer | MEDIUM | `validate_username`/`validate_password`/`create_session`にdocstringが無い、`_ph`という省略名 | 修正済み：docstring追加、`_ph`→`_password_hasher`に改名 |
| test-coverage-reviewer | HIGH | Unicode正規化（NFC/NFD）の相互変換が実際に同一パスワードとして扱われることが未検証 | 修正済み：NFC作成→NFDログイン・NFD作成→NFCログインの両方向テストを追加 |
| test-coverage-reviewer | MEDIUM | `ensure_utc`のaware分岐が統合テスト経由では実質到達しない可能性 | 修正済み：`ensure_utc`の両分岐を直接検証する単体テストを追加 |
| test-coverage-reviewer | LOW | ロック解除後の再試行許可がAPI層（Cookie発行まで）で未検証 | 修正済み：API経由のロック解除テストを追加 |
| （副次的発見） | — | テスト用DBのAlembic移行（`fileConfig`の`disable_existing_loggers`既定True）が全ロガーを無効化し、以後`caplog`が何も捕捉できなくなっていた（backend/app/desktop/logging_setup.pyの`preserve_logging_state`と同根の問題） | 修正済み：`tests/conftest.py`に同趣旨の退避処理を追加（テスト専用、publish_server独自実装） |

**概要**：構成、DB設計、移行、アカウント作成・ログイン・ログアウト、APIトークン、ヘルスチェック、セキュリティヘッダ。

**変更ファイル一覧（新規）**
- `publish_server/pyproject.toml`、`publish_server/app/main.py`（FastAPI app、lifespan、セキュリティヘッダ・CSPミドルウェア）
- `publish_server/app/database.py`（PostgreSQL接続、SQLAlchemy 2.0 engine/session）
- `publish_server/alembic/`（初期migration：`publish_account`/`publish_api_token`/`publish_session`/`share_link`）
- `publish_server/app/models/account.py,token.py,session.py,share_link.py`
- `publish_server/app/services/account_service.py`（アカウント作成、Argon2idハッシュ化、試行回数制限、ロック）
- `publish_server/app/services/token_service.py`（発行・失効・ハッシュ検証）
- `publish_server/app/api/auth.py`、`publish_server/app/api/health.py`、`publish_server/app/api/errors.py`（D-24）
- `publish_server/tests/`一式
- `docs/CODING_RULES.md`（新規トップレベルディレクトリの置き場所ルール追記、D-12）
- `docs/開発Todo_Web公開_v1.0.md`付録A→`docs/INFRASTRUCTURE.md`新規作成（骨子のみ、最終化は単位6）

**テスト観点**
- 正常系：アカウント作成→ログイン→セッションCookie発行→ログアウト。ヘルスチェック200
- 異常系：重複ユーザー名でのアカウント作成エラー、存在しないユーザー／誤パスワードでのログイン失敗
- 認可境界：（単位1ではセッションのアカウント間分離のみ確認。閲覧APIの境界は単位2）
- 不正入力：ユーザー名/パスワードへのSQLi・XSSペイロード、巨大文字列、Unicode正規化
- 認証突破試行：ログイン試行回数制限・ロック中の再試行拒否・ロック解除後の再試行許可、CSRFトークン無しの状態変更リクエスト拒否、セッションCookie属性（HttpOnly/Secure/SameSite）確認

**完了条件**：上記テスト全通過、カバレッジ100%（例外処理除く）、`ruff check`通過、依存追加時は`dependency-reviewer`でOSV上CRITICAL/HIGH無し

**デグレ確認項目**：既存`backend/`に対する変更が無く、既存`pytest`（backend）が全件通過すること

---

### 単位2：公開API・閲覧/回答API

**状況（2026-11-28 実装完了）**：下記の変更ファイル一覧どおり実装済み。`publish_server/`配下で
`uv run pytest --cov-fail-under=100`が144件全テスト合格・カバレッジ100%（行・分岐とも）、
`ruff format --check`／`ruff check`も通過。既存`backend/`は無変更（本単位の変更対象外）。

**概要**：スナップショットの受信・差し替え・公開停止と、閲覧・回答API（ガント・単語帳・問題）、サーバ側正誤判定、回答履歴記録。

**設計上の補足決定（本書の記述からの具体化）**
- アップロードは種別ごとにローカル側ID単位の`PUT`（`/publish/gantt/{local_goal_id}`／
  `/publish/vocab/{local_deck_id}`／`/publish/quiz/{local_deck_id}`）。ガント・単語帳は
  upsert（同一local_goal_id／local_deck_idで上書き、行は維持）。問題のみ、差し替え時に
  既存行を全削除してから再作成する（`published_quiz_question`は`sqlite_autoincrement=True`
  でrowid再利用を防止し、差し替え後は旧IDが必ず無効化される）
- 問題は単語帳デッキのスナップショット（`vocab_deck_snapshot_id`）に従属するため、単語帳が
  未公開の状態で問題だけをアップロードすると`VOCAB_DECK_NOT_PUBLISHED`（400）
- D-20の上限値（10章6節で確定済み）はpublish_server側設定として`PUBLISH_MAX_SNAPSHOT_BYTES`
  ／`PUBLISH_MAX_VOCAB_CARDS`／`PUBLISH_MAX_QUIZ_QUESTIONS`／`PUBLISH_MAX_FIELD_CHARS`の
  4環境変数に実装（`docs/INFRASTRUCTURE.md`反映済み）。文字数上限はpydantic
  `Field(max_length=...)`、件数・バイト数上限はサービス層で検証し、いずれも400＋専用コード
- 「今日」（D-09）はpublish_server側で新規に`PUBLISH_TODAY_BOUNDARY_HOUR`（既定0、UTC）を
  設定可能にした。ローカル側`app_setting`の境界時刻設定とは別管理（別プロセス・複数利用者
  共有のため）
- リクエストボディサイズの事前防御（413）は、FastAPI/Starlette一次サポートの`max_body_size`
  機構（`starlette.middleware.body_limit.RequestBodyLimitMiddleware`、`app/main.py`の
  `FastAPI(max_body_size=...)`）を使う。実際の受信バイト数で判定するため`Content-Length`
  ヘッダに依存せず、`Transfer-Encoding: chunked`でも迂回できない（自前のASGI実装を最初に
  試みたがFastAPI本体の例外変換と衝突したため撤回した経緯は`app/middleware/
  body_size_limit.py`のdocstring参照）。正確な上限判定・専用エラーコードは依然サービス層の
  `_check_snapshot_size`が担う
- 問題のアップロード（`QuizQuestionIn`）には`local_card_id`（ローカル側`quiz_question.
  vocab_card_id`）を必須フィールドとして追加し、サーバ側で同じ単語帳デッキのカード一覧
  （`cards_json`）に実在するかを検証する（D-03・STRIDE分析5章「ローカル→公開API」I:情報漏洩
  「D-03のフィルタをクライアントだけでなくサーバ側でも二重検証（`vocab_card_id`必須チェック）」
  への対応。実装レビュー完了後、ユーザーへの最終確認時に当初の実装で欠落していたことが
  判明し、マージ前に追加した）。1件でも不一致なら既存の削除処理に進む前に全体を拒否し、
  一部のみの保存はしない（`QuestionNotFromVocabCardError`、400・QUESTION_NOT_FROM_VOCAB_CARD）

**観点別レビュー（auth/injection/secret/dependency/dry/style/test-coverage-reviewer、2026-11-28
並列実行）の結果と対応**：

| 指摘元 | 重大度 | 内容 | 対応 |
| --- | --- | --- | --- |
| auth-reviewer / injection-reviewer（参考指摘として一致） | MEDIUM | 回答の冪等性チェック（`client_answer_uuid`検索）が`account_id`でフィルタされておらず、他アカウントの値を知っていれば再送で判定結果を取得できるIDOR的経路になっていた（直後の`get_quiz_question`のフィルタで実害は無かったが間接防御に依存していた） | 修正済み：検索条件に`account_id`を追加。これにより他アカウントが同じ`client_answer_uuid`で新規回答すると一意制約違反になるため、`IntegrityError`を捕捉し専用の`DuplicateClientAnswerUuidError`（400・DUPLICATE_CLIENT_ANSWER_UUID）へ変換するハンドリングも追加 |
| dry-reviewer | HIGH | `upsert_vocab_deck`が既存の`_find_vocab_deck`ヘルパーを使わず同一クエリを重複記述（ヘルパー追加時の片手落ち） | 修正済み：`_find_vocab_deck`を使うよう統一 |
| dry-reviewer | MEDIUM | ガント側に`_find_gantt_snapshot`が無くvocab側と非対称、`view_service.py`の「id+account_idで検索→404」が3関数で同形重複 | 修正済み：`_find_gantt_snapshot`を追加。`view_service.py`に`_get_or_404`（PEP 695ジェネリック）を追加し3関数から利用 |
| dry-reviewer | LOW | 一覧取得2関数（ガント・単語帳）が同形重複、件数上限チェックが2箇所で同形 | 修正済み：`_list_by_account`／`_check_item_count`へ共通化 |
| secret-reviewer | MEDIUM | 新規env var（`PUBLISH_MAX_SNAPSHOT_BYTES`等5件）が`docs/INFRASTRUCTURE.md`の環境変数表に未反映 | 修正済み：同ファイルへ追記（v0.2） |
| style-reviewer | LOW | `_check_size`という関数名が「何のサイズか」を名前から読み取れない、コメント中の「同一goal_idで上書き」が実カラム名`local_goal_id`と表記不一致 | 修正済み：`_check_snapshot_size`に改名、コメント表記を`local_goal_id`に統一 |
| test-coverage-reviewer | MEDIUM | 単語帳の公開停止→問題へのカスケード削除を、サービス層の実経路（`publish_service.delete_vocab_deck`）を通してAPIレベルで検証するテストが無かった（既存はORM直接削除のカスケード検証のみ） | 修正済み：`test_answering_question_after_unpublish_vocab_cascades_to_quiz_is_rejected`を追加 |
| test-coverage-reviewer | LOW | 差し替え後の「旧問題ID無効化」のみ検証し、「新しい問題に正しく回答できる」ことの検証が無かった | 修正済み：`test_answering_newly_published_question_after_replace_succeeds`を追加 |
| injection-reviewer | MEDIUM | body_size_limit.pyの`Content-Length`前提チェックは`Transfer-Encoding: chunked`で迂回可能 | **修正済み**：自前のASGI `receive()`ラップ実装を撤回し、FastAPI/Starlette一次サポートの`max_body_size`機構（`starlette.middleware.body_limit.RequestBodyLimitMiddleware`、インストール済みパッケージのソースで確認済み一次情報源）へ切り替えた。実受信バイト数で判定するため`Content-Length`ヘッダに依存せず、迂回できない設計になる。（補足：自前実装を`HTTPException`サブクラス化して413を試みたが、FastAPI本体のボディ読込処理〈`fastapi/routing.py`〉が例外を一律400へ変換してしまい解消しなかったため、公式機構へ切り替えた経緯を`app/middleware/body_size_limit.py`のdocstringに記録） |
| auth-reviewer | HIGH（受容） | アカウント作成APIのユーザー名列挙オラクル（単位1で受容済み事項の再確認） | 単位1と同じ理由で対応せず（変更なし） |
| dependency-reviewer | — | 新規サードパーティ依存の追加なし（`pyproject.toml`/`uv.lock`はunit1から無変更） | 対応不要（OSVスキャンもCRITICAL/HIGH無しを確認済み、45パッケージ） |
| performance-reviewer | LOW | `view_service.py`の`_list_by_account`が`account_id`単独インデックスのみで`(account_id, updated_at, id)`の複合インデックスが無い | **対応せず・記録のみ**：1アカウントあたりの公開物は数十件程度想定（想定利用規模、開発Todo8章）のため現状無害。将来的な複合インデックス追加は任意検討事項とする |
| auth-reviewer（`max_body_size`切り替え後の再レビュー） | LOW | 413応答（ボディサイズ超過）がCORS・セキュリティヘッダ（CSP等）ミドルウェアをバイパスする（`FastAPI(max_body_size=...)`の実装が`app.add_middleware`登録群より外側で直接レスポンスを送るため、ライブラリのミドルウェアスタック構造上の仕様）。本文は固定文字列のみで攻撃者制御の内容を反映しないため、CSP欠落等がXSSに直結する経路は無い | **対応せず・文書化**：`app/middleware/body_size_limit.py`のdocstringに実機確認済みの挙動として明記。実害がLOWのため単位2では対応しない |
| label-checker | — | ハードコーディング（ゼロハードコーディング違反）は検出されず | 対応不要 |
| test-coverage-reviewer（`body_size_limit`最終設計の再レビュー） | MEDIUM | `compute_max_body_size()`のHTTP経由テストが閾値自身を使ってペイロードを組み立てるため、`OVERHEAD_FACTOR`（×2倍）の値そのものの変更を検知できないトートロジーになっていた | 修正済み：`test_compute_max_body_size_applies_overhead_factor`を追加（期待値に定数名ではなく数値`2`を直接書き、定数の書き換えミスを検知できるようにした） |
| test-coverage-reviewer | LOW-MEDIUM | 境界値（ちょうど閾値）が拒否されないことを確認するテストが無かった（Starletteの判定は厳密な`>`、off-by-one回帰を検知できない） | 修正済み：`test_body_exactly_at_threshold_is_not_rejected_with_413`を追加 |
| （マージ前の利用者確認時の指示再読により発覚、観点別レビューの対象外） | HIGH | 本書5章STRIDE分析「ローカル→公開API」I:情報漏洩の対策「D-03のフィルタをクライアントだけでなくサーバ側でも二重検証（`vocab_card_id`必須チェック）」が未実装だった。利用者指示「公開データに、単語帳由来以外の問題や、日次報告などの対象外データが混ざった場合は拒否する」に対応する要件であり、当初の実装では`QuizQuestionIn`に出所（`local_card_id`）を示すフィールド自体が無く、サーバ側は受け取った問題をそのまま信用していた | 修正済み：`QuizQuestionIn.local_card_id`を必須フィールドとして追加し、`replace_quiz_questions`で同じ単語帳デッキのカード一覧と照合、不一致は`QuestionNotFromVocabCardError`（400・QUESTION_NOT_FROM_VOCAB_CARD）で拒否（1件でも不一致なら既存データの削除前に全体を拒否、部分保存なし）。テスト2件追加 |

**変更ファイル一覧（新規）**
- `publish_server/app/api/publish.py`（アップロード/差し替え/停止、APIトークン必須）
- `publish_server/app/api/view.py`（閲覧）、`publish_server/app/api/quiz_answer.py`（回答）、`publish_server/app/api/today.py`（D-09）
- `publish_server/app/models/snapshot_gantt.py,snapshot_vocab.py,snapshot_quiz.py,quiz_answer_record.py`
- `publish_server/app/services/publish_service.py,view_service.py,answer_service.py,calendar_service.py`
- `publish_server/app/schemas/gantt.py,vocab.py,quiz.py`
- `publish_server/app/middleware/body_size_limit.py`（D-20・STRIDE「巨大ペイロード」対策）
- `publish_server/alembic/versions/93c2ed255fee_*.py`（4テーブル新規追加）
- `publish_server/app/api/deps.py`（`get_account_from_api_token`追加）、`app/api/errors.py`・`app/services/exceptions.py`（新規ドメイン例外）、`app/config.py`（D-20・D-09の設定値）、`app/main.py`（ルーター登録）を変更
- `publish_server/tests/`一式（新規テストファイル6本＋既存3本への追加）
- `docs/INFRASTRUCTURE.md`（v0.2、D-20・D-09の環境変数を反映）

**テスト観点**
- 正常系：アップロード→差し替え（同一local_goal_id／local_deck_idで上書き）→閲覧→回答→正誤返却
- 異常系：不正なトークンでのアップロード拒否、サイズ/件数/文字数上限超過（D-20）、存在しない問題IDへの回答
- 認可境界：他アカウントのスナップショットへの閲覧拒否、他アカウントのquestion_idへの回答拒否
- 不正入力：JSON構造破損、選択肢インデックス範囲外値、SQLi/XSSペイロードを含む本文
- 認証突破試行：失効済みトークンでのアップロード拒否、未ログインでの閲覧/回答拒否
- **情報漏洩チェック（D-07必須）**：回答前レスポンスに`correct_choice_index`・`explanation`が含まれないことを固定するテスト
- 公開停止後に取得・回答できないこと（ガント・単語帳〈問題へのカスケードを含む〉・問題単独）
- 差し替え後に古い版の問題へ回答できないこと（かつ新しい版には正しく回答できること）
- 単語帳由来以外の問題（`local_card_id`がデッキのカード一覧に実在しない）の拒否、1件でも
  不一致なら既存の公開済み問題を残したまま全体を拒否すること（部分保存なし）

**完了条件**：上記テスト全通過（144件）、カバレッジ100%、`ruff check`／`ruff format --check`通過

**デグレ確認項目**：既存`backend/`に対する変更が無いこと（本単位は`publish_server/`のみ変更）。単位1のログイン・トークン機構に影響が無いこと（既存82件のテストを含め全144件が通過）

---

### 単位3：Web閲覧画面

**状況（2026-11-29 実装完了）**：下記の変更ファイル一覧どおり実装済み。

- `publish_server/`：既存144件（単位1・2）に新規6件（holidays往復2件・`/auth/session`3件・
  マイグレーション1件）を追加した全150件が合格、カバレッジ100%、`ruff check`／
  `ruff format --check`通過（単位1・2への補強、下記参照）。
- `packages/schedule-gantt-shared/`（新規）：30件合格、カバレッジ100%、`oxlint`通過。
- `publish_viewer/`（新規）：78件合格、カバレッジ100%、`oxlint`・`tsc -b`・`vite build`通過。
- `frontend/`：266ファイル2122件合格、カバレッジ100%（共有パッケージ移行前と同数、デグレ無し）。
- 実機検証：publish_server（`uv run uvicorn`）・publish_viewer（`npm run dev`）を実際に起動し、
  アカウント作成→ログイン→`GET /auth/session`（再読み込み想定）→ガント公開＋閲覧
  （祝日往復含む）→単語帳公開＋閲覧→クイズ公開＋一覧（正解番号・解説を含まないこと確認）
  →回答（正誤判定）→CORSプリフライト応答、の一連をHTTP直叩きで確認した（ブラウザ操作の
  自動化ツールは本セッションでは利用不可だったため、API層の実データでの往復確認で代替した）。

**設計上の決定（単位3着手時にAskUserQuestionで確認、D-14の「要確認」を解消）**
- 公開ビューアは新規トップレベルディレクトリ`publish_viewer/`に配置し、publish_serverとは
  別オリジンの静的サイトとして分離デプロイする（publish_server自身はAPI専用のまま、
  単位1・2のCSP`default-src 'none'`は変更しない）
- ガントの祝日の個別日付は、公開時にスナップショットへ同梱する方式に変更した
  （`published_gantt_snapshot.holidays_json`追加。当初のD-05「公開ビューアはローカルと
  同じ`GET /holidays`相当を再利用する」はpublish_serverに祝日データの取得元が無いため
  実現できないと判明したための変更。土日の判定自体は`computeDayTypeRuns`が日付から
  直接算出するため変更なし）
- 単位5（Webの回答履歴をローカルへ取り込み）は「実施する」で確定した（10章7節）。
  正答率等の集計はローカルの`VocabAnswerLog`等を正とするため、Web上の回答を取り込んで
  反映する必要があるという利用者判断による。単位4完了後に着手する。~~ローカル→Web方向の
  同期は不要（Web側は正答率等を画面表示しないため）~~ → **2026-11-29利用者確認済み：
  前提が変わったため全面的に撤回。Web側も正誤件数を表示するようになったため、
  ローカル→Web方向の解答実績アップロードが必要になり、単位4拡張として実装した
  （詳細は単位4節・D-08参照）**

**単位1・2への補強（単位3着手時に発覚したギャップ対応）**
- `published_gantt_snapshot`に`holidays_json`列を追加（既定`"[]"`、マイグレーション
  `c47a9e21d8f3`）。`GanttSnapshotUploadRequest.holidays`・`GanttSnapshotDetail.holidays`
  （`list[date]`、既定空リスト）を追加し、既存ペイロード（`holidays`キー無し）は無改修で
  通ることを確認済み（既存144件のテストは変更不要のまま全通過）
- `GET /api/v1/auth/session`を新規追加。CSRFトークン・セッション情報をブラウザ記憶領域に
  保存しない設計（CLAUDE.md規約）のため、ページ再読み込み後にCSRFトークンが失われる。
  有効なセッションCookieから同じ値を再取得できるようにして、再読み込みごとの再ログインを
  不要にする（GETのためCSRF検証不要）

**npmワークスペース新設（`packages/schedule-gantt-shared/`、D-05）**
- リポジトリ直下に`package.json`（workspaces）・`.npmrc`（legacy-peer-deps、frontend/.npmrc
  と同じ理由）を新設。`frontend`・`publish_viewer`・`packages/*`を1つにまとめる
- `frontend/src/features/schedule/scheduleGanttGeometry.ts`・`ScheduleGanttOverlay.tsx`・
  `useScheduleGridGeometry.ts`・`frontend/src/utils/dateRange.ts`・
  `frontend/src/features/schedule/useViewportWidthRem.ts`（dry-reviewerレビューで追加発見、
  下記参照）の5ファイルを`packages/schedule-gantt-shared/src/`へ移動し、元の場所は
  1行の再エクスポートのみのシムに変更した。呼び出し元12ファイルは無変更（事前にimport元を
  全て一覧化してから実施、ユーザー指示どおり）。`scheduleGanttGeometry.ts`の
  `ScheduleGanttItemInput.status`型は、元はbackend生成のOpenAPI型（`types/api.d.ts`）に
  依存していたが、2つの別スキーマ（backend・publish_server）から参照されるため文字列
  リテラル型を独自定義する形に変更した（挙動は変わらない）
- `frontend/src/index.css`に`@source`ディレクティブを追加（Tailwind v4の自動コンテンツ
  検出がnode_modules配下のシンボリックリンクをスキャンしないため、共有パッケージ側の
  Tailwindクラスが生成されない問題への対応。ビルド後CSSに実際に生成されることを確認済み）
- 実機検証で2つの非自明な問題を発見・解決した。(1) jsdomが`^30.0.1`のまま新しい
  パッチ版（30.1.3）に解決され、VitestのBlob互換処理と衝突して`downloadBlob.ts`を使う
  既存テストが落ちた→ルート`package.json`にjsdomを厳密な完全一致バージョンで固定して解決
  （詳細はOPERATIONS.md「開発環境セットアップ」参照）。(2) publish_viewerでテストファイルが
  複数あると全件が`TypeError: Cannot read properties of undefined (reading 'config')`で
  落ちる問題→Vitest 4のVite devサーバ共有機能（`sharedViteServer`）が本構成と干渉している
  と推定し、`vite.config.ts`で`basicSsl()`・`@tailwindcss/vite`をテスト実行時
  （`process.env.VITEST`）は除外することで解消した

**観点別レビュー（xss/label-checker/dry-reviewer/style-reviewer、2026-11-29並列実行）の結果と対応**：

| 指摘元 | 重大度 | 内容 | 対応 |
| --- | --- | --- | --- |
| xss-reviewer | — | 危険なHTML挿入系APIの使用・Markdownレンダリング・CSPへの悪影響・`GET /auth/session`の情報漏洩、いずれも検出されず | 対応不要 |
| label-checker | — | ハードコーディング文言は検出されず。`gantt.todayLabel`ロケールキーが定義済みだが未使用と判明 | 修正済み：ガント凡例に本日線の凡例項目を追加し、既存キーを使用するようにした |
| dry-reviewer | MEDIUM | `useViewportWidthRem`が`frontend/src/features/schedule/useViewportWidthRem.ts`と`publish_viewer/`側で別実装として二重化していた（デバウンス・フォントサイズ追従の有無が食い違っていた） | 修正済み：`packages/schedule-gantt-shared/`へ統合し、`frontend`側はシム化、`publish_viewer`側の重複実装を削除した |
| dry-reviewer | LOW〜MEDIUM | 各画面の「取得失敗→ErrorState／未取得→LoadingState／空→案内文」という3分岐パターンがpublish_viewer内で素朴に繰り返されている | **対応せず・記録のみ**：既存`frontend/src/features/analytics/`配下の複数タブにも同種の未共通化パターンが既にあり、本単位で新たに悪化させたものではないため今回は見送る。画面数が増える場合は共通コンポーネント化を検討する |
| style-reviewer | LOW | `LoginPage.tsx`・`PublishListPage.tsx`・`PublishVocabDeckPage.tsx`の3ファイルのみファイル先頭の役割コメントが無く、同単位の他ファイルと記載粒度が不統一だった | 修正済み：他ページと同じ粒度でコメントを追加した |

**コミット前チェック（最終確認、2026-11-29）**
- OSV（`osv-scanner scan -r .`、依存脆弱性スキャン）：361パッケージ（npm、ルートlockfile統合後）
  ＋既存のbackend/publish_server分を含め**検出ゼロ**
- パフォーマンス：`publish_viewer/src/features/auth/AuthContext.tsx`のContext値を`useMemo`で
  安定化（無いと親の再描画ごとに新しいオブジェクトが生成され、`useAuth()`を使う全ての子が
  不要に再描画される）。ループ内DB問い合わせに相当する処理は無し（publish_viewerはSPA、
  publish_server側は単位1・2で既にレビュー済み）
- 横展開チェック：`PublishGanttPage.tsx`の日幅上限・下限（`DAY_WIDTH_MIN_REM`/`MAX_REM`）が
  ローカル版の既定値（`backend/app/init/seed_data.py`の`schedule.gantt_day_width_min_rem`
  `=1.75`／`max_rem=4.5`）と異なる値（1.5／3の仮置き）になっていたため、見た目の密度を
  揃える目的で既定値に一致させた（公開ビューアには設定画面が無いため固定値のまま）

**変更ファイル一覧（新規）**
- ルート`package.json`（npm workspaces）・`.npmrc`・`.gitignore`追記
- `packages/schedule-gantt-shared/`一式（`package.json`・`tsconfig.json`・`vite.config.ts`・
  `.oxlintrc.json`・`src/dateRange.ts,scheduleGanttGeometry.ts,ScheduleGanttOverlay.tsx,
  useScheduleGridGeometry.ts,useViewportWidthRem.ts,index.ts`＋対応するテスト5本）
- `publish_viewer/`一式（`package.json`・`vite.config.ts`・`tsconfig*.json`・`index.html`・
  `.oxlintrc.json`・`.gitignore`・`src/main.tsx,App.tsx,index.css`・
  `src/api/client.ts,auth.ts,view.ts,quizAnswer.ts,today.ts`・
  `src/constants/routes.ts,api.ts`・`src/locales/ja.json,en.json,t.ts,localeKeyUsage.test.ts`・
  `src/components/Layout.tsx,LoadingState.tsx,ErrorState.tsx`・
  `src/features/auth/useAuth.ts,AuthContext.tsx,AuthGuard.tsx,LoginPage.tsx`・
  `src/features/publishList/PublishListPage.tsx`・
  `src/features/gantt/PublishGanttPage.tsx,PublishGanttChart.tsx,PublishGanttRow.tsx,
  ganttItemMapping.ts`・
  `src/features/vocab/PublishVocabDeckPage.tsx,PublishVocabCardRow.tsx`・
  `src/features/quiz/PublishQuizPage.tsx,QuizQuestionCard.tsx,QuizChoiceButton.tsx,
  QuizResultPanel.tsx`・`src/test/renderWithProviders.tsx,fixtures.ts`・
  `src/types/api.d.ts`（生成物）＋対応するテスト一式）
- `publish_server/app/models/snapshot_gantt.py`（`holidays_json`追加）・
  `app/schemas/gantt.py`（`holidays`追加）・`app/services/publish_service.py`・
  `app/services/view_service.py`・`app/api/view.py`（holidays対応）・
  `app/api/auth.py`（`GET /session`追加）・`app/alembic/versions/c47a9e21d8f3_*.py`（新規）・
  `app/scripts/export_openapi.py`（新規）
- `publish_server/tests/migration_helpers.py`（新規、`conftest.py`から共通化）・
  `tests/test_migration_holidays_column.py`（新規）・既存テストへの追加（`test_auth_api.py`・
  `test_view_api.py`・`publish_helpers.py`）
- `frontend/src/features/schedule/scheduleGanttGeometry.ts,ScheduleGanttOverlay.tsx,
  useScheduleGridGeometry.ts,useViewportWidthRem.ts`・`frontend/src/utils/dateRange.ts`
  （シム化）・`frontend/src/index.css`（`@source`追加）・`frontend/package.json`（依存追加）
- `docs/CODING_RULES.md`（置き場所ルールに2行追加）・`docs/OPERATIONS/07_デプロイ/
  7.6_開発環境セットアップ.md`（npm workspaces・publish_server・publish_viewerの起動手順
  追加）・`docs/INFRASTRUCTURE.md`（v0.3、公開ビューアのホスティング方針・Cookie前提を追加）

**テスト観点**
- 正常系：ログイン→一覧→各閲覧→回答→正誤表示。実機でHTTP直叩きにより全経路を確認済み
- 異常系：ログイン失敗時のエラー表示、ネットワークエラー時の表示、404（公開停止済み）時の表示
- 認可境界：他アカウントの公開物URLを直接指定してもアクセス不可（publish_server側のD-21に依拠）
- 不正入力：クイズ回答の選択肢インデックスはAPI側で検証（既存のpublish_server実装に依拠）
- 認証突破試行：セッション切れ（401）検出時にクライアント側の状態を破棄しログイン画面へ
  リダイレクトすること（`ErrorState.tsx`で固定）
- ページ再読み込み：`GET /auth/session`でCSRFトークンを再取得できること

**完了条件**：上記テスト全通過、既存`vitest`（frontend・packages/schedule-gantt-shared）に
影響なし（確認済み）

**デグレ確認項目**：既存ガント/単語帳/クイズ画面（ローカル）の表示・動作が変わらないこと
（既存frontendテスト266ファイル2122件が全件通過、件数も移行前と同数であることを確認済み）

---

### 単位4：ローカルアプリ側

**状況（2026-11-29 実装完了）**：下記の変更ファイル一覧どおり実装済み。`backend/`で
`uv run pytest -q --cov=app --cov-report=term-missing --cov-fail-under=100`が3051件全テスト
合格・カバレッジ100%（行・分岐とも）、`ruff check`／`ruff format --check`も通過。
`frontend/`で`npm run test`（vitest+カバレッジ）が2159件合格・カバレッジ100%、
`npx tsc -b`・`npm run lint`（oxlint）も通過（既存の無関係な警告1件を除く）。
実機検証：`uv run python -m app.main`（backend, port 8100）と`npm run dev`
（frontend, port 5173、`/api`をbackendへプロキシ）を実際に起動し、`GET /publish/connection`・
`GET /publish/targets`・`GET /publish/history`を実データ（既存の実運用DB、資格試験目標
「情報処理安全確保支援士」）に対して直叩きで確認した。**D-19の完了条件（PyInstallerビルド後の
実機でトークン保管方式が動作すること）**は、`publish_token_storage`単体をPyInstaller
`--onefile`で凍結した実行ファイル（`sys.frozen=True`）上でDPAPIラウンドトリップが成功することを
確認して満たした（Michinari.spec全体の再ビルドは不要と判断：新規サードパーティ依存が無いため
同梱設定自体に変更が無く、検証すべき論点は「ctypesのwindll呼び出しがsys.frozen環境で解決できるか」
の一点に絞れる）。

セッション中の対話で、開発Todo本文だけでは決まっていなかった点を確定した（詳細はD-ID表参照）：
D-19（APIトークン保管方式、DPAPI直接呼び出しに確定）・D-27（自動公開停止のトリガーを
削除・完了・中断の3つに確定、アーカイブは対象外）・D-28（単語帳デッキ単体削除時の後処理を
追加）・D-29（**ローカル解答実績のWeb同期**という当初計画に無かった拡張要件を追加、D-08の
前提変更を伴うため単位1・2・3〈`publish_server`・`publish_viewer`〉にも補強を加えた）。

**設計上の補足決定（本書の記述からの具体化）**
- 「未反映の変更あり」は保存せず都度算出する（CLAUDE.md「日次ノルマ等の保存禁止」と同じ
  考え方）。公開対象ごとに、最後に実際送信したスナップショットのJSON文字列
  （`publish_target.last_published_snapshot_json`）と、今組み立て直した内容を文字列比較する
  だけで判定する。これにより「対象データを変更する全経路」を個別に計装する必要が無く
  （計装漏れのリスクが構造的に無い）、送信内容と比較内容が同じビルダー関数から来るため
  ズレが生じない
- 公開対象は「GANTT（目標単位）」「VOCAB（単語帳デッキ単位、単語帳由来の問題を同じ対象として
  一緒に公開する）」の2種。新規テーブル`publish_target`（公開対象の選択・最終公開状態）・
  `publish_unpublish_history`（公開停止の履行ログ、スナップショット本体は保存しない）を
  `backend/`側に追加した
- 自動公開停止の実装：`delete_goal`（物理削除）・`complete_goal`・`abandon_goal`の3ハンドラ
  （`backend/app/api/goals.py`）へ最小差分で連携した。目標操作自体のコミットを先に確定させた
  **後**に公開側の後処理を行うため、publish_serverへの到達失敗が目標操作自体を失敗させない
  （`recap_generation_service.run_all`と同じ「1件の失敗で全体を止めない」慣用句を使用）。
  物理削除は`publish_target`行がgoal_idのON DELETE CASCADEで自動的に消えるため、削除**前**に
  対象一覧だけ退避してから削除後にリモート側の後始末を試みる
- D-28：単語帳デッキ単体の削除（`DELETE /vocab-decks/{deck_id}`、目標自体は削除しない）は、
  `publish_target.local_id`（deck_id）にFK制約が無い（GANTT/VOCABで参照先テーブルが異なるため）
  ことから目標削除時のCASCADEに乗らず、孤立行が残ってしまう設計漏れが実装レビュー中に発覚した。
  `delete_vocab_deck_target_silently`を追加し、`app/api/vocab.py`の削除ハンドラへ連携した
- 「同期」ボタン（`sync_all_published`）：選択UIを介さず、現在有効な全対象を一括で処理する。
  対象ごとに独立してbest-effort処理し（1対象の失敗で他を止めない）、失敗した対象には
  `last_sync_error`フラグを付けて応答する（この値は都度算出ではなく同期直後の1回の応答にのみ
  載る一時的な表示用フラグ、通常のステータスとは区別する）

**D-29（ローカル解答実績のWeb同期）の実装詳細**
- スコープ：単語帳由来（`vocab_card_id`が入っている）問題の解答ログ（`QuizAnswerLog`）のみ
  （D-03と同じ対象）。「単語帳の問題集」という別のクイズモード（`VocabAnswerLog`）はWebに
  一切公開しない独立機能のため対象外（テストで混入しないことを明示的に検証済み）
- ローカル`quiz_answer_log`に`client_answer_uuid`（nullable、unique index）・`uploaded_at`
  （nullable）の2列を追加（既存マイグレーション`a1f3c9d02b77`へ追記、既存行は両方NULLで
  既存データへの影響は無い）。将来の単位5（Web回答のローカル取込）でも同じ2列を使う想定
  （取込時に同じuuidを書き込み`uploaded_at`を埋めれば、この機能が再送しない）
- publish_server側：既存の`quiz_answer_record`テーブルはWeb/ローカルどちらが起源かを
  区別しない設計で最初から用意されていたため、新しい種類のテーブルは不要だった。新規
  `PUT /publish/quiz/{local_deck_id}/answers`（Bearer認証、既存の`publish.py`群と同じ認証
  方式）を追加し、`local_question_id`での照合・`client_answer_uuid`での冪等性チェックは
  既存の`answer_question`と同じ二段構成（account_idスコープの事前検索→`IntegrityError`捕捉）
  を踏襲した。1バッチ内で照合できないentry・重複entryは個別にスキップし、全体を失敗させない
- `GET /view/vocab/{deck_id}/quiz`のレスポンスに`answered_count`・`correct_count`を追加
  （D-07「回答前に正解番号・解説を含めない」は維持、件数は正解番号ではないため無関係）。
  `publish_viewer`側は該当する問題カードに件数を表示するのみの小さな変更

**観点別レビュー（auth/secret/injection/dry/style/label-checker/test-coverage-reviewer、
2026-11-29並列実行）の結果と対応**：

| 指摘元 | 重大度 | 内容 | 対応 |
| --- | --- | --- | --- |
| label-checker | 軽微 | `PublishHistorySection.tsx`の`${goal_name} / ${target_label}`連結書式が直接記述だった | 修正済み：`publish.history.targetWithLabel`ロケールキーを追加して置き換えた |
| label-checker | 軽微 | `publish.history.changedAtLabel`/`targetLabel`/`reasonLabel`の3キーが未使用のまま残っていた（表組みヘッダ表示を予定していたが現在のレイアウトでは使っていない） | 修正済み：未使用の3キーを削除した |
| auth-reviewer | **CRITICAL（未解決・利用者確認待ち）** | `BIND_HOST="0.0.0.0"`＋ローカルAPI全体に認証・CORS検証が無いため、悪意あるWebページ・LAN上の他端末が新設の公開系エンドポイントを直接呼び出し、利用者の実データを攻撃者指定の`server_url`へ送信させられる | アプリ全体のアーキテクチャに関わる判断のため単独で変更せず、10章の項目10として記録し利用者へ報告。単位4の範囲では内部アドレス宛先の拒否（下記injection-reviewer分と同じ対策）のみ実施した |
| injection-reviewer | MEDIUM〜HIGH | 上記と同根のSSRF：`server_url`が攻撃者から到達可能な入力点になった場合、ループバック・プライベート・メタデータアドレス等への到達を防げていなかった | 修正済み：`_validate_server_url`で`ipaddress`モジュールによりループバック・プライベート・リンクローカル・予約・マルチキャスト・未指定アドレスと`localhost`を拒否するよう追加した。テストも追加（境界値含む） |
| style-reviewer | HIGH | `a1f3c9d02b77_publish_tables.py`のdocstringが、`quiz_answer_log`への`add_column`を「既存テーブルのみは移行テスト対象外」というCODING_RULES.mdの規定（create_table限定）に誤って当てはめ、既存データ移行テストを不要と記載していた | 修正済み：既存データがある状態への適用を検証する専用テスト（`test_publish_tables_migration_preserves_existing_quiz_answer_log_rows`）を追加し、docstringの記載も修正した |
| dry-reviewer | HIGH | カードID→問題ID解決クエリが`publish_snapshot_builder.build_quiz_snapshot`と`publish_answer_sync_service._pending_answer_logs`に重複実装されていた | 修正済み：`quiz_service.list_vocab_sourced_questions_for_deck`として共通化し、両方から呼ぶように変更した |
| dry-reviewer | MEDIUM | リモート削除のbest-effort try/except（ログ出力つき）が`publish_local_service.py`内に3箇所重複していた | 修正済み：`_try_delete_target_remote`として共通化した |
| dry-reviewer | 軽微 | `PublishConfirmList.tsx`・`PublishHistorySection.tsx`がキー生成に`publishTargetKey.ts`のヘルパーを使わず独自のテンプレートリテラルを直接書いていた | 修正済み：両方とも`keyForTarget`/`publishTargetKey`を使うように変更した |
| test-coverage-reviewer | MEDIUM | `_reconstruct_chosen_index`の正解番号が選択肢最後（index=3）の場合の折返し（wraparound）が未検証だった | 修正済み：境界値テストを追加した |
| test-coverage-reviewer | MEDIUM | `test_sync_all_published_continues_after_one_target_fails`が、実際には両対象とも`upload_gantt`を使うため「両方失敗」になっており、混在（一方成功・一方失敗）ケースを検証できていなかった | 修正済み：GANTT対象（失敗）とVOCAB対象（成功）を混在させる構成へ書き直した |
| test-coverage-reviewer | 軽微 | フロントの「確認画面から選択画面へ戻る」テストで、戻った後もチェックボックスの選択状態が保持されていることが未検証だった | 修正済み：アサーションを追加した |
| secret-reviewer | 軽微 | `PublishConnectionSection.tsx`がパスワード入力欄を接続成功時のみクリアし、失敗時は残していた | 修正済み：失敗時も成功時と同様にクリアするようにした |
| dependency-reviewer | — | 新規に追加した依存は無し（`ipaddress`・`uuid`はいずれも標準ライブラリ） | 対応不要 |
| xss-reviewer | — | 本単位は生HTML挿入系APIを使用せず、既存の`t()`経由の文言表示のみ | 対応不要 |

**変更ファイル一覧（新規）**
- `backend/app/models/publish.py`（`PublishTarget`・`PublishUnpublishHistory`）
- `backend/alembic/versions/a1f3c9d02b77_publish_tables.py`（新規2テーブル＋`quiz_answer_log`
  への2列追加）
- `backend/app/constants/enums.py`（`PublishTargetType`・`PublishUnpublishReason`）、
  `backend/app/constants/app_setting_keys.py`（`PUBLISH_SERVER_URL`・`PUBLISH_USERNAME`・
  `PUBLISH_CONNECTED`）、`backend/app/init/seed_data.py`（初期値投入）
- `backend/app/services/publish_token_storage.py`（DPAPIトークン保管）、
  `publish_exceptions.py`（ドメイン例外、`app/ai/exceptions.py`と同じ流儀）、
  `publish_client_service.py`（HTTPクライアント）、`publish_snapshot_builder.py`
  （スナップショット組み立て）、`publish_local_service.py`（オーケストレーション）、
  `publish_answer_sync_service.py`（解答実績アップロード、D-29）、
  `quiz_service.py`（`list_vocab_sourced_questions_for_deck`追加、dry-reviewerレビューを
  受けた共通化）
  `backend/app/schemas/publish.py`、`backend/app/schemas/setting.py`
  （`PublishConnectionSettingsRead/Update`追加）、`backend/app/services/settings_service.py`
  （`publish_connection`グループ追加）、`backend/app/api/settings.py`・
  `backend/app/api/publish_settings.py`（新規API一式）、`backend/app/api/goals.py`
  （delete/complete/abandon連携）、`backend/app/api/vocab.py`（デッキ削除連携、D-28）、
  `backend/app/api/errors.py`（新規エラーコード登録）、`backend/app/main.py`
  （ルーター登録）
  `backend/app/models/quiz.py`（`QuizAnswerLog`へ2列追加、D-29）
  `backend/app/services/system_info_service.py`（本単位の実装中に発見した既存バグの修正：
  npm workspaces移行〈単位3〉で`frontend/package-lock.json`が削除されたにもかかわらず
  参照パスが更新されておらず、システム情報画面がエラーになっていた。ルート
  `package-lock.json`を参照するよう修正し、workspace特有の解決パターン
  〈`frontend/node_modules/<name>`・`packages/<name>`〉への対応も追加した）
- `backend/tests/`：`publish_local_helpers.py`（テスト用ヘルパー）、
  `test_publish_token_storage.py`・`test_publish_snapshot_builder.py`・
  `test_publish_client_service.py`・`test_publish_local_service.py`・
  `test_publish_answer_sync_service.py`・`test_api_publish.py`（新規）、
  `test_backup_service.py`・`test_settings_service.py`・`test_system_info_service.py`・
  `test_build_package_package.py`・`test_migration_data.py`（既存データがある状態への
  `quiz_answer_log`列追加の検証、style-reviewerレビュー対応）（既存ファイルへ追加）
- `frontend/src/api/publish.ts`（新規）、`frontend/src/pages/PublishSettingsPage.tsx`・
  `frontend/src/features/publish/`一式（`PublishConnectionSection.tsx`・
  `PublishConnectionForm.tsx`・`PublishTargetsSection.tsx`・`PublishTargetRow.tsx`・
  `PublishConfirmList.tsx`・`PublishHistorySection.tsx`・`usePublishTargets.ts`・
  `publishTargetKey.ts`、各テストファイル）
- `frontend/src/constants/routes.ts`・`queryKeys.ts`（新規ルート・クエリキー）、
  `frontend/src/locales/ja.json,en.json`（`publish.*`・新規エラーコード6件）、
  `frontend/src/pages/SettingsPage.tsx`（導線リンク追加）、`frontend/src/features/goal/
  DeleteGoalModal.tsx`（Web公開中データがある場合の警告文追加、D-28に応じたテスト更新含む）、
  `frontend/src/test/fixtures.ts`（`makePublishConnection`/`makePublishTarget`/
  `makePublishHistory`追加）
- **単位1・2・3への補強（D-29、publish_server・publish_viewer）**：
  `publish_server/app/config.py`（`PUBLISH_MAX_ANSWER_UPLOAD_BATCH_SIZE`追加）、
  `publish_server/app/schemas/quiz.py`（`LocalAnswerIn`・`LocalAnswerUploadRequest/Result`・
  `QuizQuestionPreview`へ`answered_count`/`correct_count`追加）、
  `publish_server/app/api/publish.py`（`PUT /publish/quiz/{local_deck_id}/answers`追加）、
  `publish_server/app/services/publish_service.py`（`record_local_answers`追加）、
  `publish_server/app/api/view.py`・`app/services/view_service.py`（`get_quiz_answer_stats`・
  `answer_stats_for`追加）、`publish_server/tests/test_quiz_answer_sync_api.py`（新規8件）、
  `publish_viewer/src/features/quiz/QuizQuestionCard.tsx`（正誤件数表示）、
  `publish_viewer/src/locales/ja.json,en.json`（`quiz.answerStatsLabel`）、
  `docs/INFRASTRUCTURE.md`（v0.4、新規環境変数1件を反映）

**テスト観点**
- 正常系：アカウント作成→接続確認→公開対象選択→公開→最終公開日時表示→再公開（差分検知で
  「未反映の変更あり」表示）→公開停止→「すべて同期」
- 異常系：publish_server到達不可時のエラー表示、トークン失効時の再認証要求、未接続状態での
  公開操作が`PUBLISH_NOT_CONNECTED`（409）になること
- 認可境界：他目標のデータを誤って公開対象に含めないことの確認
- 不正入力：公開サーバURL欄への不正値（スキーム検証〈http/https以外を拒否〉に加え、
  auth-reviewer・injection-reviewerレビューを受けてSSRF対策を追加：ループバック・
  プライベート・リンクローカル・予約・マルチキャスト・未指定アドレスと`localhost`を
  拒否する。レビュー詳細・残課題は本節の観点別レビュー結果表、10章項目10を参照）
- 認証突破試行：トークン平文がAPIレスポンス・ログ・`export_all_data()`のいずれにも出力
  されないことを明示的に検証
- 自動公開停止の4経路（削除・完了・中断・単語帳デッキ削除）それぞれが、publish_server到達
  失敗時でも中核操作自体を失敗させないことを検証
- D-29：単語帳由来以外（`VocabAnswerLog`）が送信payloadに絶対混ざらないこと、`chosen_index`の
  再構成（正解/不正解）、1バッチ内の部分スキップ（照合不能・重複uuid）を明示的に検証
- バックアップ・エクスポート：新規2テーブルが自動的に対象へ含まれること、APIトークンが
  含まれないことを明示的に検証

**完了条件**：上記テスト全通過、カバレッジ100%（例外処理除く）、`ruff check`／`tsc`／`lint`
通過、**PyInstallerで凍結した実行ファイルでDPAPIトークン保管方式が動作することを確認**
（実機検証済み、上記「状況」参照）

**デグレ確認項目**：既存設定画面・AI接続設定等への影響がないこと。既存`backend`（3051件）・
`publish_server`（158件）・`publish_viewer`（79件）・`frontend`（2159件）のpytest/vitestが
全件通過し、件数が減っていないことを確認済み

---

### 単位5：Webでの回答履歴をローカルへ取り込み

**状況（2026-11-30 実装完了）**：下記の変更ファイル一覧どおり実装済み。`publish_server/`配下で
既存158件＋新規7件の全165件が合格・カバレッジ100%（行・分岐とも）、`ruff check`／
`ruff format --check`も通過。`backend/`で既存3051件＋新規約32件の全3083件が合格・
カバレッジ100%（例外処理除く）、`ruff check`／`ruff format --check`も通過。`frontend/`で
既存2159件＋新規1件の全2160件が合格・カバレッジ100%、`npx tsc -b`・`npx oxlint`も通過
（既存の無関係な警告1件を除く）。

**着手前に判明した前提のズレ（本書記述の訂正）**：10章項目7・本節の当初記述は「単語帳の成績
（`vocab_answer_log`）と出題間隔の両方に反映する」としていたが、単位4実装時に確定した
D-29・D-03の対象（単語帳由来の`quiz_question`の解答ログ`quiz_answer_log`のみ。「単語帳の
問題集」という別モードの`vocab_answer_log`はWebに一切公開しておらず、取込先データが
そもそも存在しない）と照合すると誤りだったため、本節は`quiz_answer_log`・出題間隔
（`interval_index`／`next_due_date`／`last_answered_at`）のみを対象として実装した
（`vocab_answer_log`には触れない。既存の`publish_answer_sync_service.py`のテストで
明示的に検証済みの前提と対称）。

**セッション中に決定した2点（本書に記述が無かったため本セッションで決定・記録）**
- **削除済み・差し替え済みの問題への回答の扱い**：取り込み時点でローカルの`quiz_question`
  行が既に存在しない（カード編集による作り直し等）場合は、その1件だけスキップし、残りの
  取込は続ける。全体を失敗させない（単位2の`replace_quiz_questions`とは異なり、これは
  不正データの混入ではなく通常運用で起こる陳腐化のため、単位4の`record_local_answers`・
  単位2の一括アップロードと同じ「個別スキップ・全体は失敗させない」慣用句を踏襲した）
- **PCとWebで同じ問題に回答した場合の適用順**：`answered_at`の時系列順に間隔を再計算する。
  新規のWeb回答がすべて既存の解答履歴より後なら単純に間隔を進めるだけで足りるが、
  時系列上の割り込みがある場合（Webの回答が、既にローカルで記録済みの直近の回答より
  前の時刻だった場合）は、既存分も含め全履歴を時系列順に再生し`interval_index`を
  再計算する（`quiz_service.apply_remote_answers`）。間隔の算出ロジック自体は
  `record_answer`と同じ`_advance_interval`に共通化し、二重実装はしていない

**設計上の補足決定（本書の記述からの具体化）**
- `GET /publish/quiz/answers`（publish_server新設）はデッキ単位ではなく**アカウント単位**で
  全件返す。デッキ単位にできない理由：問題の差し替え（単位2設計、削除＋再作成）で
  `quiz_answer_record.question_id`がSET NULLされ、どのデッキ由来かをサーバ側だけでは
  判定できなくなるため（`publish_server/app/models/quiz_answer_record.py`参照）。どの行が
  未取込かは、ローカル側が`client_answer_uuid`で判定する（ローカルが既にアップロード済みの
  行は、アップロード時に同じuuidで`quiz_answer_log`へ保存済みのため自然に除外される。
  Web発・ローカルアップロード発のどちらも乱数ベースのuuidで衝突しないことを前提にしている）
- 「取り込みボタン」は本文の変更ファイル一覧に無かったが、利用者指示により実装した。
  個別デッキ単位ではなく、既存の「すべて同期」ボタンと対称に、**全VOCAB対象を1回で
  まとめて取り込む**単一ボタン（`POST /publish/import-answers`）とした（導線を一本化する
  既存方針、前述のアカウント単位GETとも整合する）
- 取り込んだWeb回答は、ローカルの`quiz_answer_log`へ`client_answer_uuid`（Web側の値を
  そのまま複写）・`uploaded_at`（取込時刻）を設定して保存する。これにより
  `publish_answer_sync_service.sync_pending_answers`（ローカル→Web方向）が同じ行を
  再送しない（`quiz_answer_log.uploaded_at`列のdocstringに元から想定として記載されていた
  設計、単位4参照）
- 通信（`GET /publish/quiz/answers`の1回のHTTP呼び出し）が失敗した場合、ローカルへは
  何も反映しない（取得後にまとめて反映するため、部分的な反映は発生しない）
- tzinfoの正規化（`models.base.utcnow()`はtz-aware値を設定するがSQLiteのDateTime列は
  再読込時にtzinfoを失う）は`daily_message_service.py`に`_to_utc`として既に存在した処理と
  同一だったため、`app/models/base.py`へ`ensure_utc`として共通化し、既存の
  `daily_message_service.py`側もこちらを使うように変更した（CLAUDE.md DRYの原則。
  3箇所目の重複を避けるための集約で、`metrics_service.py`の似た処理は目的が異なる
  〈ローカル時刻への変換を伴う〉ため統合対象から除外した）

**観点別レビュー（dry/style/label-checker/auth/test-coverage-reviewer、2026-11-30並列実行）の
結果と対応**：

| 指摘元 | 重大度 | 内容 | 対応 |
| --- | --- | --- | --- |
| auth-reviewer | MEDIUM | 同一のWeb公開アカウントを複数のローカル端末（複数のローカルDB）で使う場合、照合キーの`local_question_id`は各ローカルDBのオートインクリメントIDであり端末間で衝突しうる（端末Aのid=5の回答が、端末Bのid=5の別の単語帳問題へ誤って適用される可能性）。アカウント境界を越える権限昇格・なりすましには該当しないが、データ整合性上の既知の制約 | **対応せず・記録のみ**：D-16「Web公開アカウントは1人1つ・ローカルの「公開」画面で初回に設定」は単一端末での運用を前提とした設計であり、複数端末での同時運用はMVPの想定外。10章に制約として追記した（項目11） |
| dry-reviewer | — | DRY違反は検出されず。既存の重複（`daily_message_service._to_utc`、`publish_local_service`内のリモート削除try/exceptの3箇所重複）を能動的に解消した点を評価する指摘のみ | 対応不要（指摘の重複排除は実装時に対応済み） |
| style-reviewer | LOW | `app/models/base.py`の`ensure_utc`docstring冒頭に余分な半角スペース | 修正済み |
| label-checker | — | ハードコーディング（ゼロハードコーディング違反）は検出されず。`ja.json`/`en.json`の新規キー対応も1対1で一致 | 対応不要 |
| test-coverage-reviewer | — | 専用エージェントのレビューはセッション中断により最終報告を得られなかったが、実測カバレッジ（`backend`3083件・`publish_server`165件・`frontend`2160件、いずれもカバレッジ100%・未カバー行0）で分岐網羅を別途確認した | 対応不要（代替手段で確認済み） |

**変更ファイル一覧**
- `backend/app/services/quiz_service.py`（`_advance_interval`共通化、`RemoteAnswerEvent`・
  `apply_remote_answers`追加）
- `backend/app/services/publish_answer_import_service.py`（新規：取得・二重取込防止・
  削除済み問題のスキップ・反映のオーケストレーション）
- `backend/app/services/publish_client_service.py`（`fetch_quiz_answers`追加）
- `backend/app/services/publish_local_service.py`（`import_remote_answers`追加）
- `backend/app/models/base.py`（`ensure_utc`追加）、`backend/app/services/
  daily_message_service.py`（`_to_utc`を`ensure_utc`へ統合、重複排除）
- `backend/app/schemas/publish.py`（`PublishImportAnswersResult`）、
  `backend/app/api/publish_settings.py`（`POST /publish/import-answers`）
- `publish_server/app/schemas/quiz.py`（`RemoteAnswerOut`・`RemoteAnswerListResult`）、
  `publish_server/app/api/publish.py`（`GET /publish/quiz/answers`）、
  `publish_server/app/services/publish_service.py`（`list_account_answer_records`）
- `frontend/src/api/publish.ts`（`importRemoteAnswers`）、`frontend/src/features/publish/
  usePublishTargets.ts`・`PublishTargetsSection.tsx`（「Web回答を取り込む」ボタン）、
  `frontend/src/locales/ja.json,en.json`（`publish.targets.importAnswersButton`等）、
  `frontend/src/types/api.d.ts`（`openapi-typescript`再生成、D-26）
- `backend/tests/test_quiz_service.py`（`apply_remote_answers`関連4件追加）、
  `backend/tests/test_publish_answer_import_service.py`（新規7件）、
  `backend/tests/test_publish_client_service.py`（`fetch_quiz_answers`関連2件追加）、
  `backend/tests/test_publish_local_service.py`（`import_remote_answers`関連2件追加）、
  `backend/tests/test_api_publish.py`（`/publish/import-answers`関連2件追加）
- `publish_server/tests/test_quiz_answer_import_api.py`（新規7件）
- `frontend/src/features/publish/PublishTargetsSection.test.tsx`（取り込みボタン関連1件追加）

**テスト観点**
- 正常系：Web回答の取込→ローカルの解答履歴・間隔への反映、既存の解答履歴より後ろの
  Web回答の単純追記
- 異常系：通信失敗時に何も反映されない（`fetch_quiz_answers`が例外になった時点でまだ
  ローカルへ反映していないことを明示的に検証）
- 二重取込防止：ローカルが既にアップロード済みの行がWebから返ってきても再取込しないこと
  （`client_answer_uuid`での判定）
- 順序の逆転：PCで後から誤答した後に、時系列上は先行するWebの正答を取り込む場合、
  時系列順に間隔を再計算すること（ナイーブに現在値へ積むと異なる結果になることをテストで
  明示的に区別）
- 削除済みデータ：既にローカルで削除された`quiz_question`を指す回答は、その1件だけ
  スキップし取込自体は失敗させないこと
- 認可境界：`GET /publish/quiz/answers`が他アカウントの回答を返さないこと、
  未認証アクセスが401になること
- 既存の単語帳成績（`vocab_answer_log`）・既存の出題間隔ロジックに回帰が無いこと
  （既存テストが全件成功、テスト数が減っていないことを確認済み）

**完了条件**：上記テスト全通過、カバレッジ100%（例外処理除く）、`ruff check`／`tsc`／`lint`通過

**デグレ確認項目**：既存`backend`（3051件起点）・`publish_server`（158件起点）・
`frontend`（2159件起点）のpytest/vitestが全件通過し、件数が減っていないことを確認済み

---

### 単位6：横断の最終確認・ドキュメント更新・3.0.0リリース準備

**状況（2026-12-02 実装完了、main未マージ）**：下記のとおり実施済み。影響範囲一覧と実差分の突き合わせ・横展開確認（対象外データの非混入、差分検知の網羅性）はいずれも問題なし。最終セキュリティレビューで10章項目10（CRITICAL）の対策を実施し、レビュー過程で新たにCRITICAL1件・HIGH2件・MEDIUM1件のセキュリティ上の指摘と、HIGH3件・MEDIUM2件のテスト品質上の指摘を発見・修正した（詳細下記）。`backend`3125件（本単位と無関係な既知の不具合によるテスト1件を除く、下記参照）・`publish_server`165件・`frontend`2160件・`publish_viewer`79件・`packages/schedule-gantt-shared`30件、いずれもカバレッジ100%（例外処理除く）で全テスト合格。`ruff check`／`ruff format --check`／`tsc -b`／`oxlint`／`osv-scanner`（475パッケージ、検出ゼロ）も通過。要件定義書・仕様書・設計書（データ構造編・ロジック・プロンプト編）・技術選定書・ヘルプ本文は、単位1〜5実装時に一度も更新されていなかったことが本単位の確認で判明したため、本単位で遡及反映した。

**影響範囲一覧と実差分の突き合わせ結果**：記載漏れ（Todo側の補記不足。実装自体は問題なし）が数件見つかった：`publish_server/app/constants/security.py`・`validation.py`・`app/middleware/security_headers.py`（単位1・2の変更ファイル一覧に個別記載が無かった）、`backend/app/models/__init__.py`・`frontend/src/App.tsx`（Publishモデル登録・ルート追加に伴う暗黙の変更）。実装漏れは検出されなかった。

**最終セキュリティレビュー（auth/injection/xss/secret/dependency/dry/style/test-coverage-reviewer、2026-12-01〜12-02並列実行）の結果と対応**：

| 指摘元 | 重大度 | 内容 | 対応 |
| --- | --- | --- | --- |
| auth-reviewer・injection-reviewer | CRITICAL | 10章項目10（ローカルAPIが`BIND_HOST="0.0.0.0"`かつ認証・CORS/Origin検証が無い） | 修正済み：`BIND_HOST`をループバック限定化＋`app/middleware/origin_guard.py`新設（詳細は10章項目10参照） |
| injection-reviewer | CRITICAL | `PATCH /settings`経由の`server_url`単独更新がSSRF検証（`_validate_server_url`）を一切通らずバイパスできた | 修正済み：検証を`app/services/publish_url_validation.py`へ切り出し、`settings_service._update_publish_connection`・`publish_local_service.connect_with_new_account`等の両経路から呼ぶよう統合 |
| injection-reviewer | HIGH | `_validate_server_url`がホスト名をDNS解決せず、`127.0.0.1.nip.io`等の内部アドレスへ解決する公開ドメイン名で検証を迂回できた。末尾ドット付きFQDN（`localhost.`）も迂回できた | 修正済み：`socket.getaddrinfo`で解決した全アドレスを検査するよう変更。ホスト名の正規化（`rstrip(".")`）も追加 |
| injection-reviewer | MEDIUM | `origin_guard.py`が不正な形式のOriginヘッダ（閉じ括弧の無いIPv6ブラケット表記）で未捕捉の`ValueError`を送出し、意図した403ではなく500エラーになっていた | 修正済み：例外を捕捉し安全側（拒否）に倒すよう修正 |
| auth-reviewer | HIGH（受容） | BIND_HOST・Origin検証の2段対策は、同一PC上の別Windowsユーザー・Originヘッダを送らない非ブラウザのローカルプロセスからの到達は防げない | **対応せず・記録**：単一利用者・単一端末前提（D-16等）の想定外とする。根本対応は既存の全ローカルAPIに影響するアプリ全体の設計変更のため本単位の範囲外。`docs/OPERATIONS/05_セキュリティインシデント対応.md`5.6に既知の残存リスクとして記録 |
| xss-reviewer | MEDIUM | 公開ビューア（`publish_viewer/`）自身にCSPヘッダの推奨値がドキュメント化・設定されていなかった（publish_server側のCSPは維持されているが、HTMLを配信する公開ビューア自身には適用されない） | 修正済み：`docs/INFRASTRUCTURE.md`9章に推奨ヘッダ値とRenderダッシュボードでの設定方法（一次ソース確認済み）を追記 |
| （デグレ確認で発覚、観点別レビューの対象外） | — | 公開ビューアを別サブドメインで配信する構成にすると、`publish_viewer/src/api/client.ts`のAPI接続先が相対パス`/api/v1`固定のため到達できない（単位3時点の実機検証がいずれも開発環境のVite proxy経由だったため表面化しなかった） | 修正済み：ビルド時環境変数`VITE_API_BASE_URL`で切替可能にした（`src/vite-env.d.ts`新設） |
| （デグレ確認で発覚） | — | npm workspaces環境で`frontend`・`publish_viewer`の一部テストファイルが「Reactの実体が2つ読み込まれる」ことによる`useState`等の例外で失敗することがあった（`schedule-gantt-shared`をパッケージ名でimportする際のVite依存最適化の既知の挙動） | 修正済み：`frontend/vite.config.ts`・`publish_viewer/vite.config.ts`に`resolve.dedupe: ['react', 'react-dom']`を追加 |
| test-coverage-reviewer | HIGH | `connect_with_existing_account`（`/connection/login`）のSSRF拒否が、サービス層・API層のどちらにも失敗系テストが0件だった | 修正済み：両層にパラメトライズ済みの拒否テストを追加 |
| test-coverage-reviewer | HIGH | DNS複数レコード時の`any()`判定（1件でも内部アドレスなら拒否）が、常に単一要素を返すモックでしか検証されておらず、`resolved[0]`だけを見る退行を検知できなかった | 修正済み：複数アドレス（内部混在・全件公開の両方）を返すモックのテストを追加 |
| test-coverage-reviewer | HIGH | `_is_internal_address`のIPv6ゾーンID手動split処理が、実機検証の結果、(1)`ipaddress`がPython 3.9以降ネイティブにゾーンID表記を解釈できるため不要、(2)実際の`socket.getaddrinfo`の戻り値にはゾーンIDが含まれないため到達不能、という二重の理由で死んだコードだった | 修正済み：手動split処理を削除し`ipaddress`のネイティブ対応に一本化。`is_reserved`項が他の判定条件に隠れて単独の決定要因として検証されていなかった点も、実機で確認した専用アドレスでテストを追加 |
| test-coverage-reviewer | MEDIUM | `origin_guard.py`の`_UNSAFE_METHODS`4種のうちPATCHだけ個別テストが無かった | 修正済み：PATCHの拒否テストを追加 |
| test-coverage-reviewer | MEDIUM | DNS解決モックが呼び出し引数（ホスト名）を検査しておらず、誤ったホスト名を渡すバグを検知できなかった | 修正済み：呼び出し引数を記録して検証するテストを追加 |
| dry-reviewer | MEDIUM | `test_publish_local_service.py`・`test_api_publish.py`に完全に同一の`_mock_public_dns`ヘルパーが重複していた | 修正済み：既存の`tests/publish_local_helpers.py`（横断共有ヘルパーの既存の置き場所）へ`mock_public_dns`として切り出し、両ファイルから共用するよう統一 |
| style-reviewer | LOW | `test_publish_local_service.py`のコメントが削除済みの`_validate_server_url`（旧private関数名）を参照していた | 修正済み：`publish_url_validation.validate_server_url`（移動後の名称）を参照するよう修正 |
| dependency-reviewer | LOW（対応不要） | 内部ワークスペースパッケージ名`schedule-gantt-shared`が公開npmレジストリに未登録で、将来のdependency confusionの理論上のリスク | **対応せず・記録**：現状`npm ci`運用で実害なし。スコープ付き命名（`@michinari/...`）への変更は本単位の範囲外（新しい機能を追加しない方針、かつnpm workspaces全体の命名変更は影響範囲が広い）として見送る |
| auth-reviewer（dependency-reviewer経由で再確認） | — | `keyring`のPyInstaller(onefile)互換性問題（D-19でDPAPI直接呼び出しを採用した根拠）が本レビュー時点でも未解決か | 確認済み：GitHub公式Issue（`jaraco/keyring#591`）が2026-12-02時点でも`open`のまま3年近く動きが無く、D-19の判断は継続して妥当 |
| secret-reviewer / dry-reviewer（上記以外） / style-reviewer（上記以外） | — | 上記以外の指摘 | 問題なし、または軽微（LOW）の改善提案のみ（対応不要と判断） |

**デグレ確認で発見した、本単位と無関係な既存の不具合（修正せず報告のみ）**：`backend/tests/test_api_schedule_revision.py::test_generate_endpoint_returns_null_proposal_when_auto_has_no_delay`が実際のカレンダー日付が2026-12-02になった時点で失敗するようになった（`_TODAY_ISO = "2026-11-25"`というハードコードされた日付リテラルに依存しており、過去に同種の問題が解消された別件〈PR #148〉と同じ病理が別のテストファイルに残っていたもの）。Web公開機能・単位6の変更とは無関係（スケジュール修正案機能側の既存バグ）のため、本単位では修正しない。

**変更ファイル一覧**
- `backend/app/constants/desktop.py`（`BIND_HOST`をループバック限定へ変更）
- `backend/app/middleware/origin_guard.py`（新規）、`backend/app/main.py`（登録追加）
- `backend/app/services/publish_url_validation.py`（新規、SSRF検証の切り出し＋DNS解決対応）、`backend/app/services/publish_local_service.py`・`backend/app/services/settings_service.py`（検証呼び出しの統合）
- `backend/tests/test_origin_guard.py`・`test_publish_url_validation.py`（新規）、`test_desktop_urls.py`・`test_publish_local_service.py`・`test_settings_service.py`・`test_api_settings.py`・`test_api_publish.py`（既存ファイルへ追加）
- `backend/pyproject.toml`・`frontend/package.json`のバージョンを3.0.0化（`backend/uv.lock`も追従）
- `frontend/vite.config.ts`・`publish_viewer/vite.config.ts`（React dedupe設定追加）、`publish_viewer/src/api/client.ts`・`src/vite-env.d.ts`（新規、API接続先の環境変数対応）
- `.gitignore`（`*.tsbuildinfo`を追加）
- `README.md`（Web公開機能の説明・プライバシー注記を追加）
- `docs/INFRASTRUCTURE.md`（v1.0、CSP推奨値・デプロイ手順最終化・11章「運用（アカウント削除・公開停止）」新設）
- `docs/OPERATIONS/03_Git_ブランチ運用.md`（新規トップレベルディレクトリとブランチ運用の関係を追記）、`05_セキュリティインシデント対応.md`（Web公開APIトークンのローテーション手順・既知の残存リスクを追記）、`07_デプロイ/7.7_Web公開サービスのデプロイ.md`（新規）＋`index.md`
- `docs/要件定義書_ミチナリ_v1.1.md`（R-209〜R-217新設）
- `docs/仕様書_ミチナリ_v1.1.md`＋分割フォルダ（SC-23・SC-24新設、機能一覧・画面一覧・バリデーション方針に追記）
- `docs/設計書_データ構造編_ミチナリ_v1.1.md`＋分割フォルダ（新規テーブル・API一覧・ディレクトリ構成・信頼境界・STRIDE表を更新）
- `docs/設計書_ロジック・プロンプト編_ミチナリ_v1.1.md`＋分割フォルダ（32章新設：差分検知ロジック、17.15.5：Web回答取込時の間隔再計算）
- `docs/技術選定書_ミチナリ_v1.0.md`（10章新設：Web公開サービスの技術選定）
- `frontend/src/locales/ja.json`・`en.json`（ヘルプ本文「Web公開」セクション新設）、`frontend/src/features/help/helpContent.ts`、`backend/app/content/help_content.json`（再生成）
- `docs/release-notes/v3.0.0.md`（新規）、`docs/release-notes/README.md`（表に追記）

**テスト観点**
- 全体回帰：`backend`・`publish_server`・`frontend`・`publish_viewer`・`packages/schedule-gantt-shared`それぞれの全テスト（実施済み、上記「状況」参照）
- 配布パッケージビルド（`backend/tests/test_build_package_package.py`等。既存DB〈2.12.0相当〉から3.0.0への移行マイグレーションテストを含む）
- 新規セキュリティ修正の専用テスト：Origin検証（ループバック・外部オリジン・不正形式・4メソッド個別）、SSRF検証（DNS解決・内部アドレス・末尾ドット・解決失敗）、`PATCH /settings`経由のバイパス再現防止

**完了条件**：全ドキュメント更新（完了）、`release.bat`実行可能な状態（完了。マージ・リリース実行は利用者の依頼があるまで行わない）

**デグレ確認項目**：既存リリースフロー（`release.bat`→`scripts/release.py`）がpublish_server追加後も動作すること（コード変更なし、未検証。実際のリリース実行時に確認する）。既存`backend`・`frontend`の全テストが減らずに合格すること（確認済み）

---

### 単位7：公開ビューアの同一オリジン配信化（ドメイン不要化、D-30）

**状況（2026-12-03 実装完了、main未マージ）**：単位6のドキュメントをもとに利用者が実際にRenderへデプロイを進めたところ、D-30の経緯のとおり「独自ドメインが無いとログイン後の閲覧・回答が一切できない」ことが判明した。利用者から「ドメイン取得はしない・コストは極力かけない・セキュリティは最優先」という条件で対応を依頼され、影響範囲の確定→本節の作成→実装、の順で対応した。

**背景・経緯**：
1. publish_server（Render、`https://michinari.onrender.com`）のデプロイ自体は複数の実機トラブルを経て成功した（下記「実機デプロイで判明した問題」参照）
2. ヘルスチェック成功後、公開ビューアを別オリジン（単位3の構成）でデプロイしようとした段階で、SameSite=Strictセッションcookieが無料ホスティングの既定ドメイン間では機能しないことが判明（D-30参照）
3. 独自ドメイン取得という選択肢を提示したが、利用者はドメイン取得を望まず、同一オリジン配信への構成変更を依頼した

**実機デプロイで判明した問題（単位6のドキュメントの誤り・不足、本節で是正済み）**：
- Render の Build Command と Start Command を取り違えて設定しても気づきにくく、実際に利用者が取り違えて `pip install -r requirements.txt`（既定値）のままデプロイし「Exited with status 1 while building your code」で失敗した。`docs/INFRASTRUCTURE.md`の手順自体は正しかったが、どちらの欄に何を書くべきかをより明示する必要があった（本節で是正）
- Supabaseの「Direct connection」はIPv6アドレスにしか解決されず、RenderにIPv6到達性が無いため`Network is unreachable`で接続できなかった。IPv4対応の「Session pooler」接続（ユーザー名の形式も異なる：`postgres`→`postgres.<project-ref>`）へ切り替える必要があった（`docs/INFRASTRUCTURE.md`に未記載だった一次情報源：[Supabase公式トラブルシューティング](https://supabase.com/docs/guides/troubleshooting/supabase--your-network-ipv4-and-ipv6-compatibility-cHe3BP)）
- Renderの既定ドメイン（`*.onrender.com`）がPublic Suffix Listに登録されており、同じ`onrender.com`配下でも別サイト扱いになることが、デプロイ前のドキュメント調査では見落とされていた（D-30の根本原因）

**設計上の決定（本節で確定）**：
- 公開ビューアの静的ファイル（`publish_viewer/dist/`の内容）を、publish_server自身が`app.mount("/", ...)`で配信する（`backend/app/main.py`の`_SpaStaticFiles`と同じ実装を複製。別デプロイ単位のためimportしない、D-12・D-23）
- publish_serverのホスティング先（Renderの Python Native Environment）にはNode.js/npmが無い前提のため、ビューアのビルドは開発者の手元で行い、ビルド結果（`publish_server/static_viewer/`）をリポジトリへコミットしてデプロイする（`backend/scripts/build_package.py`がPyInstaller配布物へ`frontend/dist`を事前ビルドして同梱するのと同じ考え方）。新設した`publish_server/scripts/build_viewer.py`がこの手順を自動化する
- CSPをパス別に分離した（`app/middleware/security_headers.py`）：`/api/*`・`/health`は引き続き`default-src 'none'`の厳格なCSP、それ以外（公開ビューアの静的配信）は`default-src 'self'`系のCSP（自オリジンのスクリプト・スタイル・API通信のみ許可）。公開ビューアは生HTML挿入系APIを使わない設計（xss-reviewerレビュー2026-12-01で確認済み）のため、CSPは将来の依存ライブラリの脆弱性等に備えた多層防御の位置づけ
- 単位3の別オリジン構成（独自ドメインを持つ利用者向け）は廃止せず、選択肢として維持する。`PUBLISH_CORS_ALLOWED_ORIGINS`が空ならCORSミドルウェア自体を追加しない既存の設計（同一オリジン時は不要）、設定されていれば有効化する既存の設計、どちらも変更していない
- `publish_viewer/src/api/client.ts`の`VITE_API_BASE_URL`（単位6で追加）は、同一オリジン配信では**設定しない**（既定の相対パス`/api/v1`のままでよい）。別オリジン構成で使う場合のみ引き続き設定する

**観点別レビュー（auth/xss-reviewer、2026-12-03並列実行。注入系の新規入力面が無いためinjection-reviewerは対象外とした）の結果と対応**：

| 指摘元 | 重大度 | 内容 | 対応 |
| --- | --- | --- | --- |
| （実装時に自己発見、レビュー前に修正済み） | — | `app/main.py`で`from fastapi.exceptions import HTTPException`を誤ってimportしていた。FastAPIの`HTTPException`はStarletteの`HTTPException`のサブクラスであり別クラスのため、Starlette内部（`staticfiles.py`）が送出する基底クラスの例外を`_SpaStaticFiles.get_response`の`except HTTPException`節が捕捉できず、SPAフォールバックが機能していなかった（`backend/app/main.py`と同じ`from starlette.exceptions import HTTPException`に修正、自動テストで検出） | 修正済み |
| auth-reviewer | — | セッションCookie（SameSite=Strict）・CSRF検証は同一オリジン配信化により後退しておらず、むしろ「意図した防御が実際に機能する」状態に改善された。静的マウントとAPIルートの優先順位、CORSとの共存にも問題なし | 問題なし |
| auth-reviewer | LOW（保守性） | `security_headers.py`の`_API_PATH_PREFIXES`/`_API_EXACT_PATHS`が`main.py`のルーター登録と手動同期前提。将来`/api/`・`/health`以外のプレフィックスでJSON APIを追加すると、気付かず緩いCSPが適用されるリスクがある | **対応せず・記録**：現状の全APIルーターは`/api/v1`配下と`/health`のみで実害なし。新規ルーター追加時に見落とさないよう本表に記録する |
| （auth-reviewerの調査で判明、指摘外の副次的発見） | 情報 | FastAPI既定の`/openapi.json`・`/docs`・`/redoc`（Swagger UI/ReDoc）は`/api/`接頭辞にも`/health`にも一致しないため、`_is_api_path`の判定上は「ビューア」としてCSP`default-src 'self'`系が適用される。Swagger UIは既定でCDN読み込みのJS/CSSに依存するため、このCSPのもとでは正しく表示されない（単位1時点の`default-src 'none'`でも同様に機能しなかったため、今回の変更による後退ではない） | **対応せず・記録**：セキュリティ上の後退ではない（表示が壊れるだけで、情報漏洩等の実害はない）。本番でAPIドキュメントUIを無効化するかどうかは別途の運用判断であり、本単位の範囲外とする |
| xss-reviewer | — | CSP値（`default-src 'self'`系）は妥当。ビルド済み`static_viewer/`にインラインスクリプト・スタイルは無く`'unsafe-inline'`は不要。公開ビューアの各画面に生HTML挿入系APIの使用なし。MIMEスニッフィング対策（`nosniff`）はパス分岐の外側で全レスポンスに適用されており、同一オリジン混在後も後退していない。`_is_api_path`とビューアのルーティング（`publish_viewer/src/constants/routes.ts`）に衝突なし | 問題なし |
| xss-reviewer | LOW（テストカバレッジ） | `nosniff`等の共通ヘッダが静的配信レスポンスにも付くことを直接assertする回帰テストが無かった | 修正済み：`test_viewer_response_still_has_common_security_headers`を追加 |
| dry-reviewer | MEDIUM | `scripts/build_viewer.py`の`_clear_directory_contents`が、`backend/scripts/build_package.py`の`_rmtree_with_retry`/`_rename_with_retry`と同じ目的（OneDrive同期待ちへのリトライ）を別々の実装で持っていた（別venv・別pyproject.tomlのため共通モジュール化はしないが、片手落ち修正のリスクを相互参照コメントで軽減すべき） | 修正済み：両者を相互参照するコメントを追加。あわせて`_clear_directory_contents`内でディレクトリ・ファイルいずれも同じ`_remove_with_retry`経由にし、ファイル削除だけ再試行機構を経由しない非対称な実装（test-coverage-reviewer指摘と同根）も解消 |
| dry-reviewer | LOW | `_SpaStaticFiles`の複製（`backend/app/main.py`と同一実装）自体はD-12/D-23/D-24の設計方針により許容されるが、将来どちらか一方だけ修正される「片手落ち」リスクへの備えが無い | **対応せず・記録**：両ファイルを変更する際は互いを確認する旨、既存のコメントで既に言及済みと判断。新たな機械的同期の仕組みは本単位の範囲外 |
| test-coverage-reviewer | MEDIUM | `_is_api_path`の前方一致ブランチ（`/api/`接頭辞）で実際にAPI用CSPが適用されることを直接assertするテストが無かった（`/health`の完全一致ブランチのみ検証済み） | 修正済み：`test_api_v1_prefixed_path_gets_the_strict_api_csp`を追加 |
| test-coverage-reviewer | MEDIUM〜HIGH | `scripts/build_viewer.py`の`_clear_directory_contents`に単体テストが無かった（`backend/scripts/build_package.py`の同種のリトライ処理は手厚くテストされており、本プロジェクトの実質的な慣習から外れていた）。ディレクトリのみ再試行対象で、ファイルの削除は無防備に例外伝播する非対称な実装だった | 修正済み：`publish_server/tests/test_build_viewer.py`を新設（`pyproject.toml`に`pythonpath = ["scripts"]`を追加し`backend`と同じ方式でimport可能にした）。`_remove_with_retry`へ共通化しファイル・ディレクトリどちらも再試行対象に統一 |
| test-coverage-reviewer | LOW | `resolve_viewer_dist_dir()`の既定の戻り値（`"static_viewer"`という配置先パス）自体を検証する素のテストが無く、`scripts/build_viewer.py`側の出力先パスと別々にハードコードされていたため、片方だけ変更した際のズレをどのテストも検知できなかった | 修正済み：配置先パスを`app/constants/paths.py`（新規）の`VIEWER_DIST_DIR`へ一元化し、`app/main.py`・`scripts/build_viewer.py`の両方がそこから参照するよう変更。`test_resolve_viewer_dist_dir_returns_the_shared_constant`を追加 |
| test-coverage-reviewer | LOW（対応不要） | FastAPI既定の`/openapi.json`・`/docs`・`/redoc`はCSP分類上「ビューア」側（`default-src 'self'`系）になり、Swagger UIの既定のCDN読み込みスクリプトはブロックされる | **対応せず・記録**：単位1時点の`default-src 'none'`でも同様に機能しておらず、新規の退行ではない。本番でAPIドキュメントUIを提供するかは別途の運用判断（10章項目10の副次的発見と同様の性質） |

**変更ファイル一覧**
- `publish_server/app/main.py`（`_SpaStaticFiles`・`resolve_viewer_dist_dir`新設、静的マウント追加）
- `publish_server/app/middleware/security_headers.py`（CSPのパス別分離）
- `publish_server/scripts/build_viewer.py`（新規、ビューアのビルド＋配置スクリプト）
- `publish_server/static_viewer/`（新規、ビルド済み公開ビューアの静的ファイル。通常は`dist/`系ディレクトリはgitignore対象だが、Render側にNode.jsが無いため例外的にコミット対象とする）
- `publish_server/tests/test_static_viewer.py`・`test_build_viewer.py`（いずれも新規）
- `publish_server/app/constants/paths.py`（新規、配信先パス`VIEWER_DIST_DIR`を`app/main.py`・`scripts/build_viewer.py`で共有する定数モジュール。レビュー指摘を受けて単位7内で追加）
- `publish_server/pyproject.toml`（`pythonpath = ["scripts"]`を追加、`backend/pyproject.toml`と同方式で`scripts/build_viewer.py`をテストから`import build_viewer`できるようにする）
- `docs/INFRASTRUCTURE.md`（同一オリジン配信を既定の構成として書き直し、別オリジン構成〈単位3〉は選択肢として残す。Supabase Session pooler・Render Build/Start Commandの取り違え防止・ドメイン不要の構成を反映）
- `docs/開発Todo_Web公開_v1.0.md`（本節、D-30）
- `docs/技術選定書_ミチナリ_v1.0.md` 10章（公開ビューアの配信方式の記載を更新）
- `README.md`（開発者向け情報の説明文を微修正）
- `docs/CODING_RULES.md`（置き場所ルールに`static_viewer/`の例外〈ビルド成果物だがコミット対象〉を追記）
- `docs/OPERATIONS/07_デプロイ/7.7_Web公開サービスのデプロイ.md`（既定構成〈同一オリジン〉を前提にした更新手順へ書き直し。ビューア変更時は`build_viewer.py`の再実行が必要である旨を明記）
- `publish_viewer/src/types/api.d.ts`（`npm run generate:api-types`の再実行による型の追加反映。単位5で新設した`GET /publish/quiz/answers`の型が未反映のまま残っていたことに気づき解消。本節の変更ではなく過去の反映漏れの是正）

**テスト観点**
- 静的配信：ルート（`/`）でindex.htmlが返ること、クライアント側ルート（`/goals/1`等）がindex.htmlへフォールバックすること、ハッシュ付きアセットには`no-cache`を付与しないこと
- 優先順位：`/health`・`/api/v1/*`が静的配信より優先して解決されること
- CSP：APIパスには`default-src 'none'`、それ以外には`default-src 'self'`系が適用されること（共通ヘッダ`nosniff`等も静的配信側に引き続き付与されること）
- 未ビルド時（`static_viewer/`不在）はマウント自体をスキップし、APIのみのサービスとして動作すること（単位3の別オリジン構成、またはビルド前の開発環境との互換性）
- 実機検証：`uv run uvicorn app.main:app`で実際に起動し、ビルド済みの`static_viewer/`を使って`/`・`/health`・`/api/v1/auth/login`・静的アセットの応答とCSPヘッダを直接確認した（2026-12-02実施）

**完了条件**：上記テスト全通過（publish_server 182件、カバレッジ100%）、`ruff check`／`ruff format --check`通過、観点別レビュー完了（auth/xss/dry/style/test-coverage-reviewerすべて確認済み）

**デグレ確認項目**：既存`publish_server`の165件（単位1〜6時点）が全件通過すること（確認済み）。単位3の別オリジン構成（独自ドメインを持つ利用者が今後選ぶ場合）の既存コード（`publish_viewer/`・CORS設定）に影響がないこと（確認済み）。`publish_viewer`79件・`tsc -b`、`frontend`2160件も再確認し通過（確認済み）。`backend`3126件（本単位で修正した`test_api_schedule_revision.py`の日付動的化を含む）・OSVスキャン（475パッケージ、検出ゼロ）も確認済み

**本単位と無関係な既存バグの修正（デグレ確認中に発覚）**：`backend/tests/test_api_schedule_revision.py`の日付リテラル依存（v1.6で「修正せず記録のみ」としていたもの）を、本単位の作業の一環でついでに修正した（`dt.date.today()`基準の動的な日付へ変更、既存の`test_api_dashboard.py`等と同じ慣例に統一）。Web公開機能のロジックには一切変更無し。`backend`全3126件がカバレッジ100%で通過することを確認した。

---

### 単位8：常時起動化とDB移行（Render無料インスタンス維持・Supabase→Neon、D-31〜D-39）

**状況（2026-12-07 利用者承認済み・実装完了）**：単位7までの構成（Render無料Webサービス＋Supabase）で社内向けに実運用を開始したところ、以下3つの運用課題が判明したため、利用者から常時起動化とDB移行の依頼を受けた。利用者承認後、`/healthz`新設・DB接続プール設定・移行用接続先の分離（`resolve_migration_database_url`）・環境変数2本化・起動維持ワークフロー・pg_dumpバックアップワークフロー（GPG暗号化込み）・`docs/INFRASTRUCTURE.md` v2.1改訂を実装し、`dry-reviewer`・`test-coverage-reviewer`・`secret-reviewer`の最終レビュー指摘（パス定数化、プール設定のテスト追従、バックアップ暗号化）をすべて反映した（publish_server既存182件＋新規12件＝194件すべて合格、カバレッジ100%。新規12件の内訳：`test_health.py`3件・`test_database.py`3件・`test_config.py`5件・`test_security_headers.py`1件）。ソースコード・ワークフローの実装はすべて完了。デプロイ（11章手順）は利用者作業のため未実施。

**背景・経緯**：
1. 同じRenderワークスペース（Hobby）で、別の公開サービスDefrago（社外向け、DBはNeonプロジェクト「mindflow」）を無料インスタンスで運用しており、GitHub Actionsで5分おきにアクセスして起動を維持していた
2. Render無料Webサービスは15分アクセスが無いとスピンダウンし、復帰に約1分かかる（[Render公式](https://render.com/docs/free)："Render spins down a Free web service that goes 15 minutes without receiving any inbound traffic."）。無料インスタンス時間はワークスペース全体で月750時間の共有枠（同上："Render grants 750 Free instance hours to each workspace per calendar month."）であり、ミチナリとDefragoの両方を無料インスタンスで常時起動させると枠を超える
3. Supabase Freeプランは約1週間アクセスが少ないとプロジェクトが一時停止し、手動再開が必要（[Supabase公式](https://supabase.com/docs/guides/platform/free-project-pausing)）
4. 既存の`GET /health`（`publish_server/app/api/health.py:14-23`）はDBへ`SELECT 1`する実装であり、これをcron・ヘルスチェックの宛先に使うと、Neonへ移行した場合にコンピュートが自動停止（scale to zero）できなくなり、Neon Freeの月100 CU時間枠を使い切ってしまう（[Neon公式](https://neon.com/docs/introduction/scale-to-zero)、[Neon公式](https://neon.com/faqs/free-plan-limits-and-quotas)）

**決定事項**：D-31〜D-39（2章参照）。要点：
- Defragoを有料Starterインスタンスへ変更し起動維持cronを停止する作業は、本書の対象外（Defragoリポジトリ側で別途実施）。これにより750時間の無料枠をミチナリが単独で使える（31日の月でも744時間で収まる）
- DBへアクセスしない`GET /healthz`を新設し、Renderのヘルスチェックパス・起動維持cronの宛先をそちらに変更する（既存`/health`はデプロイ後確認用に残す、D-31）
- `publish_server/app/database.py`にNeonのscale to zeroと相性の良いプール設定（`pool_recycle=280`等、Defragoの実績値）を追加する（D-32）
- DB接続はプーリング接続（アプリ本体）と直接接続（Alembicマイグレーション）を使い分ける（D-33）
- DBをSupabaseからNeon Free（ミチナリ専用の新規プロジェクト）へ移行する（D-34）
- 起動維持はGitHub Actions（`*/5 * * * *`、宛先`/healthz`）を第一候補とする（D-35）

**2026-12-06利用者確認済み（D-33・D-35・D-36・D-37・D-39、10章項目12〜16）**：環境変数2本化／GitHub Actions+外部cron併用／データ移行せず作り直す／軽量な定期pg_dump追加（secret-reviewer指摘反映で暗号化必須に変更）／Supabase削除は11章手順9の動作確認後すぐ。全5件確認済みのため10章の「要確認」は解消した

**実装タスク（利用者承認後）**：
- `publish_server/app/api/health.py`：`/healthz`新設（DBアクセスなし、固定レスポンス、認証不要）。`publish_server/tests/test_health.py`にDB非アクセスを保証するテストを追加
- `publish_server/app/database.py`：プール設定追加（D-32）。`publish_server/tests/test_database.py`に設定値のテストを追加
- `publish_server/app/config.py`：接続URLの環境変数構成の変更（D-33の確認結果に応じる）。`tests/test_config.py`を更新
- `.github/workflows/publish-server-keepalive.yml`：起動維持ワークフロー新規作成（完了）
- `.github/workflows/publish-server-backup.yml`：D-37の軽量な定期`pg_dump`バックアップワークフロー新規作成（**完了・2026-12-07**。Publicリポジトリでのartifact露出懸念〈secret-reviewer2026-12-06・CRITICAL〉を踏まえ、`pg_dump`出力をGPG対称暗号化〈`PUBLISH_BACKUP_PASSPHRASE`〉してからartifactへ保存する設計で作成。GitHub Secretsの登録・初回動作確認は利用者作業〈11章手順8〉）
- `docs/INFRASTRUCTURE.md`：v2.1へ改訂（1・2・3・6・7章、変更履歴記録）
- 11章（新設・本書作成時点で追加済み）：利用者作業手順書

**テスト観点**：`/healthz`がDBに触れないことの直接assert、プール設定値の直接assert、既存`/health`・既存機能への回帰がないこと

**完了条件（未達成）**：上記実装・テスト・ドキュメント更新完了、デプロイ後に起動維持アクセス中もNeonのコンピュートが自動停止すること（アイドル時にIdleになること）を確認、数日後にNeonのCU時間使用量とRenderの無料インスタンス残時間を確認

**デグレ確認項目**：既存`/health`・既存の全API・既存テストに影響がないこと。同一オリジン配信（D-30）・既存のセキュリティ実装（Argon2id・CSRF・CSP・ボディサイズ上限・ログイン試行制限）が後退しないこと

---

### 単位9：公開対象の絞り込みと自動公開停止の拡大（D-04・D-27改訂）

**状況（2026-12-11 実装完了）**：利用者から「PMP試験目標（資格試験目標）でスケジュールと単語帳を設定し公開したが、単語帳は公開されたがスケジュールが公開されていない」との報告を受けて調査した結果、原因は不具合ではなく、既存の「Web公開設定」画面がGANTT・VOCABの2対象を同じ目標名のフラットな行として並列表示していたため、利用者が単語帳の行だけチェックして公開していたことが判明した（両者を見分ける手段が画面上に無かった）。

この報告を起点に利用者とUI再設計を協議し、以下を確定した：
- 画面を「目標一覧→目標ごとの詳細設定（ガント・単語帳が既定で両方選択済み）→確認→公開」の2階層へ再設計する（目標一覧のクリックで詳細設定画面へ遷移）
- 公開機能の対象を資格試験（EXAM）かつ進行中（ACTIVE）の目標に限定する（仕事目標は公開対象外。D-04改訂）
- チェックを外した状態で「公開する」を押しても公開停止にはならないため、個別の「公開停止」ボタンは維持する
- 一時停止もACTIVEではない状態であるため、自動公開停止のトリガーに追加する（D-27改訂）。削除・完了・中断・一時停止のいずれも、対象目標にWeb公開中のデータがある場合は確認ダイアログに「公開を停止し、Web上のデータも完全に削除される。再開・再公開すれば再度公開できる」旨の警告を重ねて表示する

**実装内容**：
- バックエンド：`publish_local_service.list_publish_targets()`をEXAM×ACTIVE目標のみに絞り込み、`publish_targets()`にも同じ制約の境界検証を追加（新規`PublishTargetNotEligibleError`→`PUBLISH_TARGET_NOT_ELIGIBLE`、`app/api/errors.py`）。`PublishTargetView`・`PublishTargetRead`から`is_work_goal`フィールドを削除（WORK目標が候補に出ない以上不要）。`PublishUnpublishReason`に`GOAL_PAUSED`を追加し、`POST /goals/{goal_id}/pause`から`unpublish_goal_targets_best_effort`を呼ぶよう変更（`app/api/goals.py`、既存の削除・完了・中断と同じ「状態変更のコミットを先に確定させ、後処理の失敗で本体操作を失敗させない」慣用句）
- フロントエンド：`PublishTargetsSection`を目標一覧→詳細→確認の3モードへ再構成（状態管理は`usePublishTargets`、ミューテーションは複雑度対策で`usePublishTargetMutations`へ分離）。目標単位のグルーピングは`publishTargetKey.ts`の`groupTargetsByGoal`に集約（DRY、target-level判定と同じファイル）。行の表示名は目標名・デッキ名ではなく種別固定の文言（`publish.targets.ganttLabel`／`vocabLabel`）にし、元の不具合の再発を防止。`DeleteGoalModal`が既に備えていた`hasPublishedTargetsForGoal`問い合わせの仕組みを`GoalEndModal`（完了・中断）と新規`PauseConfirmModal`（一時停止、確認モーダルを新設）にも適用し、共通ロケール`goals.publishCascadeWarning`で警告文を重複定義しない
- OpenAPI型（`frontend/src/types/api.d.ts`）を再生成し、`is_work_goal`除去・`GOAL_PAUSED`追加を反映。ロケール（`ja.json`／`en.json`）の不要キー（`workGoalWarning`・`confirmWorkGoalNotice`）を削除し、新規キーを追加

**セッション中の付帯対応（本単位と並行）**：作業ブランチ`dev/2026-11-11`が、マージ済みのPRに後から加わった1件の自動コミットにより`origin/main`からの到達性判定が狂い、約1ヶ月分（213コミット）遅れたまま放置されていたインシデントが発覚（`docs/OPERATIONS/03_Git_ブランチ運用.md`に原因・経緯を記録）。利用者の指示により、「作業着手前に`origin/main`の最新性を確認し、確認できなければ開発しない」旨をCLAUDE.md「開発開始時」項目6として標準ルール化した上で、最新の`main`から本ブランチ（`dev/2026-12-11`）を作り直し、本単位を実装した。

**テスト**：`backend/tests/test_publish_local_service.py`・`test_api_publish.py`に、EXAM×ACTIVE限定の絞り込み・境界検証・一時停止の自動公開停止を検証するテストを追加。既存の完了・中断・削除の自動公開停止テストはEXAM×ACTIVE前提に合わせて更新（READING/WORK固定データから作り直し）。フロントエンドは`PublishTargetsSection`・`PublishTargetRow`・`PublishConfirmList`・`GoalEndModal`・新規`PauseConfirmModal`・`GoalDetailPage`のテストを更新・追加。backend全体`pytest`・frontend全体`vitest`・`tsc --noEmit`・`oxlint`がいずれも既存の無関係な警告1件（`DayTypeDefaultsCard`の関数行数、本単位と無関係）を除き合格することを確認済み。

**デグレ確認項目**：READING・WORK目標が候補一覧・公開APIのいずれからも一切選べないこと、既存の削除時カスケード削除（D-27・D-28）・同期（`sync_all_published`）・Web回答取込（`import_remote_answers`）の挙動が変わらないこと。

---

### 単位10：単語帳の分割保存・統合表示（D-42〜D-44）

**状況（2026-12-29 実装完了）**：v1.15で設計協議のみ確定していたD-42〜D-44を実装した。

**実装内容**：
- `publish_server/app/models/snapshot_vocab.py`：`PublishedVocabDeck`に`chunk_index`列を追加（既定0）。ユニーク制約を`(account_id, local_deck_id)`→`(account_id, local_deck_id, chunk_index)`に変更。Alembicマイグレーション`098d784ceb85_d42_vocab_deck_chunk_index.py`を新規作成（upgrade/downgrade双方をSQLiteで動作確認済み）
- `publish_service.py`：件数超過エラー（`TooManyItemsError`）を廃止し、`upsert_vocab_deck`が受信カードを`max_vocab_cards`件ごとに分割して複数チャンク行へupsertするよう変更。余剰チャンクは削除し、全操作後に1回の`db.commit()`で確定（D-44のロールバック安全性）
- `view_service.py`：`list_vocab_decks`・`get_vocab_deck`（→`get_vocab_deck_group`）を`local_deck_id`単位でチャンクをグルーピングして統合表示するよう変更。`list_filtered_vocab_cards`の正答率・弱点判定集計を`account_id + local_card_id`ベース（D-43）に変更
- `vocab_card_filter_service.py`・`answer_service.py`・`app/api/view.py`・`app/api/vocab_answer.py`：チャンク横断の集計・回答記録・パスパラメータ（`deck_id`→`local_deck_id`）に追従。IDOR対策（`account_id`必須フィルタ）は全クエリで維持（D-21の踏襲、脅威分析5章参照）
- `backend`・`frontend`：`PublishTooManyItemsError`・対応するエラーコード（`PUBLISH_TOO_MANY_ITEMS`）・ロケールキーを削除（上限超過を理由にアップロードを拒否する経路自体が無くなったため）
- `publish_viewer`：変更なし（`deckId`を不透明な識別子として扱うのみで、値の意味変化に依存するコードが存在しないことを確認済み）

**テスト**：
- `publish_server`：分割保存（チャンク数・余剰チャンク削除）、統合表示、正答率集計のチャンク跨ぎ正確性、チャンク解決時のIDOR検証（他アカウント・存在しないカードIDへの回答拒否）を新規追加。215 passed、カバレッジ100%、`ruff check .`合格
- `backend`：`PublishTooManyItemsError`関連テストを削除し、汎用フォールバック動作の維持確認テストを追加。3069 passed、カバレッジ100%、`ruff check .`合格
- `frontend`：ロケールキー整理に追従。`reasonDetailVars`の余剰detailフィールド無視分岐を直接検証するテストを追加。2320 passed、カバレッジ100%
- 実装直後のdry-reviewer／auth-reviewer（IDOR）／test-coverage-reviewerの並列レビューで追加指摘を受け反映：(1) `chunk_index`列追加マイグレーション自体の既存データ安全性テストが未着手だった（`tests/test_migration_vocab_deck_chunk_index.py`新規、既存行がある状態でのupgrade・新制約下での追加行挿入を検証）、(2) 分割保存のロールバック安全性（D-44）が正常系の分割動作でしか検証されていなかった（`tests/test_publish_service.py`新規、`db.commit()`失敗を注入し何もコミットされないことをサービス層で直接検証）、(3) チャンクサイズの整数倍ちょうどの件数でしか分割境界をテストしていなかった（`test_upload_vocab_splits_into_uneven_chunks`追加、2+1の端数分割を検証）、(4) 単語帳のサイズ上限（D-20）テストがgantt経由のみでvocab側の複合ケース（件数は上限以下だが1チャンクのJSONサイズが超過）が未検証だった（`test_upload_vocab_chunk_exceeding_snapshot_size_limit_is_rejected`追加）。auth-reviewerのIDOR検証は問題なし（全チャンク横断クエリでaccount_idフィルタ維持を確認済み）

**デグレ確認項目**：898件規模の単語帳アップロードが「上限超過」エラーにならず分割保存されること、分割後も公開ビューアで1つの単語帳として一覧・閲覧・出題・回答できること、再公開でチャンク数が変わっても既存カードの正答率が壊れないこと。

---

## 8. 共通の注意事項

- 各単位着手前に、該当する`auth-reviewer`／`injection-reviewer`／`xss-reviewer`／`secret-reviewer`／`dependency-reviewer`を変更範囲に応じて並列起動する（CLAUDE.md「コミット前チェック」）
- `publish_server`は新規サブシステムのため、`style-reviewer`・`dry-reviewer`・`label-checker`も新規ファイル追加時に通常どおり起動する
- 本書で確認が必要と明記した箇所（D-15, D-19, 10章）は、該当単位着手前に利用者へ確認してから実装する

## 9. MVPの対象外（本書のスコープ外）

- 共有リンク機能（D-11、テーブル設計のみ先行）
- Web上での内容編集（D-06）
- Webでの出題間隔の進行（D-08、MVPでは進めない）
- 仕事目標のガント公開（既定で対象外。選択時は注意文のみ、D-04）

---

## 10. 未確定事項・要確認（一次ソース未検証を含む）

1. ~~**ホスティング先の候補**（PaaS／VPS等。本書では未確定）~~ → **2026-11-28 利用者確認済み：DBはSupabase（マネージドPostgreSQL）、publish_server本体はRender（Dockerfile不要のPython Native Environment、D-15のDocker要確認を回避）**。単位1はローカル開発・テストのみのため直接の実装影響はないが、`DATABASE_URL`形式（Supabase接続文字列）を前提に単位1のDB接続設定を書く
2. ~~**DBの種類**：PostgreSQL想定で進めてよいか（D-13）~~ → **2026-11-28 利用者確認済み：PostgreSQLで進める**
3. ~~**Dockerfileの扱い**：publish_server専用に限って置いてよいか（D-15）~~ → **2026-12-01利用者確認済み：Dockerfileなしで進める（確定）**。10章1節で確定済みのRenderホスティング（Python Native Environment）によりD-15の懸念自体が解消されており、CLAUDE.md「Dockerは使わない」との矛盾は生じない
4. **ドメイン**：公開サーバの想定ドメイン・サブドメイン構成。**2026-12-01利用者確認：まだ決めていない。`docs/INFRASTRUCTURE.md`にはプレースホルダ（例: `api.example.com`／`view.example.com`）で記載し、サーバ構築時に実際のドメインへ差し替える運用とする**
5. **公開用APIトークンの保管方式**（D-19）：`keyring`+`pywin32`（Windows資格情報マネージャー、PyInstaller配布時の`NoKeyringError`等の既知リスクあり・新規依存追加）か、別方式（例：DPAPI直接呼び出し）か。単位4着手前に実機検証が必要。単位1はpublish_server側のトークン**ハッシュ**保存のみで影響なし
6. ~~**上限値の初期値**（D-20）~~ → **2026-11-28 利用者確認済み：提案初期値のまま進める**

   | 項目 | 確定初期値 |
   | --- | --- |
   | スナップショット1件あたりの最大サイズ | 2MB（JSON化後） |
   | 単語帳カード数上限（公開1件あたり） | 500件 |
   | 問題数上限（公開1件あたり） | 1,000問 |
   | 1フィールドの文字数上限 | 2,000文字 |
   | ログイン試行回数制限 | 5回失敗で15分ロック |
   | APIトークン長 | 32バイト（256bit）乱数、保存はSHA-256ハッシュ |

7. ~~**単位5（Web回答履歴のローカル取込）を実施するか**~~ → **2026-11-28 利用者確認済み：実施する（確定）**。正答率等の集計はローカルの`VocabAnswerLog`等を正とするため、Web上の回答（`quiz_answer_record`）を取り込んで反映する必要がある。~~ローカル→Web方向の同期（逆方向）は不要（Web側は正答率等の集計値を画面表示しないため）~~ → **2026-11-29利用者確認済み：前提が変わったため撤回。ローカル→Web方向（解答実績のアップロード）は単位4拡張として実装済み（D-08参照）。本項の「単位5」が指すのはあくまでWeb→ローカル方向（回答イベントの取込）のみ**。単位4（ローカル↔publish_server間のHTTPクライアント新設）に依存するため、単位4完了後に着手する。単位3には影響なし（`quiz_answer_record`の`local_question_id`・`answered_at`は単位2で既に取込用キーとして確保済み）
8. **目標の削除・アーカイブと公開済みデータの連動**（D-27）：既定は非連動（利用者が明示的に「公開停止」）で良いか。単位1に影響なし。単位2着手前に確認
9. **新規に追加するローカル側テーブル（公開設定等）をバックアップのエクスポート/インポート対象に含めるか**（6.2節。秘密情報であるトークンは対象外とする前提）。単位1に影響なし（単位1はローカル側テーブルを追加しない）。単位4着手前に確認
10. ~~【未解決・CRITICAL】ローカルAPI（`backend/`）が`BIND_HOST="0.0.0.0"`かつ認証・CORS/Origin検証を一切持たない状態~~ → **2026-12-01利用者確認済み：「脆弱性は根本から解決し、セキュリティホールをできる限り作らないように」という方針のもと、単位6で2段対策を実施（確定）**。
    1. `BIND_HOST`を`127.0.0.1`（ループバック限定）へ変更（`app/constants/desktop.py`）。LAN上の他端末からの直接到達を遮断する
    2. `app/middleware/origin_guard.py`（新規）：状態変更メソッド（POST/PUT/PATCH/DELETE）について、`Origin`ヘッダが存在しループバックでない場合に403で拒否するミドルウェアを追加。同一PC上の悪意あるWebページがループバック自身へ到達するケース（1だけでは防げない）を防ぐ

    **残存する既知の制約（意図的に未対応、受容済み）**：auth-reviewerレビュー2026-12-01により、この2段対策は「ブラウザ経由」「LAN上の他端末」の到達は防ぐが、「同一PC上の別Windowsユーザー（別ログオンセッション、RDP等）」や「Originヘッダを送らない非ブラウザのローカルプロセス」からの到達は防げないことが判明した（HIGH）。これはD-16等が前提とする単一利用者・単一端末での運用からは意図的に対象外（共有PC・多重ログオン環境は想定外）。根本対応（Windows名前付きパイプ等への変更）は既存の全ローカルAPIに影響するアプリ全体の設計変更となり、本単位の範囲（新しい機能を追加しない）を超えるため、次期バージョンでの検討候補として`docs/OPERATIONS/05_セキュリティインシデント対応.md`5.6に記録した。

    **単位6のレビューで追加発見・修正したSSRF関連の指摘（項目10とは別の脆弱性、`_validate_server_url`＝接続先URL自体の検証に関するもの）**：
    - **CRITICAL**：`PATCH /settings`経由で`publish_connection.server_url`を単独更新する経路に検証が一切無く、内部アドレスを接続先として設定できた（`settings_service._update_publish_connection`）。両経路から呼べる独立モジュール`app/services/publish_url_validation.py`へ検証を切り出し、両方から呼ぶよう修正
    - **HIGH**：ホスト名がIPリテラルでない場合、内部アドレス判定が一切行われていなかった（`127.0.0.1.nip.io`等、ループバックへ解決する公開ドメイン名で迂回できた）。DNS解決（`socket.getaddrinfo`）した全アドレスを判定するよう修正。末尾ドット付きFQDN（`localhost.`）表記の迂回も解消
    - **MEDIUM**：`origin_guard.py`が不正な形式の`Origin`ヘッダ（閉じ括弧の無いIPv6ブラケット表記等）で未捕捉の例外を送出し、意図した403ではなく500エラーになっていた。例外を捕捉し安全側（拒否）に倒すよう修正
11. **複数端末での同一Web公開アカウント利用時の`local_question_id`衝突**（単位5、auth-reviewerレビュー2026-11-30・MEDIUM）：同一アカウントを複数のローカル端末（複数のローカルDB）で使うと、Web回答履歴のローカル取込の照合キー`local_question_id`（各ローカルDBのオートインクリメントID）が端末間で衝突し、別の端末の別の単語帳問題へ誤って解答履歴が適用される可能性がある。アカウント境界を越える権限昇格ではなく（D-21は維持）、D-16（1人1アカウント）も単一端末での運用を前提とした設計のため、**MVPでは対応せず既知の制約として記録する**。複数端末運用を正式に想定する場合は、端末ごとに一意なIDを払う等の設計変更が必要（単位6着手前、もしくは次期バージョンで要検討）
12. ~~**DB接続の環境変数構成**（D-33）：環境変数2本に分けるか1本のままにするか~~ → **2026-12-06利用者確認済み：2本に分ける（D-33）**
13. ~~**起動維持ワークフローの冗長化**（D-35）：外部cronサービスを併用するか~~ → **2026-12-06利用者確認済み：併用する（D-35）**。なお本リポジトリ（`teppei19980914/Michinari`）は`gh repo view`で**Public**と確認済みのため、60日ルール（[GitHub公式](https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows#schedule)）は確実に適用される（プライベートなら未確認、という前提は誤りだったため訂正）
14. ~~**既存データ（Supabase）の移行要否**（D-36）~~ → **2026-12-06利用者確認済み：実データは少ない/無いため移行は行わず作り直す（D-36）**
15. ~~**Web側のみに存在するデータのバックアップ方針**（D-37）~~ → **2026-12-06利用者確認済み：軽量な定期`pg_dump`を追加する（D-37）**。→ **2026-12-06secret-reviewer指摘反映：Publicリポジトリのため平文保存は不可、GPG対称暗号化を追加（11章手順8）**
16. ~~**Supabaseプロジェクトの削除タイミング**（D-39）~~ → **2026-12-06利用者確認済み：11章手順9の動作確認が通った直後に削除する（D-39）。D-38のロールバック手順はこの削除より前のみ有効**

---

## 11. 利用者作業手順書（単位8：常時起動化とDB移行）

**状態（2026-12-07）**：利用者承認済み。手順0（Claude Codeによる実装、バックアップワークフロー含む）は完了し、PR #164〜#168で`main`へマージ済み。手順9（動作確認）でD-40のSSRF誤検知バグが発生したが、PR #170で修正済み（`main`マージ済み）。手順1〜8は利用者が実施済み。手順9は本修正後に再試行、手順10〜12は未実施。

秘密情報（接続文字列等）は**Renderの環境変数にのみ入力し、リポジトリにはコミットしない**。Neonの接続文字列はNeon Consoleでいつでも再取得できるため、ローカルやメモ等への平文保存は不要。

| # | 担当 | 作業 | 目的 | 操作する場所 | 入力・選択する値 | 完了の確認方法 |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | Claude Code | 実装 | `/healthz`新設（D-31）・DB接続プール設定（D-32）・環境変数2本化（D-33）・起動維持ワークフロー（D-35）・pg_dumpバックアップワークフロー（D-37）・`docs/INFRASTRUCTURE.md` v2.1（1・2・3・6・7章） | リポジトリ | — | 既存テスト＋新規テスト全合格、`ruff check`合格、PR作成 |
| 1 | 利用者 | 前提確認 | Defragoが750時間枠を専有しないこと | Render Dashboard→Defragoサービス | — | DefragoがStarterプラン（有料）で動作し、起動維持cronが停止済み |
| 2 | 利用者 | リージョン確認 | Neonのリージョン決定の材料 | Render Dashboard→michinariサービス→Settings | — | リージョン名を控える（例：Singapore） |
| 3 | 利用者 | Neon新規プロジェクト作成 | ミチナリ専用DB（D-34） | Neon Console→New Project | リージョン＝手順2と同一（無ければ近い地域）、PostgreSQL 17、名前例：`michinari-prod`（mindflowとは別プロジェクト） | ダッシュボードにプロジェクトが表示される |
| 4 | 利用者 | 接続文字列取得・環境変数更新 | DB接続先の切替（D-33） | Neon Console→Connection Details（Pooled/Direct 2種）→Render Dashboard→michinari→Environment | `PUBLISH_DATABASE_URL`＝プーリング接続（`-pooler`付き）、`PUBLISH_DATABASE_URL_DIRECT`＝直接接続 | Render環境変数一覧に2件追加されている |
| 5 | — | データ移行 | **不要**（D-36：作り直す方針のため） | — | — | — |
| 6 | 利用者 | デプロイ・ヘルスチェックパス変更 | 新コードの反映と監視対象の切替（D-31） | Render Dashboard→Manual Deploy→Settings→Health Check Path | `/healthz` | デプロイが成功しStatusがLive |
| 7 | 利用者 | 起動維持設定 | 60日無効化対策の冗長化（D-35） | GitHub→Actionsタブ、cron-job.org（新規登録） | GitHub側ワークフローがEnabled、cron-job.orgに5分間隔ジョブ（宛先`/healthz`、失敗時通知先メール設定） | Actions実行履歴とcron-job.orgのログで200応答が続いている |
| 8 | 利用者 | バックアップ設定 | pg_dumpバックアップの有効化（D-37、暗号化必須） | リポジトリ→Settings→Secrets and variables→Actions→Secrets、GitHub→Actionsタブ | `PUBLISH_DATABASE_URL_DIRECT`（手順4で取得したDirect connectionの値）と`PUBLISH_BACKUP_PASSPHRASE`（新規に生成する暗号化用パスフレーズ。32文字以上のランダム文字列を`openssl rand -base64 32`等で生成し、覚えやすい文字列を自作しない。紛失すると既存バックアップが永久に復号不能になるため紛失しない場所で管理する。詳細は`docs/INFRASTRUCTURE.md` 6章参照）をSecretsへ登録する（`.github/workflows/publish-server-backup.yml`は作成済み）。Actionsタブで`publish-server-backup`が`Enabled`であることを確認し、`workflow_dispatch`で一度手動実行する | Actions実行履歴に成功ログがあり、`michinari-db-backup-*`という名前の暗号化済み（`.dump.gpg`）artifactが生成されている |
| 9 | 利用者 | 動作確認 | デグレが無いことの確認 | ブラウザ（publish_viewer） | — | `/health`・`/healthz`が200、ログイン、公開操作、Web回答同期がすべて成功。**既知の注意（D-40）**：IPv6専用ネットワーク（DNS64/NAT64環境）から接続すると旧コードではSSRF誤検知で失敗したが、PR #170（`main`マージ済み）で修正済み |
| 10 | 利用者 | 使用量確認（当日→数日後） | 無料枠内で想定どおり動作しているか | Neon Console→Monitoring、Render Dashboard→Metrics | — | アクセスの合間にComputeがIdleになる、mindflowの実績（5日0.18CU時間）と同程度の消費量、Render無料時間の残りが想定通り |
| 11 | 利用者 | ロールバック（問題発生時のみ、手順12実施前に限る） | 旧環境へ戻す（D-38） | Render Dashboard→Environment | `PUBLISH_DATABASE_URL`等をSupabaseの値へ戻す（手順12で削除する前に一時的に値を控えておく） | michinariが旧DBで再度動作する |
| 12 | 利用者 | Supabase削除 | 不要になった旧DBの整理（D-39、手順9通過後すぐ） | Supabase Dashboard→Settings→Delete Project | — | プロジェクト一覧から消えている |

---

## 付録A：サーバ構築者向け文書の骨子（`docs/INFRASTRUCTURE.md`へ追記予定）

### 必要な環境変数（案）

| 変数名 | 用途 |
| --- | --- |
| `DATABASE_URL` | PostgreSQL接続文字列（例：`postgresql+psycopg://...`。ドライバは単位1実装時に公式ドキュメントで確認） |
| `SESSION_SECRET` | セッション署名・CSRFトークン生成用の秘密鍵 |
| `CORS_ALLOWED_ORIGINS` | 公開ビューアのオリジン |
| `CSP_*` | CSPヘッダ構成用（単位1で具体化） |
| `MAX_SNAPSHOT_BYTES`／`MAX_SNAPSHOT_ITEMS`／`MAX_FIELD_CHARS` | D-20の上限値 |
| `LOGIN_MAX_ATTEMPTS`／`LOGIN_LOCKOUT_MINUTES` | D-17 |
| `LOG_LEVEL` | ログレベル |

### DB

- PostgreSQL（バージョンは導入時に公式ドキュメントで確認）。Alembicでマイグレーション管理

### TLS前提

- publish_server自体はTLSを終端しない想定（前段のリバースプロキシ／PaaSのTLS終端に委ねる、Transfer）

### ログ

- パスワード・トークン平文をログへ出力しない（`client_logs`の`_sanitize_single_line`相当の対策を踏襲）

### バックアップ

- PostgreSQLの定期`pg_dump`。保持期間は要確認（既存ローカルDBの運用に揃えるか新規決定、10章）

### デプロイ手順（骨子）

1. PostgreSQL用意
2. 環境変数設定
3. Alembicマイグレーション実行（`alembic upgrade head`）
4. publish_server起動（ASGIサーバ、構成は単位1実装時に確定）
5. リバースプロキシ・TLS設定
6. ヘルスチェック確認（`GET /health`）
7. ドメイン・DNS設定

### 想定する無料枠の範囲

- 個人利用規模（数名〜数十名程度）を想定。具体的な推奨サービスはホスティング確定後（10章-1）に記載

---

## 付録B：一次情報源として確認したファイル一覧

- `docs/設計書_データ構造編_ミチナリ_v1.1/05_テーブル定義/5.2_設定・マスタ系.md,5.3_目標系.md,5.4_記録系.md,5.8_認証情報の保管.md`
- `docs/設計書_データ構造編_ミチナリ_v1.1/06_API設計.md,08_ディレクトリ構成.md,09_未決事項.md,02_技術構成.md`
- `docs/仕様書_ミチナリ_v1.1/06_画面仕様/6.2_SC-03_目標詳細・編集.md`
- `docs/CODING_RULES.md`、`docs/OPERATIONS/07_デプロイ/7.4_配布パッケージのビルド.md,7.5_DBマイグレーションを伴う配布パッケージの更新.md`
- `backend/app/models/goal.py,schedule.py,schedule_revision.py,vocab.py,quiz.py`
- `backend/app/services/goal_service.py,vocab_service.py,quiz_service.py,quiz_generation_service.py,recap_generation_service.py,schedule_revision_service.py,backup_service.py`
- `backend/app/api/errors.py,client_logs.py,settings.py`
- `backend/app/ai/auth.py`、`backend/.venv/Lib/site-packages/newtonx_adk/config.py`（第三者ライブラリの実ソース、PAT保管方式の一次確認）
- `backend/Michinari.spec`、`backend/scripts/build_package.py`、`backend/release.bat`
- `backend/tests/test_goal_service.py,test_models_crud.py`
- `frontend/src/features/schedule/scheduleGanttGeometry.ts`、`frontend/vite.config.ts`、`frontend/src/api/client.ts`、`frontend/package.json`
- `frontend/src/locales/ja.json`
- https://argon2-cffi.readthedocs.io/ ／ https://pypi.org/project/argon2-cffi （公式）
- `keyring`のPyInstaller互換性に関するWeb検索結果（二次情報源、要実機検証）
