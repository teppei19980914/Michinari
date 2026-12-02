"""publish_server アプリケーション起動（開発Todo_Web公開_v1.0 単位1・単位7）。

backendの`app/main.py`とは別プロセス・別デプロイ単位（D-12・D-23）。ベースパスは
データ構造編6.1に揃えて`/api/v1`を使うが、ルーター自体は独立実装である（D-24）。

単位7で、公開ビューア（`publish_viewer/`）の静的ファイルをpublish_server自身が
同一オリジンで配信できるようにした（D-30）。独自ドメインを持たない利用者は、
publish_serverの1サービスだけで完結させられる（SameSite=Strictセッションcookieが
別オリジン間では機能しない制約の根本解決、`*.onrender.com`等のPSL登録ドメインでは
サブドメイン間でもCookieが共有されないため、単位3時点の「別オリジンの静的サイトとして
分離デプロイする」構成だけでは独自ドメイン保有者しか使えなかった）。別オリジンでの
分離デプロイ（単位3の構成）も、独自ドメインを持つ利用者向けの選択肢として引き続き
サポートする（`PUBLISH_CORS_ALLOWED_ORIGINS`が設定されていればCORSを有効化する、
下記参照）。
"""

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.responses import Response
from starlette.types import Scope

from app.api.auth import router as auth_router
from app.api.errors import register_exception_handlers
from app.api.health import router as health_router
from app.api.publish import router as publish_router
from app.api.quiz_answer import router as quiz_answer_router
from app.api.today import router as today_router
from app.api.view import router as view_router
from app.config import get_settings
from app.constants.security import CSRF_HEADER_NAME
from app.middleware.body_size_limit import compute_max_body_size
from app.middleware.security_headers import register_security_headers_middleware

API_V1_PREFIX = "/api/v1"

#: 公開ビューアのビルド済み静的ファイルの既定の配置先（`scripts/build_viewer.py`が
#: `publish_viewer/dist/`の内容をここへコピーする）。backendとは異なりPyInstaller配布
#: （`sys.frozen`）の概念が無いため、常にこの1箇所を見る。
_DEFAULT_VIEWER_DIST_DIR = Path(__file__).resolve().parents[1] / "static_viewer"


def resolve_viewer_dist_dir() -> Path:
    """公開ビューアのビルド済み静的ファイルの配置先を解決する。

    存在しなければ`create_app`側でマウントをスキップし、APIのみのサービスとして動作する
    （ビューアを別オリジンで分離デプロイする単位3の構成、またはビルド前の開発環境向け）。
    """
    return _DEFAULT_VIEWER_DIST_DIR


class _SpaStaticFiles(StaticFiles):
    """未一致パスを index.html へフォールバックする静的ファイル配信。

    `backend/app/main.py`の同名クラスと同じ実装（React Routerのクライアント側ルーティング・
    `index.html`のno-cache化）。別デプロイ単位のため`backend/app/*`からimportせず複製する
    （D-12・D-23、CODING_RULES.md「置き場所ルール」）。
    """

    async def get_response(self, path: str, scope: Scope) -> Response:
        is_index = path in (".", "", "index.html")
        try:
            response = await super().get_response(path, scope)
        except HTTPException as exc:
            if exc.status_code != 404:
                raise
            response = await super().get_response("index.html", scope)
            is_index = True
        if is_index:
            response.headers["cache-control"] = "no-cache"
        return response


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level)

    #: D-20・STRIDE「巨大ペイロード送信によるリソース枯渇」対策。FastAPI/Starlette一次サポート
    #: の仕組み（`app/middleware/body_size_limit.py`参照）を使う。
    app = FastAPI(title="Michinari Publish Server", max_body_size=compute_max_body_size())

    register_security_headers_middleware(app)

    allowed_origins = [
        origin.strip() for origin in settings.cors_allowed_origins.split(",") if origin.strip()
    ]
    if allowed_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=allowed_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "DELETE"],
            allow_headers=["Content-Type", "Authorization", CSRF_HEADER_NAME],
        )

    register_exception_handlers(app)

    app.include_router(health_router)
    app.include_router(auth_router, prefix=API_V1_PREFIX)
    app.include_router(publish_router, prefix=API_V1_PREFIX)
    app.include_router(view_router, prefix=API_V1_PREFIX)
    app.include_router(quiz_answer_router, prefix=API_V1_PREFIX)
    app.include_router(today_router, prefix=API_V1_PREFIX)

    # 公開ビューアの同一オリジン配信（単位7、D-30）。API/healthルートを登録した後に
    # マウントすることで、それらのパスが静的配信より優先して解決される
    # （backend/app/main.pyの同パターンと同じ理由）。
    viewer_dist_dir = resolve_viewer_dist_dir()
    if viewer_dist_dir.is_dir():
        app.mount(
            "/", _SpaStaticFiles(directory=str(viewer_dist_dir), html=True), name="viewer"
        )

    return app


app = create_app()
