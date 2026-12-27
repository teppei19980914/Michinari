"""開発キット（NewtonX ADK）のラッパ（設計書 ロジック・プロンプト編16.1〜16.2）。

開発キットの仕様は変更できないため、`myvenv/Lib/site-packages/newtonx_adk/` の
実装済みソースコード（`client.py`・`auth.py`・`config.py`・`exceptions.py`）を確認して
実装する（CLAUDE.md 情報源の信頼性ルール：ハルシネーション防止のため公式ドキュメントより
実装済みソースコードを優先。公式ドキュメント記載の `send_message` の `parent_order` 引数は
実装コードに存在しないため使用しない。実装フェーズ分割計画書 Phase5 16.3.1参照）。

認証情報（PAT等）はここでは保存しない。開発キットの設定（ConfigManager、
`~/.newtonx/config.json`）に委ねる（データ構造編5.8）。
"""

import re
import time
from dataclasses import dataclass

from newtonx_adk.auth import AuthManager
from newtonx_adk.client import NewtonXClient
from newtonx_adk.config import ConfigManager
from newtonx_adk.exceptions import (
    APIError,
    AuthenticationError,
    ChatError,
    ConfigurationError,
    FileUploadError,
    NewtonXError,
)
from sqlalchemy.orm import Session

from app.ai.exceptions import (
    AiAssistantUnavailableError,
    AiAuthRequiredError,
    AiConfigError,
    AiError,
    AiTimeoutError,
)
from app.constants.app_setting_keys import (
    AI_API_BASE_URL,
    AI_CLIENT_ID,
    AI_HOST,
    AI_MAX_RETRIES,
    AI_TENANT_ID,
    AI_TIMEOUT_SECONDS,
)
from app.services import setting_reader

#: タイムアウトを示す文字列（16.6「エラーメッセージにタイムアウトを示す文字列が含まれるか」）。
#: requests/開発キットが実際に発するメッセージに合わせて判定する（timeoutは英語表記のみ）。
_TIMEOUT_MESSAGE_MARKERS = ("timeout", "timed out")

#: 開発キットの自動再認証（Cookie再確立→デバイスコード再認証）を経てもなお401が解消しない
#: ケースを検出する（16.6 実装上の注意「認証エラーの判定方法」）。`APIError`は`status_code`
#: 属性を持つが、開発キットの全raise箇所が位置引数（メッセージ文字列）でしか渡さないため常に
#: `None`になる（ソースコードで確認済み、`newtonx_adk/client.py`の`get_folders`等）。
#: 一方メッセージは`get_folders`等のAPI系メソッドで一貫して「...に失敗: {ステータスコード}」
#: という形式のため、ここから401を検出する。
_HTTP_401_MARKER = re.compile(r"失敗:\s*401\b")

#: 401と同じ仕組みで403を検出する（16.6と同趣旨）。開発キットは401のみを自動再認証の
#: 対象とし、403は区別して返す（`newtonx_adk/client.py`の`_make_request`で確認済み、
#: CLAUDE.md 情報源の信頼性ルール）。実機では、NewtonX側がアシスタント（モデル）の提供を
#: 終了すると、そのアシスタントへの送信だけがこの403を返し続けることを確認した
#: （2026-12-27）。
_HTTP_403_MARKER = re.compile(r"失敗:\s*403\b")

#: send_messageが常に失敗することを実機確認済みのアシスタントUID（設計書 データ構造編6.2、
#: 仕様書8.9.1、実装フェーズ分割計画書Phase5前提）。UIDで判定するのは、名称（nameフィールド）
#: がAI基盤側の都合で変動する（2026-10-01実機確認：「GPT-4o mini」→「GPT-4o mini(高速)」の
#: ように末尾へ表記が追加される等）ためで、名称一致で除外すると変動時に除外漏れが起きる。
#: 将来この一覧は変動しうるため、本リストのみに依存せず、送信失敗時の汎用エラーハンドリング
#: （_translate_error によるAI_ERROR化）と併用する設計とする。
_UNSUPPORTED_ASSISTANT_UIDS = frozenset(
    {"13358019-9ed8-4578-8490-583804ef5c78", "8d0bbf4e-79c1-4f9e-9e9a-a034b784b11a"}
)


@dataclass(frozen=True)
class SendResult:
    """メッセージ送信結果（通信ログ記録用、16.8）。"""

    response_text: str
    latency_ms: int


def read_config_snapshot(session: Session) -> dict[str, object]:
    """app_settingから開発キット設定への反映用スナップショットを読み出す（16.1）。

    バックグラウンドスレッドで実行する処理（フォールバック認証、16.2）へは
    SQLAlchemy Session をそのまま渡せない（スレッドセーフでないため）ため、
    プレーンな dict に変換して受け渡す。
    PAT（personal_access_token）はapp_settingに保存しない値のため対象外とする（5.8）。
    """
    snapshot: dict[str, object] = {
        "timeout": setting_reader.get_int(session, AI_TIMEOUT_SECONDS),
        "max_retries": setting_reader.get_int(session, AI_MAX_RETRIES),
    }
    host = setting_reader.get_str(session, AI_HOST).strip()
    if host:
        snapshot["host"] = host
    client_id = setting_reader.get_str(session, AI_CLIENT_ID).strip()
    if client_id:
        snapshot["client_id"] = client_id
    tenant_id = setting_reader.get_str(session, AI_TENANT_ID).strip()
    if tenant_id:
        snapshot["tenant_id"] = tenant_id
    api_base_url = setting_reader.get_str(session, AI_API_BASE_URL).strip()
    if api_base_url:
        snapshot["api_base_url"] = api_base_url
    return snapshot


def apply_config_snapshot(config_manager: ConfigManager, snapshot: dict[str, object]) -> None:
    """read_config_snapshot() が返したスナップショットを開発キットの設定へ反映する（16.1）。"""
    config_manager.update_config(**snapshot)


def build_client(session: Session) -> NewtonXClient:
    """app_settingの設定を反映した開発キットクライアントを構築する（16.1手順）。"""
    config_manager = ConfigManager()
    apply_config_snapshot(config_manager, read_config_snapshot(session))
    return NewtonXClient(config_manager)


def _translate_error(exc: Exception, *, elapsed_seconds: float, timeout_seconds: int) -> Exception:
    """開発キット例外をドメイン例外へ変換する（16.6の対応表）。

    タイムアウト専用の例外クラスは存在しないため（16.6実装上の注意）、経過時間または
    エラーメッセージの文字列判定でAI_TIMEOUTを判定する。同様に認証専用の例外クラスも
    自動再認証後の最終的な401では使われないため（16.6実装上の注意「認証エラーの判定方法」）、
    メッセージに埋め込まれたステータスコードからAI_AUTH_REQUIREDを判定する。この判定を
    タイムアウト判定より先に行うのは、PATが失効した状態で自動再認証（ブラウザ待機を含みうる）
    に時間がかかり、結果として `elapsed_seconds >= timeout_seconds` も同時に満たすケースが
    あり得るため（その場合も実体は認証エラーであり、再試行ではなく再認証を案内すべき）。
    """
    if isinstance(exc, AuthenticationError):
        return AiAuthRequiredError(str(exc))
    if isinstance(exc, ConfigurationError):
        return AiConfigError(str(exc))
    if isinstance(exc, (APIError, ChatError, FileUploadError, NewtonXError)):
        message = str(exc)
        if _HTTP_401_MARKER.search(message):
            return AiAuthRequiredError(message)
        if _HTTP_403_MARKER.search(message):
            return AiAssistantUnavailableError(message)
        lower_message = message.lower()
        if elapsed_seconds >= timeout_seconds or any(
            marker in lower_message for marker in _TIMEOUT_MESSAGE_MARKERS
        ):
            return AiTimeoutError(message)
        return AiError(f"{exc} (retry after a short wait)")
    return AiError(str(exc))


def is_authenticated(session: Session) -> bool:
    """認証状態を確認する（16.2「起動時：Host・PATが設定済みかを確認する」）。"""
    config_manager = ConfigManager()
    apply_config_snapshot(config_manager, read_config_snapshot(session))
    return AuthManager(config_manager).is_authenticated()


def get_model_status(session: Session) -> dict[str, bool]:
    """モデルの利用可否を取得する（16.1「稼働確認：起動時にモデルの利用可否を取得する」）。"""
    client = build_client(session)
    timeout_seconds = setting_reader.get_int(session, AI_TIMEOUT_SECONDS)
    started = time.monotonic()
    try:
        return client.get_model_status()
    except Exception as exc:  # noqa: BLE001 - 開発キット例外を一律ドメイン例外へ変換するため捕捉
        raise _translate_error(
            exc, elapsed_seconds=time.monotonic() - started, timeout_seconds=timeout_seconds
        ) from exc


def get_assistants(session: Session) -> list[dict]:
    """アシスタント一覧を取得する（データ構造編6.2 GET /ai/assistants）。

    送信が常に失敗することを確認済みのアシスタント（GPT-4o mini・GPT-4o、UIDで判定）は
    選択肢から除外する（データ構造編6.2、仕様書8.9.1）。
    """
    client = build_client(session)
    timeout_seconds = setting_reader.get_int(session, AI_TIMEOUT_SECONDS)
    started = time.monotonic()
    try:
        assistants = client.get_assistants()
    except Exception as exc:  # noqa: BLE001
        raise _translate_error(
            exc, elapsed_seconds=time.monotonic() - started, timeout_seconds=timeout_seconds
        ) from exc
    return [
        assistant
        for assistant in assistants
        if assistant.get("uid") not in _UNSUPPORTED_ASSISTANT_UIDS
    ]


def create_chat_in_folder_by_name(
    session: Session, *, assistant_uid: str, folder_name: str, title: str
) -> str:
    """フォルダ名を指定してチャットを作成する（存在しない場合は自動作成、16.3手順1）。"""
    client = build_client(session)
    timeout_seconds = setting_reader.get_int(session, AI_TIMEOUT_SECONDS)
    started = time.monotonic()
    try:
        chat_uid = client.create_chat_in_folder_by_name(
            assistant_uid=assistant_uid, folder_name=folder_name, title=title
        )
    except Exception as exc:  # noqa: BLE001
        raise _translate_error(
            exc, elapsed_seconds=time.monotonic() - started, timeout_seconds=timeout_seconds
        ) from exc
    if not chat_uid:
        raise AiError("Failed to create chat in folder")
    return chat_uid


def send_message(session: Session, *, chat_uid: str, message: str) -> SendResult:
    """メッセージを送信する。Web検索・ナレッジ検索は明示的に無効化する（16.1手順4、完了条件）。"""
    client = build_client(session)
    timeout_seconds = setting_reader.get_int(session, AI_TIMEOUT_SECONDS)
    started = time.monotonic()
    try:
        response_text = client.send_message(
            chat_uid=chat_uid,
            message=message,
            knowledge_search=False,
            web_search=False,
        )
    except Exception as exc:  # noqa: BLE001
        raise _translate_error(
            exc, elapsed_seconds=time.monotonic() - started, timeout_seconds=timeout_seconds
        ) from exc
    latency_ms = int((time.monotonic() - started) * 1000)
    if response_text is None:
        raise AiError("AI platform returned an empty response")
    return SendResult(response_text=response_text, latency_ms=latency_ms)


def logout(session: Session) -> None:
    """トークンを破棄する（データ構造編6.2 POST /ai/logout）。"""
    config_manager = ConfigManager()
    apply_config_snapshot(config_manager, read_config_snapshot(session))
    AuthManager(config_manager).logout()


def start_browser_login(config_snapshot: dict[str, object]) -> bool:
    """フォールバック認証（ブラウザ経由）を実行する（16.2、PAT未設定・無効時のみ想定）。

    ブラウザ起動と待機を伴うため、呼び出し側（app/ai/auth.py）でバックグラウンドスレッド
    実行すること（APIスレッドをブロックしないため、16.2・データ構造編5.8）。config_snapshot は
    read_config_snapshot() の戻り値をスレッド起動前に読み出して渡す（Session はスレッド間で
    共有できないため）。
    """
    config_manager = ConfigManager()
    apply_config_snapshot(config_manager, config_snapshot)
    client = NewtonXClient(config_manager)
    return client.authenticate()


def delete_chat(session: Session, *, chat_uid: str) -> None:
    """チャットを削除する（ヘルプAIアシスタントの質問ごとのチャットの後始末、Phase43）。

    開発キットの `delete_chat` は戻り値で成否を返すが、実機検証（2026-10-04）で削除済みでも
    False を返す場合があったため、戻り値は使わない。削除の確認は `chat_listed_in_folder`
    で一覧を再取得して行う（開発Todo T-03）。
    """
    client = build_client(session)
    timeout_seconds = setting_reader.get_int(session, AI_TIMEOUT_SECONDS)
    started = time.monotonic()
    try:
        client.delete_chat(chat_uid)
    except Exception as exc:  # noqa: BLE001
        raise _translate_error(
            exc, elapsed_seconds=time.monotonic() - started, timeout_seconds=timeout_seconds
        ) from exc


def chat_listed_in_folder(session: Session, *, folder_name: str, chat_uid: str) -> bool:
    """指定フォルダの一覧に、チャットが残っているかを返す（削除の確認、Phase43）。

    フォルダが存在しない場合は False（残りようがない）。
    """
    client = build_client(session)
    timeout_seconds = setting_reader.get_int(session, AI_TIMEOUT_SECONDS)
    started = time.monotonic()
    try:
        folder = next((f for f in client.get_folders() if f.get("name") == folder_name), None)
        if folder is None:
            return False
        chats = client.get_folder_chats(str(folder["id"])) or []
    except Exception as exc:  # noqa: BLE001
        raise _translate_error(
            exc, elapsed_seconds=time.monotonic() - started, timeout_seconds=timeout_seconds
        ) from exc
    return any(str(chat.get("id")) == chat_uid for chat in chats)
