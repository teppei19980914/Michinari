# INFRASTRUCTURE.md — インフラ構成・環境情報（Web公開サービス）

| 版 | 日付 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-11-28 | 初版（骨子のみ、単位1）。開発Todo_Web公開_v1.0.md 付録Aを基に作成。最終化は単位6 |
| v0.2 | 2026-11-28 | 単位2実装分の環境変数を追記（D-20の上限値4件・D-09の論理日境界時刻1件） |
| v0.3 | 2026-11-29 | 単位3実装分（公開ビューア`publish_viewer/`）のホスティング方針・Cookie前提・デプロイ手順を追記 |
| v0.4 | 2026-11-29 | 単位4拡張（ローカル解答実績のWeb同期）の環境変数1件を追記 |
| v1.0 | 2026-12-01 | 単位6（最終化）。公開ビューアのセキュリティヘッダ・CSP推奨値を追記（9章、xss-reviewerレビュー2026-12-01のMEDIUM対応）。公開ビューアのAPI接続先をビルド時環境変数`VITE_API_BASE_URL`で切替可能にした変更を反映（9章、別サブドメイン配信時に相対パス`/api/v1`では到達できなかった実装上のギャップの修正）。サーバ運用（アカウント削除・公開停止）の節を新設（11章）。デプロイ手順を最終化（7章） |
| v2.0 | 2026-12-03 | 単位7。**公開ビューアの配信方式を全面的に書き直し**：publish_server自身が同一オリジンで配信する構成（独自ドメイン不要、D-30）を既定とし、単位3の別オリジン構成（独自ドメイン必須）は選択肢として残した（1章・7章・9章・10章）。実際のデプロイ作業で判明した問題（Supabase接続のIPv6/Session pooler切替、RenderのBuild/Start Commandの取り違えやすさ）を反映 |

本ドキュメントは`publish_server/`（Web公開サービス、開発Todo_Web公開_v1.0 D-12）のサーバー構築者向け
情報を記載する。既存のデスクトップアプリ（`backend/`）はローカル完結のため対象外（配布は
`OPERATIONS.md` 7.4のPyInstaller方式を継続）。

## 1. ホスティング構成

### 1.1 既定の構成：同一オリジン配信（独自ドメイン不要、単位7・D-30で確定）

| 役割 | サービス | 選定理由 |
| --- | --- | --- |
| DB | Supabase（マネージドPostgreSQL） | D-13・D-23で確定したPostgreSQLを、自前運用せずマネージドで利用する |
| アプリ本体 + 公開ビューア | Render（Web Service、Python Native Environment）1サービスのみ | publish_server自身が公開ビューアの静的ファイルも同一オリジンで配信する（`publish_server/app/main.py`、単位7）。独自ドメイン・追加のホスティング費用が不要。Dockerfile不要でFastAPI常駐プロセスを動かせる（CLAUDE.md「Dockerは使わない」の例外化〈D-15〉を迫られない） |

**これが既定の推奨構成**：独自ドメインを持たない、またはコストを抑えたい利用者はこちらを選ぶ。無料ホスティングの既定ドメイン（`*.onrender.com`等）はPublic Suffix Listに登録されており、別オリジン構成（1.2）ではセッションCookie（SameSite=Strict）が機能しないため、同一オリジン配信が実質的に必須になる（D-30の経緯参照）。

### 1.2 代替構成：別オリジン配信（独自ドメインを持つ利用者向け、単位3の構成）

| 役割 | サービス | 選定理由 |
| --- | --- | --- |
| DB | Supabase（マネージドPostgreSQL） | 1.1と同じ |
| アプリ本体（publish_server） | Render（Web Service） | 1.1と同じ |
| 公開ビューア（publish_viewer） | 別の静的サイト（Render Static Site等）。publish_serverとは**同一の登録可能ドメイン（eTLD+1）配下の別サブドメイン**で運用する（独自ドメインが必須、10章参照） | publish_serverとビューアを独立にスケール・更新したい場合や、ビューアをCDN配信したい場合に選ぶ |

独自ドメインをお持ちで、publish_serverとビューアを分離運用したい場合のみこちらを選ぶ。手順は7.2参照。

Render・Supabaseの無料/低コスト枠の条件は変わりやすいため、実際の契約前に各公式ドキュメントで
最新の仕様を確認すること（CLAUDE.md情報源信頼性ルール。本書作成時点では一次ソース未検証）。

## 2. 環境変数（`publish_server/app/config.py` `Settings`、`PUBLISH_`プレフィックス）

| 変数名 | 用途 | 既定値（開発用） |
| --- | --- | --- |
| `PUBLISH_DATABASE_URL` | DB接続文字列。本番はSupabaseの`postgresql+psycopg://...`を設定する | `sqlite:///./publish_server.db` |
| `PUBLISH_CORS_ALLOWED_ORIGINS` | 公開ビューアのオリジン（カンマ区切り、複数可）。**1.1の既定構成（同一オリジン配信）では設定不要（空のままでよい）**。1.2の別オリジン構成を選ぶ場合のみ、ビューアの本番オリジンを設定する | 空（CORS無効） |
| `PUBLISH_LOGIN_MAX_ATTEMPTS` | ログイン試行回数制限（D-17） | `5` |
| `PUBLISH_LOGIN_LOCKOUT_MINUTES` | ロック時間（分） | `15` |
| `PUBLISH_SESSION_LIFETIME_HOURS` | セッションの有効期限（時間） | `24` |
| `PUBLISH_MAX_SNAPSHOT_BYTES` | スナップショット1件あたりの最大サイズ（JSON化後、D-20） | `2097152`（2MB） |
| `PUBLISH_MAX_VOCAB_CARDS` | 単語帳カード数上限（公開1件あたり、D-20） | `500` |
| `PUBLISH_MAX_QUIZ_QUESTIONS` | 問題数上限（公開1件あたり、D-20） | `1000` |
| `PUBLISH_MAX_FIELD_CHARS` | 1フィールドの文字数上限（D-20） | `2000` |
| `PUBLISH_MAX_ANSWER_UPLOAD_BATCH_SIZE` | ローカル解答実績のWeb同期（単位4拡張）で1回のアップロードに含めてよい件数の上限（DoS対策、D-20と同じ考え方） | `1000` |
| `PUBLISH_TODAY_BOUNDARY_HOUR` | 「今日」の論理日の境界時刻（UTC・0〜23、D-09）。ローカル側`CALENDAR_DAY_BOUNDARY_HOUR`とは異なり、複数利用者が同じプロセスを共有するためサーバ全体で1つの値とする | `0` |
| `PUBLISH_LOG_LEVEL` | ログレベル | `INFO` |

単位1計画時点の付録Aでは上記上限値を`MAX_SNAPSHOT_BYTES`／`MAX_SNAPSHOT_ITEMS`／`MAX_FIELD_CHARS`
の3変数として想定していたが、単位2実装では既存の`PUBLISH_`プレフィックス（他の環境変数と同じ
命名規則）に揃え、かつ単語帳カード数と問題数を別上限値として分離した（`MAX_SNAPSHOT_ITEMS`→
`PUBLISH_MAX_VOCAB_CARDS`・`PUBLISH_MAX_QUIZ_QUESTIONS`の2変数）。

開発Todo_Web公開_v1.0.md 付録Aの計画段階では`SESSION_SECRET`（セッション署名・CSRFトークン
生成用の秘密鍵）も環境変数として想定していたが、単位1の実装ではセッション・CSRFトークンとも
`secrets.token_urlsafe`による乱数（署名なし、DB側で都度ハッシュ照合）とする設計を採用したため
不要になり、実装していない（2026-11-28、secret-reviewerレビューで未使用の既定値であることが
判明し削除）。

## 3. DB

PostgreSQL（Supabase）。Alembicでマイグレーション管理する（`publish_server/alembic/`）。
接続ドライバ`psycopg`／`psycopg-binary`はLGPL-3.0-onlyライセンス（dist-info METADATAで確認済み、
dependency-reviewerレビュー2026-11-28）。publish_serverは自社運用のSaaSとして動かす前提（第三者への
ソース・バイナリ配布は行わない）であればLGPLv3の頒布条項には該当しない。将来、配布形態を変える
場合（セルフホスト向け配布等）は要再確認。
開発・テストはSQLite（既定値）で動作する（`publish_server/app/database.py`、`tests/conftest.py`）。

## 4. TLS

publish_server自体はTLSを終端しない。Renderが前段でTLS終端を行う（Transfer）。

## 5. ログ

パスワード・トークン平文をログへ出力しない（`publish_server/app/api/errors.py`の
`RequestValidationError`ハンドラが入力値そのものをログへ残さない設計、backend/app/api/errors.pyと
同じ方針）。

## 6. バックアップ

Supabase側の定期バックアップ機能を利用する想定（保持期間等の詳細は未確定、
開発Todo_Web公開_v1.0.md 10章9節）。

## 7. デプロイ手順

### 7.1 既定の構成（同一オリジン配信、独自ドメイン不要）

1. Supabaseでプロジェクトを作成する。**「Connect」画面で「Session pooler」の接続文字列を選ぶこと**（「Direct connection」はIPv6専用アドレスにしか解決されず、Render等IPv6非対応のホストからは`Network is unreachable`で接続できない。一次ソース：[Supabase公式トラブルシューティング](https://supabase.com/docs/guides/troubleshooting/supabase--your-network-ipv4-and-ipv6-compatibility-cHe3BP)）。Session poolerの接続文字列はユーザー名が`postgres.<project-ref>`形式になる（Direct connectionの`postgres`とは異なる、[公式ドキュメント](https://supabase.com/docs/reference/postgres/connection-strings)）
2. Supabaseが示す接続文字列は`postgresql://...`形式だが、publish_serverはpsycopg（v3）を使うため、スキームを`postgresql+psycopg://...`へ書き換えた値を`PUBLISH_DATABASE_URL`に設定する（`publish_server/pyproject.toml`のコメント、SQLAlchemy公式ドキュメント参照）
3. 手元の開発環境で公開ビューアをビルドし、publish_server内に組み込む：
   ```
   cd publish_server
   uv run python scripts/build_viewer.py
   ```
   （`publish_server/static_viewer/`が生成される。これをコミットしてpushする。`VITE_API_BASE_URL`は設定しない＝相対パスのまま同一オリジンで通信する。ビューアの画面を更新するたびに、このスクリプトを再実行してコミットし直す必要がある）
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
8. 以降、ドメイン・DNS設定・別ホスティングは一切不要。Renderが割り当てたURL（`https://<サービス名>.onrender.com`）をそのままローカルアプリの接続先・スマホからのアクセス先として使う

### 7.2 代替構成（別オリジン配信、独自ドメインを持つ利用者向け）

独自ドメインをお持ちで、publish_serverとビューアを分離運用したい場合のみ、以下の手順に従う。

1. 上記7.1の1〜2（Supabase）と同じ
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
3. 関連テーブル（`publish_api_token`・`publish_session`・`published_gantt_snapshot`・`published_vocab_deck`・`published_quiz_question`・`quiz_answer_record`・`share_link`）は、すべて`account_id`に`ON DELETE CASCADE`が設定されているため（`publish_server/app/models/*.py`各テーブルの外部キー定義）、上記2の削除だけで自動的に連動削除される。個別のDELETE文を追加で実行する必要は無い。
4. 削除は取り消せない（バックアップ以外に復元手段は無い）。実行前に、本当に対象アカウントかをユーザー名で再確認すること。

利用者側のローカルアプリの「切断」ボタン（`backend/app/services/publish_local_service.py`の`disconnect`）は、**ローカルのAPIトークン・接続状態を消すのみ**で、サーバ側のアカウント・トークン・データには一切触れない（`disconnect`のdocstring参照：パスワードを保存しないため再ログイン無しにサーバ側トークンを失効させられない設計上の制約）。利用者が「サーバ側のデータも消したい」場合は、ローカルの各公開対象で明示的に「公開停止」する（11.2参照）か、アカウント自体の削除をサーバ運用者へ依頼する必要がある。この制約は利用者向けヘルプ・問い合わせ対応時に説明できるようにしておくこと。

### 11.2 公開停止（利用者の自己サービス操作、参考）

公開対象（ガント・単語帳）単位の「公開停止」はローカルアプリから利用者自身が行える（`DELETE /api/v1/publish/{type}/{local_id}`相当のローカルAPI→publish_serverの`publish_target`削除系API）。目標の削除・完了・中断（アーカイブは対象外）に連動して自動的にも実行される（D-27）。サーバ運用者側での対応は不要。到達失敗時（サーバ停止中等）は孤立データが残りうるが、再接続後に利用者が選び直せば解消する（単位4、専用の再試行キューは実装していない）。
