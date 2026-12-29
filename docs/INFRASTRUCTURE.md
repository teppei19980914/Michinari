# INFRASTRUCTURE.md — インフラ構成・環境情報（Web公開サービス）

| 版 | 日付 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-11-28 | 初版（骨子のみ、単位1）。開発Todo_Web公開_v1.0.md 付録Aを基に作成。最終化は単位6 |
| v0.2 | 2026-11-28 | 単位2実装分の環境変数を追記（D-20の上限値4件・D-09の論理日境界時刻1件） |
| v0.3 | 2026-11-29 | 単位3実装分（公開ビューア`publish_viewer/`）のホスティング方針・Cookie前提・デプロイ手順を追記 |
| v0.4 | 2026-11-29 | 単位4拡張（ローカル解答実績のWeb同期）の環境変数1件を追記 |
| v1.0 | 2026-12-01 | 単位6（最終化）。公開ビューアのセキュリティヘッダ・CSP推奨値を追記（9章、xss-reviewerレビュー2026-12-01のMEDIUM対応）。公開ビューアのAPI接続先をビルド時環境変数`VITE_API_BASE_URL`で切替可能にした変更を反映（9章、別サブドメイン配信時に相対パス`/api/v1`では到達できなかった実装上のギャップの修正）。サーバ運用（アカウント削除・公開停止）の節を新設（11章）。デプロイ手順を最終化（7章） |
| v2.0 | 2026-12-03 | 単位7。**公開ビューアの配信方式を全面的に書き直し**：publish_server自身が同一オリジンで配信する構成（独自ドメイン不要、D-30）を既定とし、単位3の別オリジン構成（独自ドメイン必須）は選択肢として残した（1章・7章・9章・10章）。実際のデプロイ作業で判明した問題（Supabase接続のIPv6/Session pooler切替、RenderのBuild/Start Commandの取り違えやすさ）を反映 |
| v2.1 | 2026-12-06 | 単位8（常時起動化とDB移行）。**DBをSupabaseからNeon（Freeプラン）へ移行**（D-34）。Render無料Web Serviceは、同じワークスペースの別サービスと750時間/月の枠を共有すること・15分アクセスが無いとスピンダウンすることを明記し、GitHub Actions＋外部cronによる起動維持を追加（1.3節新設、D-35）。既存`GET /health`（DBへSELECT 1）とは別に、DBに一切アクセスしない`GET /healthz`を新設し、Renderのヘルスチェック・起動維持cronの宛先をそちらに変更（D-31）。DB接続をプーリング接続・直接接続の2環境変数に分離（D-33）、Neonのscale to zeroと相性の良い接続プール設定を追加（D-32）。バックアップ方針を具体化（6章、週次pg_dump、D-37）。1・2・3・6・7章を更新。実装後のsecret-reviewerレビュー（CRITICAL）を受け、6章のバックアップ設計にGPG対称暗号化（`PUBLISH_BACKUP_PASSPHRASE`）を追加し、11章（開発Todo側）の利用者作業手順書にGitHub Actions Secrets登録手順を追加・再採番 |
| v2.2 | 2026-12-27 | 開発Todo_Web版問題集・ガント充実_v1.0 単位B。問題集機能を作り直し、`published_quiz_question`・`quiz_answer_record`を廃止して`published_vocab_answer_record`へ置き換えたことに伴い、6章・11.1節のテーブル名を更新。本番（Render）環境でのテーブル行数確認（移行前提条件）は本書の対象外、同Todoの7章・9章を参照 |
| v2.3 | 2026-12-29 | `PUBLISH_MAX_VOCAB_CARDS`の記載値が500件のまま実コード（`publish_server/app/config.py`の`max_vocab_cards`、既定600）と乖離していたドキュメント不整合を修正。あわせて開発Todo_Web公開_v1.0.md D-42〜D-44（単語帳の上限超過時のチャンク分割自動保存）の設計を6章に反映 |

本ドキュメントは`publish_server/`（Web公開サービス、開発Todo_Web公開_v1.0 D-12）のサーバー構築者向け
情報を記載する。既存のデスクトップアプリ（`backend/`）はローカル完結のため対象外（配布は
`OPERATIONS.md` 7.4のPyInstaller方式を継続）。

## 1. ホスティング構成

### 1.1 既定の構成：同一オリジン配信（独自ドメイン不要、単位7・D-30で確定）

| 役割 | サービス | 選定理由 |
| --- | --- | --- |
| DB | Neon（PostgreSQL、Freeプラン） | D-13・D-23で確定したPostgreSQLを、自前運用せずマネージドで利用する。2026-12-06にSupabaseから移行（D-34、理由は1.3節） |
| アプリ本体 + 公開ビューア | Render（Web Service、Python Native Environment、**Freeプラン**）1サービスのみ | publish_server自身が公開ビューアの静的ファイルも同一オリジンで配信する（`publish_server/app/main.py`、単位7）。独自ドメイン・追加のホスティング費用が不要。Dockerfile不要でFastAPI常駐プロセスを動かせる（CLAUDE.md「Dockerは使わない」の例外化〈D-15〉を迫られない） |

**これが既定の推奨構成**：独自ドメインを持たない、またはコストを抑えたい利用者はこちらを選ぶ。無料ホスティングの既定ドメイン（`*.onrender.com`等）はPublic Suffix Listに登録されており、別オリジン構成（1.2）ではセッションCookie（SameSite=Strict）が機能しないため、同一オリジン配信が実質的に必須になる（D-30の経緯参照）。

### 1.3 常時起動の維持とDB選定（Freeプランの制約、単位8・2026-12-06）

**Renderの無料Web Serviceの制約**（[Render公式](https://render.com/docs/free)）：
- 15分間アクセス（inbound traffic）が無いとスピンダウンする。復帰には約1分かかる（"This process takes about one minute."）
- 無料インスタンス時間は**ワークスペース全体で月750時間の共有枠**（"Render grants 750 Free instance hours to each workspace per calendar month."）。同じワークスペースで他の無料Web Serviceを常時起動させている場合、合算すると枠を超える（本番運用では、他の無料サービスは有料プランへ切り替えるか、インスタンス時間を分け合う前提で設計すること）
- ファイルシステムは一時的（ephemeral）で、いつでも再起動されうる。本番用途は非推奨と明記されている（"Do not use them for production applications."）。本サービスは社内・少人数利用のため、この制約を受容してFreeプランを選んでいる

**常時起動の維持**：上記のスピンダウンを避けるため、5分おきに`GET /healthz`へアクセスする仕組みを2つ用意する（いずれか一方だけでは不十分、下記参照）。
1. GitHub Actions（`.github/workflows/publish-server-keepalive.yml`、`schedule: */5 * * * *`）
2. 外部cronサービス（cron-job.org等）

本リポジトリはPublicであり、GitHub Actionsのscheduleは**60日間リポジトリへの動きが無いと自動的に無効化される**（[GitHub公式](https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows#schedule)）。これが1本だけでは不十分な理由であり、外部cronサービスを保険として併用する（D-35、11章手順7）。

**ヘルスチェック・起動維持の宛先は`/healthz`（`GET /healthz`、DBに一切アクセスしない）を使うこと**。既存の`GET /health`（DBへ`SELECT 1`する）を宛先にすると、アクセスのたびにNeonのコンピュートが起動してしまい、下記のscale to zeroが働かなくなる（D-31）。`/health`はデプロイ後の動作確認用として残す。

**DBをSupabaseからNeonへ移行した理由**（D-34）：Supabase Freeは**約1週間アクセスが少ないとプロジェクトが一時停止し、手動での再開が必要**（[Supabase公式](https://supabase.com/docs/guides/platform/free-project-pausing)）。常時起動させるpublish_serverと組み合わせると運用上扱いにくい。Neon Freeは**アイドル5分でコンピュートが自動停止（scale to zero）するが、アクセスがあれば自動的に再起動する**（[Neon公式](https://neon.com/docs/introduction/scale-to-zero)、手動操作不要）ため、起動維持の仕組みと相性が良い。

**Neon Freeの上限**（[Neon公式](https://neon.com/docs/introduction/plans)、[Neon公式FAQ](https://neon.com/faqs/free-plan-limits-and-quotas)）：コンピュート100 CU時間/プロジェクト/月、ストレージ1GB/プロジェクト（アカウント全体20GB）、データ転送5GB/プロジェクト/月。上限に達すると**翌月の請求期間まで接続不可**（データは削除されない）。`/healthz`で常時起動を維持する構成でも、Neon側は実際のDBアクセスが無い限りコンピュートを停止するため、通常利用ではこの上限内に収まる想定（11章手順10で実績を確認すること）。

### 1.2 代替構成：別オリジン配信（独自ドメインを持つ利用者向け、単位3の構成）

| 役割 | サービス | 選定理由 |
| --- | --- | --- |
| DB | Neon（PostgreSQL、Freeプラン） | 1.1と同じ（D-34） |
| アプリ本体（publish_server） | Render（Web Service） | 1.1と同じ |
| 公開ビューア（publish_viewer） | 別の静的サイト（Render Static Site等）。publish_serverとは**同一の登録可能ドメイン（eTLD+1）配下の別サブドメイン**で運用する（独自ドメインが必須、10章参照） | publish_serverとビューアを独立にスケール・更新したい場合や、ビューアをCDN配信したい場合に選ぶ |

独自ドメインをお持ちで、publish_serverとビューアを分離運用したい場合のみこちらを選ぶ。手順は7.2参照。

Render・Neonの無料/低コスト枠の条件は変わりやすいため、実際の契約前に各公式ドキュメントで
最新の仕様を確認すること（CLAUDE.md情報源信頼性ルール。1.3節に本書作成時点で確認済みの
一次ソースを記載）。

## 2. 環境変数（`publish_server/app/config.py` `Settings`、`PUBLISH_`プレフィックス）

| 変数名 | 用途 | 既定値（開発用） |
| --- | --- | --- |
| `PUBLISH_DATABASE_URL` | アプリ本体の接続先。本番はNeonの**プーリング接続**（ホスト名に`-pooler`付き）の`postgresql+psycopg://...`を設定する（D-33、D-34） | `sqlite:///./publish_server.db` |
| `PUBLISH_DATABASE_URL_DIRECT` | Alembicマイグレーション専用の接続先。本番はNeonの**直接接続**（`-pooler`無し）を設定する（D-33。[Neon公式](https://neon.com/docs/connect/connection-pooling)がスキーママイグレーションに直接接続を推奨）。未設定時は`PUBLISH_DATABASE_URL`を使う | 未設定（`PUBLISH_DATABASE_URL`を使う） |
| `PUBLISH_DB_POOL_SIZE` / `PUBLISH_DB_POOL_MAX_OVERFLOW` / `PUBLISH_DB_POOL_RECYCLE_SECONDS` | PostgreSQL接続プール設定（D-32、3.1節）。通常は既定値のままでよい | `2` / `3` / `280` |
| `PUBLISH_CORS_ALLOWED_ORIGINS` | 公開ビューアのオリジン（カンマ区切り、複数可）。**1.1の既定構成（同一オリジン配信）では設定不要（空のままでよい）**。1.2の別オリジン構成を選ぶ場合のみ、ビューアの本番オリジンを設定する | 空（CORS無効） |
| `PUBLISH_LOGIN_MAX_ATTEMPTS` | ログイン試行回数制限（D-17） | `5` |
| `PUBLISH_LOGIN_LOCKOUT_MINUTES` | ロック時間（分） | `15` |
| `PUBLISH_SESSION_LIFETIME_HOURS` | セッションの有効期限（時間） | `24` |
| `PUBLISH_MAX_SNAPSHOT_BYTES` | スナップショット1件あたりの最大サイズ（JSON化後、D-20） | `2097152`（2MB） |
| `PUBLISH_MAX_VOCAB_CARDS` | 単語帳カードの分割保存チャンクサイズ（D-20・D-42）。超過分はエラーにせず、この件数ごとにサーバ側で複数チャンク行へ自動分割保存する（単位Web公開改訂、2026-12-29） | `600` |
| `PUBLISH_MAX_FIELD_CHARS` | 1フィールドの文字数上限（D-20） | `2000` |
| `PUBLISH_TODAY_BOUNDARY_HOUR` | 「今日」の論理日の境界時刻（UTC・0〜23、D-09）。ローカル側`CALENDAR_DAY_BOUNDARY_HOUR`とは異なり、複数利用者が同じプロセスを共有するためサーバ全体で1つの値とする | `0` |
| `PUBLISH_LOG_LEVEL` | ログレベル | `INFO` |

単位1計画時点の付録Aでは上記上限値を`MAX_SNAPSHOT_BYTES`／`MAX_SNAPSHOT_ITEMS`／`MAX_FIELD_CHARS`
の3変数として想定していたが、単位2実装では既存の`PUBLISH_`プレフィックス（他の環境変数と同じ
命名規則）に揃えた（`MAX_SNAPSHOT_ITEMS`→`PUBLISH_MAX_VOCAB_CARDS`）。計画時点では単語帳カード数と
問題数を別上限値（`PUBLISH_MAX_QUIZ_QUESTIONS`）に分離する想定だったが、単位B（開発Todo_Web版
問題集・ガント充実_v1.0、2026-12-27）で問題集機能がInstantQuiz方式（事前生成せずカードから都度
出題）に作り直され専用スナップショットが廃止されたことに伴い、`PUBLISH_MAX_QUIZ_QUESTIONS`・
`PUBLISH_MAX_ANSWER_UPLOAD_BATCH_SIZE`（いずれも実コードに対応する設定が存在しない）は本書の
記載漏れと判明したため削除した（2026-12-29、ドキュメント不整合の修正）。

開発Todo_Web公開_v1.0.md 付録Aの計画段階では`SESSION_SECRET`（セッション署名・CSRFトークン
生成用の秘密鍵）も環境変数として想定していたが、単位1の実装ではセッション・CSRFトークンとも
`secrets.token_urlsafe`による乱数（署名なし、DB側で都度ハッシュ照合）とする設計を採用したため
不要になり、実装していない（2026-11-28、secret-reviewerレビューで未使用の既定値であることが
判明し削除）。

## 3. DB

PostgreSQL（Neon、Freeプラン。2026-12-06にSupabaseから移行、D-34）。Alembicでマイグレーション
管理する（`publish_server/alembic/`）。
接続ドライバ`psycopg`／`psycopg-binary`はLGPL-3.0-onlyライセンス（dist-info METADATAで確認済み、
dependency-reviewerレビュー2026-11-28）。publish_serverは自社運用のSaaSとして動かす前提（第三者への
ソース・バイナリ配布は行わない）であればLGPLv3の頒布条項には該当しない。将来、配布形態を変える
場合（セルフホスト向け配布等）は要再確認。
開発・テストはSQLite（既定値）で動作する（`publish_server/app/database.py`、`tests/conftest.py`）。

### 3.1 接続方式（プーリング・直接接続、D-33）

- アプリ本体（`publish_server/app/database.py`）は**プーリング接続**（`PUBLISH_DATABASE_URL`、Neonの
  `-pooler`付きホスト名、PgBouncer transaction mode）を使う（[Neon公式](https://neon.com/docs/connect/connection-pooling)
  "Use a pooled connection by default."）
- Alembicマイグレーション（`publish_server/alembic/env.py`）は**直接接続**（`PUBLISH_DATABASE_URL_DIRECT`、
  `-pooler`無し）を使う（同上、スキーママイグレーション・pg_dump/pg_restoreに直接接続を推奨）
- 接続プールの設定（`create_db_engine`、`pool_size=2`・`max_overflow=3`・`pool_pre_ping=True`・
  `pool_recycle=280`）は、Neonのscale to zero（3.2節）がアイドル5分で発生することを踏まえ、
  5分より短い280秒でプール内の接続を定期的に切り直す。この挙動（アイドル接続保持がscale to zeroを
  妨げるか）はNeon公式ドキュメントに直接の明記が無く、姉妹プロジェクト（Defrago、Neonプロジェクト
  「mindflow」）での実績値（5日間で0.18 CU時間）に基づく経験的対策である（一次ソース未検証）

### 3.2 Neon Freeプランの上限（scale to zero含む）

- コンピュート：100 CU時間/プロジェクト/月。ストレージ：1GB/プロジェクト（アカウント全体20GB）。
  データ転送：5GB/プロジェクト/月（[Neon公式](https://neon.com/docs/introduction/plans)）
- **Scale to zero**：アイドル5分でコンピュートが自動停止する。Freeプランではこの挙動を無効化できない
  （[Neon公式](https://neon.com/docs/introduction/scale-to-zero)）。アクセスがあれば自動的に再起動する
  （手動操作不要）
- 上限到達時は**翌月の請求期間まで接続不可**になる（データは削除されない、[Neon公式FAQ](https://neon.com/faqs/free-plan-limits-and-quotas)）
- 履行保持（history window、point-in-time restoreの範囲）はFreeプランで**6時間**（[Neon公式](https://neon.com/docs/introduction/plans)）。6章のバックアップで補う

## 4. TLS

publish_server自体はTLSを終端しない。Renderが前段でTLS終端を行う（Transfer）。

## 5. ログ

パスワード・トークン平文をログへ出力しない（`publish_server/app/api/errors.py`の
`RequestValidationError`ハンドラが入力値そのものをログへ残さない設計、backend/app/api/errors.pyと
同じ方針）。

## 6. バックアップ

Neon Freeプランの履行保持は6時間のみで、独自のPITR（Point-in-Time Recovery）機能は無い
（3.2節）。`published_vocab_answer_record`等、publish_server側にしか存在しないデータ（ローカルへは
一方向取込のみ）はサーバ側が失われると復元不能なため、GitHub Actions
（`.github/workflows/publish-server-backup.yml`）で**週次の`pg_dump`**を取得し、Actionsの
artifact（保持14日）として保存する（D-37、利用者数名〜数十名規模のため、この簡易な方法で
足りると判断）。

**本リポジトリはPublicであり、Actionsのartifactが非コラボレーターから到達可能かは
一次ソース未検証**（GitHub公式ドキュメントに明記が見当たらない）。`pg_dump`の出力には
パスワードハッシュ・利用者データが含まれるため、確認が取れるまでは**平文のまま
artifactへ保存しない**。取得直後にGPGで対称暗号化し、暗号化済みファイルのみを
artifactへアップロードする（secret-reviewerレビュー2026-12-06指摘、CRITICAL）。

- 実行：毎週日曜18:00 UTC（`workflow_dispatch`での手動実行も可能）
- 接続先：`PUBLISH_DATABASE_URL_DIRECT`（直接接続）。暗号化の鍵：`PUBLISH_BACKUP_PASSPHRASE`
  （対称鍵のパスフレーズ）。いずれもGitHub Secretsに設定する（2章・11章手順8参照）。
  `PUBLISH_BACKUP_PASSPHRASE`は**32文字以上のランダム文字列**を生成して使うこと
  （例：`openssl rand -base64 32`、またはパスワードマネージャの乱数生成機能。覚えやすい
  文字列を自作しないこと。AES256の鍵長〈256bit〉はパスフレーズ自体が弱いと無意味になる、
  secret-reviewerレビュー2026-12-06・MEDIUM指摘）。**このパスフレーズを失うと、既存の
  暗号化済みバックアップは全て永久に復号不能になる**（他に復元手段は無い）ため、
  Neonの接続文字列と同様に、紛失しない場所（パスワードマネージャ等）で管理すること
- pg_dumpの実行はPostgreSQL公式の`postgres:17`イメージに同梱のものを使う（Neonのサーバー
  バージョンと一致させ、クライアント/サーバのバージョン不一致を避ける）。接続文字列は
  値を付けずに`docker run -e PUBLISH_DATABASE_URL_DIRECT`と書くことで、ワークフロー側の
  環境変数の値をコンテナへそのまま渡す（コマンドライン引数に直接書かない）。この書き方は
  Docker公式ドキュメントに明記されている（[Docker公式](https://docs.docker.com/reference/cli/docker/container/run/)
  ："the Docker CLI client checks the value the variable has in your local environment and
  passes it to the container"）。`--no-password`（`-w`）オプションは対話的なパスワード
  入力プロンプトを抑止するのみで、接続文字列（`--dbname`）に含めたパスワードの利用を妨げない
  （[PostgreSQL公式](https://www.postgresql.org/docs/current/app-pgdump.html)
  ："If the server requires password authentication and a password is not available by
  other means such as a `.pgpass` file, the connection attempt will fail."）
- 暗号化：`gpg --batch --yes --symmetric --cipher-algo AES256 --passphrase "$PUBLISH_BACKUP_PASSPHRASE"`
  で`pg_dump`の出力（`.dump`、custom形式）を`.dump.gpg`へ変換し、元の平文`.dump`は
  同じジョブ内で削除してからartifactへアップロードする。`--passphrase`はプロセスの
  コマンドライン引数として渡るため、同一ホスト上の他プロセスからは理論上`/proc`経由等で
  見える余地がある（GitHub Hostedランナーはジョブ専有の一時VMのため実害は小さいと判断、
  secret-reviewerレビュー2026-12-06・LOW指摘。`--passphrase-fd`等への変更は任意）
- ログ漏洩対策：ワークフロー内で`set -x`を使わない。`PUBLISH_DATABASE_URL_DIRECT`は
  接続文字列全体を1つのGitHub Secretとして登録し、分解・再構成しない（GitHub Actionsは
  ログ中に現れる**登録済みSecret値と完全一致する文字列を自動マスクする**ため
  （[GitHub公式](https://docs.github.com/en/actions/security-guides/using-secrets-in-github-actions#about-secrets)）、
  `pg_dump`の接続失敗時エラーメッセージ等に接続文字列がそのまま出力されても、
  全体を1つのSecretとして扱っている限りマスク対象になる。URLデコード後の値等、
  Secretの文字列と一致しない派生値はマスクされないため、そのような値をログへ
  出力する処理を追加しないこと）
- 復元時は、ダウンロードしたartifactを`gpg --batch --yes --decrypt --passphrase "$PUBLISH_BACKUP_PASSPHRASE"`
  で復号し、得られた`.dump`ファイル（custom形式）を`pg_restore`で新しいNeonプロジェクト等へ
  復元する（`pg_restore --dbname=<接続先> <ファイル名>`）。**復元完了後、復号によって生じた
  平文の`.dump`ファイルを削除する**（`rm <ファイル名>`等）。暗号化を追加した目的（パスワード
  ハッシュ・利用者データを平文のまま残さない）は、作業者のローカルディスクにも同様に適用される
  （secret-reviewerレビュー2026-12-06・MEDIUM指摘）
- 制約：artifactの保持期間（14日）を過ぎたものは失われる。より長期の保管が必要になった場合は、
  保持期間の延長かartifact以外の保存先（クラウドストレージ等）への変更を検討すること
- **状態（2026-12-07）**：`.github/workflows/publish-server-backup.yml`は作成・`main`へ
  マージ済み。GitHub Secrets（`PUBLISH_DATABASE_URL_DIRECT`・`PUBLISH_BACKUP_PASSPHRASE`）の
  登録と`workflow_dispatch`での初回動作確認は利用者作業（11章手順8）として残っている

## 7. デプロイ手順

### 7.1 既定の構成（同一オリジン配信、独自ドメイン不要）

1. [Neon Console](https://console.neon.tech)でミチナリ専用の新規プロジェクトを作成する（リージョンはRenderのサービスに近い地域、PostgreSQL 17。既存のNeonプロジェクト「mindflow」〈姉妹プロジェクトDefrago用〉とは別にする、D-34。手順は11章手順3）
2. Neonの「Connection Details」から**2種類**の接続文字列を取得する（11章手順4）。いずれも`postgresql://...`形式だが、publish_serverはpsycopg（v3）を使うため、スキームを`postgresql+psycopg://...`へ書き換えた値を設定する（`publish_server/pyproject.toml`のコメント、SQLAlchemy公式ドキュメント参照）：
   - **Pooled connection**（ホスト名に`-pooler`付き）→ `PUBLISH_DATABASE_URL`（アプリ本体用、D-33）
   - **Direct connection**（`-pooler`無し）→ `PUBLISH_DATABASE_URL_DIRECT`（Alembicマイグレーション用、D-33）
3. 手元の開発環境で公開ビューアをビルドし、publish_server内に組み込む：
   ```
   cd publish_server
   uv run python scripts/build_viewer.py
   ```
   （`publish_server/static_viewer/`が生成される。これをコミットしてpushする。`VITE_API_BASE_URL`は設定しない＝相対パスのまま同一オリジンで通信する。これは初回構築のみの手順：以降`publish_viewer/`に変更がある`main`へのマージは`.github/workflows/publish-viewer-build.yml`（2026-12-29新設、`docs/OPERATIONS/07_デプロイ/7.7`参照）が自動でこのスクリプトを実行しコミットするため、手動での再実行は不要）
4. Renderで新規Web Serviceを作成し、`publish_server/`をルートディレクトリ（Root Directory）に指定する（Python Native Environment、Dockerfile不要。D-15は「Dockerfileなしで進める」で確定済み、2026-12-01利用者確認）。**以下の2つの入力欄を取り違えないこと**（実際のデプロイ作業で取り違えによる失敗が発生したため強調する）：

   | 項目 | 値 |
   | --- | --- |
   | **Build Command** | `uv sync --no-dev && uv run alembic upgrade head` |
   | **Start Command** | `uv run uvicorn app.main:app --host 0.0.0.0 --port $PORT` |

   Renderの既定値（Build Command欄に`pip install -r requirements.txt`等）が残ったままだと、publish_serverには`requirements.txt`が無い（`pyproject.toml`/`uv.lock`で依存管理している）ためビルドが失敗する。

   Renderは全Web Serviceに対し、割り当てられたポート（環境変数`PORT`、既定値10000）で`0.0.0.0`へバインドすることを要求する（一次ソース：https://render.com/docs/web-services ）。これはデスクトップアプリ`backend/`のBIND_HOST（単位6でループバック限定に変更、`app/constants/desktop.py`参照）とは正反対の要件だが、矛盾ではない。`backend/`は単一利用者のローカル端末で動く無認証APIであり外部到達を遮断する必要があるのに対し、publish_serverはインターネット経由の複数利用者アクセスを前提とした認証付きサービスで、外部からの到達そのものが要件であり、ネットワーク境界の防御はRenderのプラットフォーム層（TLS終端・リバースプロキシ）が担う。
   `uv`自体のインストールは不要：Renderはサービスのルートディレクトリに`uv.lock`があれば`uv`を自動的に使えるようにする（一次ソース：https://render.com/docs/uv-version 「Render automatically adds uv to your Python service's runtime if your project's root directory includes a `uv.lock` file.」）。ビルドコマンドの公式サンプルは`uv sync`（https://render.com/docs/deploys ）であり、`--no-dev`はuv公式のフラグ（開発用パッケージを除く）
5. 環境変数を設定する（2章）。`PUBLISH_CORS_ALLOWED_ORIGINS`は**設定不要**（同一オリジンのためCORS自体が不要）
6. **Alembicマイグレーションの実行場所について**：Renderの「Pre-Deploy Command」機能（ビルド後・デプロイ反映前に実行、DBマイグレーション用途として案内されている）は**有料プランのみ対応**（一次ソース：Render公式ブログ・コミュニティ記載。無料プランはビルドコマンドに含める運用が必要）。どちらのプランでも動く構成として、本書は上記4のビルドコマンドにマイグレーションを含める方式を採る（`alembic upgrade head`は未適用のリビジョンが無ければ何もしないため、デプロイごとに実行しても安全）。有料プランでPre-Deploy Commandを使う場合はビルドコマンドから`&& uv run alembic upgrade head`を外し、Pre-Deploy Commandへ`uv run alembic upgrade head`を設定する
7. デプロイを実行し、ヘルスチェック確認（`GET /health`が`{"status":"ok","database":"ok"}`を返すこと）。`GET /`（ブラウザで開く）で公開ビューアの画面が表示されることを確認する
8. Renderのサービス設定（Settings→Health Checks）で、ヘルスチェックのパスを**`/healthz`**に変更する（1.3節・D-31。`/health`のままだとアクセスのたびにNeonのコンピュートが起動し、scale to zeroが働かなくなる）
9. 常時起動を維持する（1.3節・D-35）：
   - リポジトリの Settings→Secrets and variables→Actions→Variables で `PUBLISH_SERVER_BASE_URL`（例: `https://<サービス名>.onrender.com`、末尾スラッシュ無し）を設定し、`.github/workflows/publish-server-keepalive.yml`が有効（Actionsタブで`Enabled`）であることを確認する
   - 外部cronサービス（cron-job.org等）に、5分間隔で`<サービスURL>/healthz`へGETリクエストを送るジョブを登録する（GitHub Actionsの60日無効化ルールへの保険）
10. バックアップを設定する（6章・D-37）：リポジトリの Settings→Secrets and variables→Actions→Secrets で `PUBLISH_DATABASE_URL_DIRECT`（手順2で取得したDirect connectionの値）と`PUBLISH_BACKUP_PASSPHRASE`（バックアップ暗号化用の新規パスフレーズ、パスワード管理ツール等で生成）を設定し、`.github/workflows/publish-server-backup.yml`が有効であることを確認する
11. 以降、ドメイン・DNS設定・別ホスティングは一切不要。Renderが割り当てたURL（`https://<サービス名>.onrender.com`）をそのままローカルアプリの接続先・スマホからのアクセス先として使う

### 7.2 代替構成（別オリジン配信、独自ドメインを持つ利用者向け）

独自ドメインをお持ちで、publish_serverとビューアを分離運用したい場合のみ、以下の手順に従う。

1. 上記7.1の1〜2（Neon）と同じ
2. 上記7.1の4〜6（publish_serverのRenderデプロイ）と同じ。ただし`publish_server/static_viewer/`は不要（手順3で作らない）
3. 公開ビューア（`publish_viewer/`）をビルドする：リポジトリ直下で`npm install`→`cd publish_viewer && npm run generate:api-types`（publish_serverの最新OpenAPIスキーマから型を再生成）→`VITE_API_BASE_URL=https://<publish_serverの本番オリジン> npm run build`（9章）
4. `publish_viewer/dist/`を別の静的ホスティング（Render Static Site等）へデプロイし、9章の推奨セキュリティヘッダをホスティング側で設定する
5. publish_server側の環境変数`PUBLISH_CORS_ALLOWED_ORIGINS`に、ビューアの本番オリジンを設定する
6. ドメイン・DNS設定（publish_serverと公開ビューアを同一登録可能ドメインの別サブドメインにする。10章参照）

## 8. 想定する利用規模

個人利用規模（数名〜数十名程度）を想定。

## 9. 公開ビューア（`publish_viewer/`）のビルド・配信

### 9.1 既定の構成（同一オリジン配信、単位7）

- 開発（ローカル）：npm workspaces（リポジトリ直下の`package.json`、CODING_RULES.md「置き場所ルール」）を使い、依存関係のインストールはリポジトリ直下で行う（`npm install`）。`cd publish_viewer && npm run dev`でViteの開発サーバを起動する（既定で自己署名証明書によるHTTPS。開発時のみ、本番の同一オリジン配信にはHTTPS証明書の個別用意は不要、Renderが提供する）。`/api`はpublish_server（既定で開発ポート8200、`uv run uvicorn app.main:app --reload --port 8200`で起動）へプロキシする。
- 本番用のビルド・組み込みは`publish_server/scripts/build_viewer.py`が行う（7.1参照）。`VITE_API_BASE_URL`は設定しない（既定の相対パス`/api/v1`のまま、同一オリジンで通信する）。
- セキュリティヘッダ・CSPはpublish_server自身が返す（`publish_server/app/middleware/security_headers.py`、パス別にAPI用・ビューア用を分けている）。ホスティング側での個別設定は不要。

### 9.2 代替構成（別オリジン配信、独自ドメインを持つ利用者向け）

- **本番ビルド時の接続先設定（`VITE_API_BASE_URL`）**：`publish_viewer/src/api/client.ts`のAPI接続先は既定で相対パス`/api/v1`。別サブドメインで配信する場合、相対パスのままだと公開ビューア自身のオリジンへリクエストしてしまい到達できないため、ビルド時に環境変数`VITE_API_BASE_URL`へpublish_serverの本番オリジン（例: `https://api.example.com`、末尾スラッシュ無し）を設定すること（Viteの環境変数はビルド時に埋め込まれる、公式の仕組み）：
  ```
  VITE_API_BASE_URL=https://api.example.com npm run build
  ```
- 本番ビルド：`cd publish_viewer && npm run build`で`dist/`に静的ファイルを出力する（`npm run generate:api-types`でpublish_serverの最新OpenAPIスキーマから型を再生成してから実行すること）。
- 配信：`dist/`配下を静的ホスティング（Render Static Site等）にそのままアップロードする。publish_viewer自体はAPIサーバを兼ねないため、サーバ側の実行環境（Python等）は不要。
- **セキュリティヘッダ・CSP**：同一オリジン構成とは異なり、この構成ではpublish_server自身のCSPはビューアに適用されない。ビューアのホスティング先で、以下のレスポンスヘッダを個別に設定すること：
  | ヘッダ | 推奨値 |
  | --- | --- |
  | `Content-Security-Policy` | `default-src 'self'; connect-src 'self' <publish_serverの本番オリジン>; img-src 'self'; style-src 'self'; script-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'` |
  | `X-Content-Type-Options` | `nosniff` |
  | `X-Frame-Options` | `DENY` |
  | `Referrer-Policy` | `no-referrer` |

  `connect-src`には上記`VITE_API_BASE_URL`で設定したオリジンと同じ値を指定する。
  Renderの静的サイトは`_headers`ファイル（Netlify/Cloudflare Pages等が使う方式）をサポートしておらず、**Renderダッシュボード上でヘッダを設定する**（一次ソース：https://render.com/docs/static-site-headers 。「ヘッダパスはドメインを含まない相対パスで、サイトに紐づく全カスタムドメインに一致する。ワイルドカード〈`/*`等〉が使える」「ヘッダ名は大文字小文字を区別しない」との記載を確認済み。render.yamlでの設定方法は同ページに記載が無く、本書では未検証）。他のホスティング先を選ぶ場合は、同等のレスポンスヘッダ設定機能があることをそのサービスの公式ドキュメントで確認すること（CLAUDE.md情報源信頼性ルール）。

## 10. 公開ビューアのCookie前提（SameSite）

publish_serverのセッションCookie（`publish_session`）は`HttpOnly`・`Secure`・`SameSite=Strict`で発行する（D-18、`publish_server/app/api/auth.py`）。`SameSite=Strict`のCookieは、リクエスト元ページの「サイト」（実効トップレベルドメイン+1、eTLD+1）とCookieの発行元が一致する場合にのみ送信される。

**既定の構成（9.1・同一オリジン配信）では、この節の内容を気にする必要は無い。** publish_serverと公開ビューアが完全に同じオリジンのため、`SameSite=Strict`は何の制約にもならない。

以下は**代替構成（9.2・別オリジン配信）を選ぶ場合のみ**関係する：

- publish_serverと公開ビューアは、**同一の登録可能ドメイン（eTLD+1）配下の別サブドメイン**（例: `api.example.com`と`view.example.com`）として運用すること。完全に異なるドメインにすると、ブラウザが`SameSite=Strict`のCookieを送信せず、ログイン状態を維持できない。
- **`*.onrender.com`等、ホスティング事業者が割り当てる既定ドメインは使えない**（2026-12-02の実機デプロイで判明、D-30）。`onrender.com`はPublic Suffix Listに登録されており、同じ`onrender.com`配下の別サービスであっても別サイト扱いになるため、`SameSite=Strict`のCookieが機能しない。別オリジン構成を選ぶ場合は独自ドメインの取得が必須。
- `Secure`属性があるため、公開ビューアの配信・publish_serverへの通信はいずれもHTTPS必須（ローカル開発時はViteの自己署名証明書〈`publish_viewer/vite.config.ts`の`@vitejs/plugin-basic-ssl`〉で代替する。初回アクセス時にブラウザの警告を承認する必要がある）。
- **登録可能ドメイン配下に信頼できないサブドメインを追加しないこと**。`SameSite=Strict`の判定は「サイトが同じか」のみで行われるため、同じルートドメイン配下の別サブドメインであれば（`PUBLISH_CORS_ALLOWED_ORIGINS`の許可外であっても）ブラウザは自動的にCookieを付与する。CORSの許可オリジン一覧はJS経由の応答読み取りを防ぐ層であり、Cookie送信自体を防ぐものではない。
- 公開ビューア自体にXSS脆弱性があれば、HttpOnly属性はCookie窃取を防ぐが、ページ上で動くスクリプトはアンビエントなCookie経由で認証済みGETリクエストを行えてしまう（CSRFトークンもReactのstate、すなわち同じJS実行コンテキスト内にあるため同時に読み取られる）。公開ビューアの表示部分（単語帳カード・クイズの問題文・解説等のユーザー入力由来データ）で、CLAUDE.mdが禁止する生HTML挿入系APIを一切使わないことが、この構成における最後の防御線になる（`xss-reviewer`による多層防御）。

## 11. 運用（アカウント削除・公開停止、単位6で新設）

MVPでは**アカウント削除の自己サービスAPIを実装していない**（`publish_server/app/api/`配下に該当エンドポイントは無い。本書作成時点での確認済み事項）。削除したい利用者からの申し出があった場合、サーバ運用者（本書の読者）が以下の手順でDB側を直接操作する必要がある。

### 11.1 アカウント削除（サーバ運用者による手動操作）

1. 利用者から申し出のあったユーザー名（`publish_account.username`）を確認する。
2. `publish_account`テーブルの該当行を削除する（`DELETE FROM publish_account WHERE username = '<username>';`）。
3. 関連テーブル（`publish_api_token`・`publish_session`・`published_gantt_snapshot`・`published_vocab_deck`・`published_vocab_answer_record`・`share_link`）は、すべて`account_id`に`ON DELETE CASCADE`が設定されているため（`publish_server/app/models/*.py`各テーブルの外部キー定義）、上記2の削除だけで自動的に連動削除される。個別のDELETE文を追加で実行する必要は無い。
4. 削除は取り消せない（バックアップ以外に復元手段は無い）。実行前に、本当に対象アカウントかをユーザー名で再確認すること。

利用者側のローカルアプリの「切断」ボタン（`backend/app/services/publish_local_service.py`の`disconnect`）は、**ローカルのAPIトークン・接続状態を消すのみ**で、サーバ側のアカウント・トークン・データには一切触れない（`disconnect`のdocstring参照：パスワードを保存しないため再ログイン無しにサーバ側トークンを失効させられない設計上の制約）。利用者が「サーバ側のデータも消したい」場合は、ローカルの各公開対象で明示的に「公開停止」する（11.2参照）か、アカウント自体の削除をサーバ運用者へ依頼する必要がある。この制約は利用者向けヘルプ・問い合わせ対応時に説明できるようにしておくこと。

### 11.2 公開停止（利用者の自己サービス操作、参考）

公開対象（ガント・単語帳）単位の「公開停止」はローカルアプリから利用者自身が行える（`DELETE /api/v1/publish/{type}/{local_id}`相当のローカルAPI→publish_serverの`publish_target`削除系API）。目標の削除・完了・中断（アーカイブは対象外）に連動して自動的にも実行される（D-27）。サーバ運用者側での対応は不要。到達失敗時（サーバ停止中等）は孤立データが残りうるが、再接続後に利用者が選び直せば解消する（単位4、専用の再試行キューは実装していない）。
