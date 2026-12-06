"""publish_serverのインフラ設定（接続先・秘密情報・ログイン制限値）。

CLAUDE.md「接続先・秘密情報・上限値は環境変数または設定に外部化し、ソースに直接書かない」
に従う。付録A（docs/開発Todo_Web公開_v1.0.md／docs/INFRASTRUCTURE.md）で定義した環境変数名と
一致させること（二重管理しない、CODING_RULES.md DRYの原則）。

本番ではD-13・10章#2で確定したとおりNeon（マネージドPostgreSQL、D-34で2026-12-06に
Supabaseから移行）の接続文字列を`PUBLISH_DATABASE_URL`（プーリング接続）・
`PUBLISH_DATABASE_URL_DIRECT`（直接接続、D-33）へ設定する。開発・テストでは既定値のSQLiteで動作する
（backend/app/config.pyと同じ、ローカルでPostgreSQLサーバーを用意せずに開発できるようにする
ための既定値であり、本番相当の検証はpublish_server/tests/test_migrations.pyで
`alembic upgrade head`が通ることを確認する）。
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PUBLISH_", env_file=".env")

    #: アプリ本体（publish_server起動時）の接続先。本番ではNeonのプーリング接続
    #: （`-pooler`付きホスト名、D-34）を設定する（[Neon公式](https://neon.com/docs/connect/connection-pooling)
    #: "Use a pooled connection by default."）。
    database_url: str = "sqlite:///./publish_server.db"

    #: Alembicマイグレーション専用の直接接続先（D-33）。未設定時は`database_url`を使う
    #: （SQLite開発環境・移行期間中で2変数構成へ切り替えていない場合の後方互換）。本番では
    #: Neonの直接接続（`-pooler`なし）を設定する（Neon公式がスキーママイグレーションに
    #: 直接接続を推奨：https://neon.com/docs/connect/connection-pooling ）。
    database_url_direct: str | None = None

    #: PostgreSQL接続プール設定（単位8・D-32）。Neonのscale to zero（アイドル5分で
    #: コンピュートが自動停止）と相性の良い値にする。dry-reviewerレビュー2026-12-06：
    #: 他の閾値（下記max_snapshot_bytes等）と同じくソースに直接書かずここへ外部化する。
    #: SQLite（開発・テスト）では使わない（`app/database.py`参照）。
    db_pool_size: int = 2
    db_pool_max_overflow: int = 3
    #: 5分（300秒）より短くし、Neonのscale to zeroを妨げないようにする（一次ソース未検証、
    #: 開発Todo_Web公開_v1.0.md 単位8参照。Defragoの実績値を踏襲）。
    db_pool_recycle_seconds: int = 280

    #: 公開ビューア（単位3）のオリジン。CORSの許可元に使う（D-18）。未設定時は空（CORS無効）。
    cors_allowed_origins: str = ""

    #: ログイン試行回数制限（D-17、開発Todo_Web公開_v1.0 10章6節で確定した初期値）。
    login_max_attempts: int = 5
    login_lockout_minutes: int = 15

    #: セッションの有効期限（時間）。D-18のセッション設計に必要な値だが、具体的な時間は
    #: 開発Todoに記載が無いため、一般的なWebアプリの実務値（24時間）を既定値とし、
    #: 環境変数で上書き可能にする。
    session_lifetime_hours: int = 24

    #: 公開APIで受け取るスナップショットの上限（D-20、開発Todo_Web公開_v1.0 10章6節で確定）。
    #: 値はソースに直接書かず、ここ（publish_server側設定＝環境変数）へ外部化する
    #: （ローカルの`app_setting`は別プロセスのため直接参照できない、D-20根拠）。
    max_snapshot_bytes: int = 2 * 1024 * 1024
    max_vocab_cards: int = 600
    max_quiz_questions: int = 1000
    max_field_chars: int = 2000
    #: ローカル解答実績のWeb同期（単位4拡張）での1回のアップロードに含めてよい件数の上限。
    #: `max_quiz_questions`と同じ桁（DoS対策、D-20と同じ考え方）。
    max_answer_upload_batch_size: int = 1000

    #: 「今日」の論理日の境界時刻（D-09、UTC・0〜23）。ローカル側`CALENDAR_DAY_BOUNDARY_HOUR`
    #: （`app_setting`、利用者ごとに変更可能）とは異なり、publish_serverは複数利用者が
    #: 同じプロセスを共有するため、サーバ全体で1つの値（環境変数）とする。既定値0
    #: （UTC日付そのまま）はローカル側の既定値と同じ「境界で前日に戻さない」挙動。
    today_boundary_hour: int = 0

    log_level: str = "INFO"


def get_settings() -> Settings:
    return Settings()


def resolve_migration_database_url(settings: Settings | None = None) -> str:
    """Alembicマイグレーション（`alembic/env.py`）が使う接続先を解決する（D-33）。

    直接接続（`database_url_direct`）が設定されていればそれを使い、未設定時はアプリ
    本体と同じ`database_url`へフォールバックする。`alembic/env.py`はモジュール読み込み時に
    1回しか実行されずテストで分岐を直接検証しづらいため（test-coverage-reviewerレビュー
    2026-12-06）、判定ロジックをここへ切り出してテストする。
    """
    settings = settings or get_settings()
    return settings.database_url_direct or settings.database_url
