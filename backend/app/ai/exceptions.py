"""開発キット例外→ドメイン例外への変換（設計書 ロジック・プロンプト編16.6）。

DomainErrorのサブクラスとして定義することで、api/errors.pyの既存の変換機構
（DomainError→HTTPレスポンス）にそのまま乗せる。
"""

from app.services.exceptions import DomainError


class AiAuthRequiredError(DomainError):
    """認証関連の例外（AuthenticationError）→ AI_AUTH_REQUIRED（16.6）。"""

    def __init__(self, message: str = "AI platform authentication is required") -> None:
        super().__init__(message)


class AiConfigError(DomainError):
    """設定関連の例外（ConfigurationError）→ AI_CONFIG_ERROR（16.6）。"""

    def __init__(self, message: str = "AI integration configuration is invalid") -> None:
        super().__init__(message)


class AiTimeoutError(DomainError):
    """タイムアウト（型による判定不可のため経過時間・メッセージで判定、16.6）→ AI_TIMEOUT。"""

    def __init__(self, message: str = "AI platform response timed out") -> None:
        super().__init__(message)


class AiError(DomainError):
    """API通信・チャット関連・基本例外（APIError/ChatError/FileUploadError/NewtonXError）
    → AI_ERROR（16.6）。頻度制限に起因する可能性があるため、呼び出し側でメッセージに
    「時間をおいて再試行してください」を含める（16.6）。
    """

    def __init__(self, message: str = "Failed to communicate with the AI platform") -> None:
        super().__init__(message)


class AiAssistantUnavailableError(DomainError):
    """メッセージ送信が403で拒否された（AiError一般ではなくこちらへ分離）→
    AI_ASSISTANT_UNAVAILABLE。NewtonX側は401（セッション切れ）だけを自動再認証の対象とし、
    403はそれとは別に区別して返す設計（newtonx_adk/client.py `_make_request`で確認済み、
    CLAUDE.md 情報源の信頼性ルール）。実機では、NewtonX側がアシスタント（モデル）の提供を
    終了すると、そのアシスタントへの送信だけがこの403を返し続けることを確認した
    （2026-12-27。`app/ai/conversation.py`のensure_conversationが会話を自動的に
    作り直す対策を入れたが、設定自体が既に廃止済みアシスタントを指している場合は
    作り直しても再び403になるため、ここで専用の案内に変える）。
    """

    def __init__(self, message: str = "AI platform rejected the request (403)") -> None:
        super().__init__(message)
