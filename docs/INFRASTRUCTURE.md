# INFRASTRUCTURE.md — インフラ構成・環境情報（Web公開サービス）

| 版 | 日付 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-11-28 | 初版（骨子のみ、単位1）。開発Todo_Web公開_v1.0.md 付録Aを基に作成。最終化は単位6 |
| v0.2 | 2026-11-28 | 単位2実装分の環境変数を追記（D-20の上限値4件・D-09の論理日境界時刻1件） |
| v0.3 | 2026-11-29 | 単位3実装分（公開ビューア`publish_viewer/`）のホスティング方針・Cookie前提・デプロイ手順を追記 |
| v0.4 | 2026-11-29 | 単位4拡張（ローカル解答実績のWeb同期）の環境変数1件を追記 |

本ドキュメントは`publish_server/`（Web公開サービス、開発Todo_Web公開_v1.0 D-12）のサーバー構築者向け
情報を記載する。既存のデスクトップアプリ（`backend/`）はローカル完結のため対象外（配布は
`OPERATIONS.md` 7.4のPyInstaller方式を継続）。

## 1. ホスティング構成（利用者確認済み、2026-11-28）

| 役割 | サービス | 選定理由 |
| --- | --- | --- |
| DB | Supabase（マネージドPostgreSQL） | D-13・D-23で確定したPostgreSQLを、自前運用せずマネージドで利用する |
| アプリ本体（publish_server） | Render（Web Service、Python Native Environment） | Dockerfile不要でFastAPI常駐プロセスを動かせる。CLAUDE.md「Dockerは使わない」（デスクトップ配布前提の既存ルール）の例外化（D-15）を迫らずに済む。TLS終端・環境変数管理・git連携を標準提供 |
| 公開ビューア（publish_viewer、単位3） | 静的サイトとして別オリジンでホスティング（例: Renderの別Static Site、または同等の静的ホスティング）。publish_serverとは**同一の登録可能ドメイン（eTLD+1）配下の別サブドメイン**で運用する（下記「10. 公開ビューアのCookie前提」参照） | publish_server側は単位1・2で「API専用（`Content-Security-Policy: default-src 'none'`）・別オリジンからのCORS前提」として実装済み。公開ビューアがHTMLを配信する場合はCSP設計が異なるため、publish_server自身には同梱しない |

Render・Supabaseの無料/低コスト枠の条件は変わりやすいため、実際の契約前に各公式ドキュメントで
最新の仕様を確認すること（CLAUDE.md情報源信頼性ルール。本書作成時点では一次ソース未検証）。

## 2. 環境変数（`publish_server/app/config.py` `Settings`、`PUBLISH_`プレフィックス）

| 変数名 | 用途 | 既定値（開発用） |
| --- | --- | --- |
| `PUBLISH_DATABASE_URL` | DB接続文字列。本番はSupabaseの`postgresql+psycopg://...`を設定する | `sqlite:///./publish_server.db` |
| `PUBLISH_CORS_ALLOWED_ORIGINS` | 公開ビューア（単位3）のオリジン（カンマ区切り、複数可） | 空（CORS無効） |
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

## 7. デプロイ手順（骨子、単位6で最終化）

1. Supabaseでプロジェクトを作成し、接続文字列を取得する
2. Renderで新規Web Serviceを作成し、`publish_server/`をルートディレクトリに指定する
3. 上記の環境変数を設定する（`PUBLISH_CORS_ALLOWED_ORIGINS`には公開ビューアの本番オリジンを設定する）
4. Alembicマイグレーションを実行する（`uv run alembic upgrade head`）
5. publish_serverを起動する（Render側のビルド・起動コマンドは単位6で確定）
6. ヘルスチェック確認（`GET /health`）
7. 公開ビューア（`publish_viewer/`）を`npm install`→`npm run generate:api-types`→`npm run build`でビルドし、`publish_viewer/dist/`を別の静的ホスティング（9章参照）へデプロイする
8. ドメイン・DNS設定（publish_serverと公開ビューアを同一登録可能ドメインの別サブドメインにする。10章参照）

## 8. 想定する利用規模

個人利用規模（数名〜数十名程度）を想定。

## 9. 公開ビューア（`publish_viewer/`）のビルド・配信（単位3）

- 開発（ローカル）：npm workspaces（リポジトリ直下の`package.json`、CODING_RULES.md「置き場所ルール」）を使い、依存関係のインストールはリポジトリ直下で行う（`npm install`）。`cd publish_viewer && npm run dev`でViteの開発サーバを起動する（既定で自己署名証明書によるHTTPS、10章参照）。`/api`はpublish_server（既定で開発ポート8200、`uv run uvicorn app.main:app --reload --port 8200`で起動）へプロキシする。
- 本番ビルド：`cd publish_viewer && npm run build`で`dist/`に静的ファイルを出力する（`npm run generate:api-types`でpublish_serverの最新OpenAPIスキーマから型を再生成してから実行すること）。
- 配信：`dist/`配下を静的ホスティング（Render Static Site等）にそのままアップロードする。publish_viewer自体はAPIサーバを兼ねないため、サーバ側の実行環境（Python等）は不要。
- `publish_server`側のCSP（`default-src 'none'`、`app/middleware/security_headers.py`）は変更していない。公開ビューアはpublish_serverとは別オリジンの静的サイトであり、publish_serverにHTML等を同梱しない前提のため、この制約は公開ビューアの配信方式に影響しない。

## 10. 公開ビューアのCookie前提（SameSite、単位3）

publish_serverのセッションCookie（`publish_session`）は`HttpOnly`・`Secure`・`SameSite=Strict`で発行する（D-18、`publish_server/app/api/auth.py`）。`SameSite=Strict`のCookieは、リクエスト元ページの「サイト」（実効トップレベルドメイン+1、eTLD+1）とCookieの発行元が一致する場合にのみ送信される。

- publish_serverと公開ビューアは、**同一の登録可能ドメイン（eTLD+1）配下の別サブドメイン**（例: `api.example.com`と`view.example.com`）として運用すること。完全に異なるドメインにすると、ブラウザが`SameSite=Strict`のCookieを送信せず、ログイン状態を維持できない。
- `Secure`属性があるため、公開ビューアの配信・publish_serverへの通信はいずれもHTTPS必須（ローカル開発時はViteの自己署名証明書〈`publish_viewer/vite.config.ts`の`@vitejs/plugin-basic-ssl`〉で代替する。初回アクセス時にブラウザの警告を承認する必要がある）。
- **登録可能ドメイン配下に信頼できないサブドメインを追加しないこと**。`SameSite=Strict`の判定は「サイトが同じか」のみで行われるため、同じルートドメイン配下の別サブドメインであれば（`PUBLISH_CORS_ALLOWED_ORIGINS`の許可外であっても）ブラウザは自動的にCookieを付与する。CORSの許可オリジン一覧はJS経由の応答読み取りを防ぐ層であり、Cookie送信自体を防ぐものではない。
- 公開ビューア自体にXSS脆弱性があれば、HttpOnly属性はCookie窃取を防ぐが、ページ上で動くスクリプトはアンビエントなCookie経由で認証済みGETリクエストを行えてしまう（CSRFトークンもReactのstate、すなわち同じJS実行コンテキスト内にあるため同時に読み取られる）。公開ビューアの表示部分（単語帳カード・クイズの問題文・解説等のユーザー入力由来データ）で、CLAUDE.mdが禁止する生HTML挿入系APIを一切使わないことが、この構成における最後の防御線になる（`xss-reviewer`による多層防御）。
