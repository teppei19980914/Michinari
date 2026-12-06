"""配置先パスの定数（開発Todo_Web公開_v1.0 単位7、D-30）。

`app/main.py`（配信元として参照）と`scripts/build_viewer.py`（ビルド出力の配置先として
参照）の両方から使う。`app/main.py`から直接importすると、スクリプト実行のたびに
アプリ全体（`create_app()`・全ルーター）が初期化されてしまうため、依存の軽いこのモジュールへ
切り出した（test-coverage-reviewerレビュー2026-12-03：配信先とビルド出力先が別々に
ハードコードされていた点の是正、CLAUDE.md DRYの原則）。
"""

from pathlib import Path

#: 公開ビューアのビルド済み静的ファイルの既定の配置先（`scripts/build_viewer.py`が
#: `publish_viewer/dist/`の内容をここへコピーする）。backendとは異なりPyInstaller配布
#: （`sys.frozen`）の概念が無いため、常にこの1箇所を見る。
VIEWER_DIST_DIR = Path(__file__).resolve().parents[2] / "static_viewer"

#: ヘルスチェック用パス（`app/api/health.py`がルート定義に、`app/middleware/
#: security_headers.py`がCSP判定〈`_API_EXACT_PATHS`〉に、それぞれ使う。単位8・D-31。
#: 片方だけ変更して他方が追従しない事故を防ぐため定数化、dry-reviewerレビュー2026-12-06）。
HEALTH_PATH = "/health"
HEALTHZ_PATH = "/healthz"
