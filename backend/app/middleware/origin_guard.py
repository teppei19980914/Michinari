"""状態変更リクエストのOrigin検証（開発Todo_Web公開_v1.0.md 10章項目10、単位6のCRITICAL対応）。

ローカルAPI（`backend/`）は単一利用者前提で認証・CORS検証を持たない設計である
（`06_API設計.md`6.4）。Web公開機能の単位4レビューで、これに`BIND_HOST="0.0.0.0"`
（当時）が重なると、悪意あるWebページがブラウザ経由でこのAPIへ状態変更リクエストを
送れてしまう（いわゆる「ローカルサーバへのCSRF」）ことが判明した（auth-reviewer・
injection-reviewerレビュー2026-11-29、CRITICAL／MEDIUM〜HIGH）。

対策は2段構成：
1. `BIND_HOST`をループバックへ限定（`app/constants/desktop.py`）— LAN上の他端末からの
   直接到達そのものを断つ。
2. 本モジュール — 同一PC上の悪意あるWebページがループバック自身へ到達するケース
   （1.だけでは防げない）を防ぐ。ブラウザは状態変更メソッド（POST/PUT/PATCH/DELETE）に
   `Origin`ヘッダを必ず付与し、これはページ自身のJavaScriptからは書き換えられない
   （Fetch標準のforbidden request-header）。このアプリはループバック上でのみ動作する
   前提のため、`Origin`ヘッダが付いているにもかかわらずそのホスト名がループバックでない
   リクエストは拒否する。

`Origin`ヘッダが無いリクエスト（curl等の非ブラウザクライアント、pytestの`TestClient`、
GET等の安全なメソッド）は対象外とする。ブラウザ経由の悪用は状態変更メソッド＋`Origin`
ヘッダ付きという条件を必ず満たすため、ここで防げる脅威の範囲に含まれる。
"""

from __future__ import annotations

from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette import status

#: 状態変更を伴うHTTPメソッド（この集合以外、GET/HEAD/OPTIONSは対象外）。
_UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})

#: ループバックとして許可するホスト名（ポート・スキームは問わない。開発時はVite開発
#: サーバー〈既定で`localhost`、`frontend/vite.config.ts`〉から、配布パッケージでは
#: アプリ自身〈`127.0.0.1`〉からのリクエストになる）。
_ALLOWED_ORIGIN_HOSTNAMES = frozenset({"127.0.0.1", "localhost", "::1"})


def _is_allowed_origin(origin: str) -> bool:
    """`Origin`ヘッダの値がループバックを指しているかを判定する。

    不正な形式（閉じ括弧の無いIPv6ブラケット表記等）は`urlsplit`が`ValueError`を送出する。
    ここで捕捉せず伝播させると、ミドルウェアが意図した403ではなくFastAPI既定の500エラー
    経路に落ちてしまう（単位6、injection-reviewerレビュー2026-12-01、MEDIUM）。不正な形式は
    ループバックと確認できないため、安全側（拒否）に倒す。
    """
    try:
        return urlsplit(origin).hostname in _ALLOWED_ORIGIN_HOSTNAMES
    except ValueError:
        return False


def register_origin_guard_middleware(app: FastAPI) -> None:
    """main.pyのcreate_appから呼び出す（他ミドルウェア登録関数と対になる）。

    `register_request_context_middleware`より先に呼ぶこと。Starletteのミドルウェアは
    後から登録した方が外側（リクエストを先に受ける側）になるため、先に登録しておくことで
    拒否されたリクエストもアクセスログ・相関IDの対象に残る。
    """

    @app.middleware("http")
    async def guard_origin(request: Request, call_next):
        origin = request.headers.get("origin")
        if request.method in _UNSAFE_METHODS and origin is not None:
            if not _is_allowed_origin(origin):
                return JSONResponse(
                    status_code=status.HTTP_403_FORBIDDEN,
                    content={
                        "error": {
                            "code": "ORIGIN_NOT_ALLOWED",
                            "message": "Requests from this origin are not allowed",
                            "details": [],
                        }
                    },
                )
        return await call_next(request)
