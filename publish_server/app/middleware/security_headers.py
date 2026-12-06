"""セキュリティヘッダ・CSPミドルウェア（D-18、単位7でCSPをパス別に分離）。

APIレスポンス（`/api/*`・`/health`）は、ブラウザに解釈させる必要のあるコンテンツが
無いため、引き続き`default-src 'none'`の厳格なCSPを適用する。単位7で公開ビューアの
静的ファイルを同一オリジンで配信できるようにした（D-30、`app/main.py`参照）ため、
それ以外のパス（公開ビューアのHTML/JS/CSS）には、自オリジンのスクリプト・スタイル・
API通信のみを許可するCSPを適用する（公開ビューアは生HTML挿入系APIを使用せずReactの
自動エスケープのみに依存する設計、xss-reviewerレビュー2026-12-01で確認済みだが、CSPは
将来の依存ライブラリの脆弱性等に備えた多層防御として維持する）。別オリジンで分離デプロイ
する場合（単位3の構成、独自ドメインを持つ利用者向け）は、ホスティング側で別途セキュリティ
ヘッダを設定する必要がある（`docs/INFRASTRUCTURE.md`参照、本モジュールはpublish_server
自身が返すレスポンスにのみ適用される）。
"""

from fastapi import FastAPI, Request
from starlette.responses import Response

from app.constants.paths import HEALTH_PATH, HEALTHZ_PATH

#: APIレスポンスへ適用する厳格なCSP（単位1時点から変更なし）。
_API_CSP = "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
#: 公開ビューア（同一オリジン配信、単位7・D-30）へ適用するCSP。自オリジンのスクリプト・
#: スタイル・画像・API通信（`connect-src`、同一オリジンのため相対パスで足りる）のみ許可する。
_VIEWER_CSP = (
    "default-src 'self'; connect-src 'self'; img-src 'self'; style-src 'self'; "
    "script-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
)

_COMMON_HEADERS: dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    # TLS終端は前段（Render等、付録A参照）が行う前提だが、HTTPS経由で届いたレスポンスに対しては
    # ブラウザ側でHSTSを有効化してよい（HTTP応答時はブラウザがこのヘッダを無視するため無害）。
    "Strict-Transport-Security": "max-age=63072000; includeSubDomains",
}

#: この接頭辞・完全一致パスはAPIとして扱う（厳格なCSPを適用する）。それ以外は公開ビューア
#: （静的配信）として扱う。`app/main.py`のルーター登録・マウント構成と対応させること。
_API_PATH_PREFIXES = ("/api/",)
_API_EXACT_PATHS = frozenset({HEALTH_PATH, HEALTHZ_PATH})


def _is_api_path(path: str) -> bool:
    return path in _API_EXACT_PATHS or path.startswith(_API_PATH_PREFIXES)


def register_security_headers_middleware(app: FastAPI) -> None:
    @app.middleware("http")
    async def add_security_headers(request: Request, call_next) -> Response:
        response = await call_next(request)
        for name, value in _COMMON_HEADERS.items():
            response.headers[name] = value
        csp = _API_CSP if _is_api_path(request.url.path) else _VIEWER_CSP
        response.headers["Content-Security-Policy"] = csp
        return response
