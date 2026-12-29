"""publish_server通信の例外→ドメイン例外への変換（開発Todo_Web公開_v1.0 単位4）。

`app/ai/exceptions.py`と同じ流儀：DomainErrorのサブクラスとして定義し、
`app/api/errors.py`の既存の変換機構（DomainError→HTTPレスポンス）にそのまま乗せる。
メッセージはID・固定文言のみで構成し、publish_server応答の自由文字列（`message`）や
利用者入力（URL等）をそのまま埋め込まない（CLAUDE.md情報源信頼性ルール・既存の
「ログ・応答へ自由入力文字列を含めない」方針、`app/api/errors.py:147`参照）。
"""

from app.services.exceptions import DomainError


class PublishServerUnreachableError(DomainError):
    """接続先に到達できない（DNS解決失敗・接続拒否・タイムアウト等）。"""

    def __init__(self, message: str = "Could not reach the publish server") -> None:
        super().__init__(message)


class PublishAuthenticationFailedError(DomainError):
    """ユーザー名またはパスワードが正しくない（アカウント作成時の重複含む別クラスを除く）。"""

    def __init__(self, message: str = "Publish server authentication failed") -> None:
        super().__init__(message)


class PublishTokenInvalidError(DomainError):
    """APIトークンが失効・無効（publish_serverが401 API_TOKEN_INVALIDを返した）。"""

    def __init__(self, message: str = "The stored publish API token is no longer valid") -> None:
        super().__init__(message)


class PublishUsernameAlreadyExistsError(DomainError):
    """アカウント作成時にユーザー名が既に使われている。"""

    def __init__(self, message: str = "That publish account username is already taken") -> None:
        super().__init__(message)


class PublishValidationError(DomainError):
    """publish_server側の入力検証エラー（上限超過等、400系）。"""

    def __init__(self, message: str = "The publish server rejected the request") -> None:
        super().__init__(message)


class PublishServerError(DomainError):
    """上記以外のpublish_server側エラー（5xx、応答形式不正等）。"""

    def __init__(self, message: str = "The publish server returned an unexpected error") -> None:
        super().__init__(message)


class PublishNotConnectedError(DomainError):
    """接続（アカウント作成・ログイン）が済んでいない状態で公開操作を行おうとした。"""

    def __init__(self, message: str = "Not connected to a publish server account") -> None:
        super().__init__(message)


class PublishTargetNotEligibleError(DomainError):
    """公開機能はEXAM（資格試験）のACTIVE（進行中）目標に限定する（D-04改訂）。

    候補一覧（`publish_local_service.list_publish_targets`）はこの条件で既に絞り込んで
    いるが、`POST /publish/targets/publish`を直接呼ばれた場合にも同じ制約を適用するための
    境界検証（CLAUDE.mdコミット前チェック「セキュリティチェック」）。
    """

    def __init__(self, goal_id: int) -> None:
        self.goal_id = goal_id
        super().__init__(f"Goal(id={goal_id}) is not eligible for publishing")
