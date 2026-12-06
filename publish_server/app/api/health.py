"""ヘルスチェック（`GET /health`・`GET /healthz`）。いずれも認証不要。

`GET /health`はDBへ`SELECT 1`する（付録A「デプロイ手順」6、デプロイ後の動作確認用）。
`GET /healthz`はDBに一切アクセスしない固定レスポンスで、Renderのヘルスチェック・
起動維持cronの宛先専用（開発Todo_Web公開_v1.0.md 単位8・D-31）。`/health`をこれらの
宛先に使うと、アクセスのたびにNeonのコンピュートが起動し、scale to zero（アイドル時
自動停止）が働かなくなり無料枠を使い切る。
"""

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.constants.paths import HEALTH_PATH, HEALTHZ_PATH

router = APIRouter(tags=["health"])


@router.get(HEALTH_PATH)
def health(db: Session = Depends(get_db)) -> JSONResponse:
    try:
        db.execute(text("SELECT 1"))
    except OperationalError:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "error", "database": "unreachable"},
        )
    return JSONResponse(content={"status": "ok", "database": "ok"})


@router.get(HEALTHZ_PATH)
def healthz() -> JSONResponse:
    return JSONResponse(content={"status": "ok"})
