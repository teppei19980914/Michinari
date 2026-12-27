"""認証状態の管理（設計書 ロジック・プロンプト編16.2、データ構造編5.8）。

PAT（Personal Access Token）を主経路とする。PAT未設定・無効時のみ、設定画面から
ブラウザ経由のフォールバック認証フローを提供する。ブラウザ起動と待機を伴うため
バックグラウンドスレッドで実行し、APIスレッドをブロックしない（16.2）。
"""

import threading
from dataclasses import dataclass, field

from newtonx_adk.auth import AuthManager
from newtonx_adk.config import ConfigManager
from sqlalchemy.orm import Session

from app.ai import client as ai_client
from app.constants.app_setting_keys import AI_ASSISTANT_UID_PREFIX
from app.services import setting_reader


@dataclass
class _LoginState:
    in_progress: bool = False
    lock: threading.Lock = field(default_factory=threading.Lock)


#: フォールバック認証の進行状況（単一利用者・単一プロセスのローカル動作が前提のため、
#: プロセス内の共有状態として保持する。データ構造編6.1「認証なし（単一利用者、ローカル動作）」）。
_state = _LoginState()


@dataclass(frozen=True)
class AiStatusSnapshot:
    authenticated: bool
    model_status: dict[str, bool]
    login_in_progress: bool
    #: 用途ごとのアシスタント設定（app_setting）のうち、NewtonX側で既に提供終了・廃止され
    #: 現在は使えないものの設定項目名（`assistant_uid_<用途>`、フロントエンドの
    #: `ASSISTANT_FIELDS`のfield値と一致させる）。期間・テーマ単位で会話を使い回す機能
    #: （月次報告・振り返り・単語帳クイズ等）は、廃止後もその会話が403で送信に失敗し続け、
    #: 利用者からは原因が分からない（2026-12-27実機確認）。設定画面側で案内するための早期
    #: 検知として返す。
    unavailable_assistant_fields: list[str] = field(default_factory=list)


def _confirms_connectivity(session: Session) -> list[dict] | None:
    """ローカル判定を通過した状態から、実際にAI基盤と通信できるかを確認する
    （`get_status`・`register_pat`で共通、2026-10-16切り出し）。

    `AuthManager.is_authenticated()`はPATが空文字でないか等のローカル判定のみで、
    Hostの形式ミスや無効なPAT・サーバ側で失効したPATでも「認証済み」と表示されてしまう
    （仕様書6.11「接続を確認する」の記述と実装の乖離、2026-10-14の実機障害）。ここでは
    アシスタント一覧取得（`GET /user/assistants`、開発キット`NewtonXClient.get_assistants`の
    ソースコードで存在を確認済み。CLAUDE.md 情報源の信頼性ルール）という実際の通信を伴う
    軽量なAPIを呼び、応答が得られるかで最終判定する。`get_model_status`は非2xxでも例外を
    投げず空辞書を返すフォールバックを持つため（newtonx_adk/client.py）、疎通の成否が
    APIレベルで確実に判定できるget_assistantsを選んだ。

    戻り値をそのまま`get_status`のアシスタント廃止検知へ再利用する（2026-12-27、
    CLAUDE.md DRYの原則。同じ一覧取得を往復で2回呼ばない）ため、疎通不可ならNone、
    疎通できれば取得した一覧を返す。
    """
    try:
        return ai_client.get_assistants(session)
    except Exception:  # noqa: BLE001 - 疎通確認の失敗理由を問わず「接続できない」扱いにする
        return None


def _unavailable_assistant_fields(session: Session, assistants: list[dict]) -> list[str]:
    """設定中の用途ごとのアシスタントUIDのうち、現在のアシスタント一覧に存在しないものの
    設定項目名を返す（2026-12-27、NewtonX側のアシスタント廃止検知）。

    app_setting.key（例: "ai.assistant_uid.goal_retrospective_work_monthly"）から、
    フロントエンドの`ASSISTANT_FIELDS`が持つfield名（例:
    "assistant_uid_goal_retrospective_work_monthly"）への変換は、接頭辞"ai."を除いて
    "."を"_"に置換するだけの機械的な対応になる（設定画面のフィールド名の命名規則、
    `assistantFields.ts`参照）。
    """
    available_uids = {str(a.get("uid")) for a in assistants}
    unavailable_fields = []
    for key, value in setting_reader.get_items_with_prefix(session, AI_ASSISTANT_UID_PREFIX):
        if value and value not in available_uids:
            field_name = key.removeprefix("ai.").replace(".", "_")
            unavailable_fields.append(field_name)
    return sorted(unavailable_fields)


def _not_authenticated_status() -> AiStatusSnapshot:
    """未認証（ローカル判定・疎通確認のいずれかで失敗）を表すスナップショットを返す
    （`get_status`の2つの早期returnで共通、2026-12-27のassistants一覧再利用に伴う分岐追加で
    重複したため切り出し。CODING_RULES.md DRYの原則）。
    """
    return AiStatusSnapshot(
        authenticated=False, model_status={}, login_in_progress=_state.in_progress
    )


def get_status(session: Session) -> AiStatusSnapshot:
    """認証状態とAI基盤の稼働状況を取得する（データ構造編6.2 GET /ai/status）。

    `authenticated`は、ローカルのPAT/トークンの有無（`is_authenticated`）だけでなく、
    実際にAI基盤と通信できたか（`_confirms_connectivity`）まで確認した結果にする。
    PATがローカルに残っているがサーバ側では失効している場合、ローカル判定だけでは
    区別できない（2026-10-14の実機障害：失効後もこの判定だけは「認証済み」のままだった）。
    """
    if not ai_client.is_authenticated(session):
        return _not_authenticated_status()
    assistants = _confirms_connectivity(session)
    if assistants is None:
        return _not_authenticated_status()
    try:
        model_status = ai_client.get_model_status(session)
    except Exception:  # noqa: BLE001 - 稼働状況の取得失敗で状態確認自体を失敗させない（16.7）
        model_status = {}
    return AiStatusSnapshot(
        authenticated=True,
        model_status=model_status,
        login_in_progress=_state.in_progress,
        unavailable_assistant_fields=_unavailable_assistant_fields(session, assistants),
    )


def register_pat(session: Session, *, host: str | None, personal_access_token: str) -> bool:
    """Host・PATを開発キットの設定へ反映し、軽量なAPI呼び出しで実際にAI基盤と通信できるか
    まで確認する（16.2「設定画面からのPAT登録」、S-5 5-2）。戻り値は疎通確認結果
    （`_confirms_connectivity`参照）。PAT・トークンはapp_settingへ保存しない（5.8）。
    """
    config_manager = ConfigManager()
    snapshot = ai_client.read_config_snapshot(session)
    if host:
        snapshot["host"] = host
    snapshot["personal_access_token"] = personal_access_token
    ai_client.apply_config_snapshot(config_manager, snapshot)
    if not AuthManager(config_manager).is_authenticated():
        return False
    return _confirms_connectivity(session) is not None


def start_fallback_login(session: Session) -> bool:
    """フォールバック認証（ブラウザ経由）をバックグラウンドスレッドで開始する（16.2）。

    既に進行中の場合は何もしない。戻り値は新規に開始したかどうか。
    """
    with _state.lock:
        if _state.in_progress:
            return False
        _state.in_progress = True

    snapshot = ai_client.read_config_snapshot(session)

    def _run() -> None:
        try:
            ai_client.start_browser_login(snapshot)
        except Exception:  # noqa: BLE001 - 失敗理由はGET /ai/statusの再ポーリングで確認する
            pass
        finally:
            with _state.lock:
                _state.in_progress = False

    threading.Thread(target=_run, daemon=True).start()
    return True


def logout(session: Session) -> None:
    """トークンを破棄する（データ構造編6.2 POST /ai/logout）。"""
    ai_client.logout(session)
