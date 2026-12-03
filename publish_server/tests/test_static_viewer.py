"""公開ビューアの同一オリジン静的配信（開発Todo_Web公開_v1.0 単位7、D-30）のテスト。

`backend/tests/test_static_frontend.py`と同じ観点（API/healthルートの優先、クライアント側
ルートへのフォールバック、index.htmlのno-cache化）を、別実装の`_SpaStaticFiles`に対して
確認する。
"""

from fastapi.testclient import TestClient

from app import main as app_main
from app.constants.paths import VIEWER_DIST_DIR


def test_resolve_viewer_dist_dir_returns_the_shared_constant():
    """配信先は`app.constants.paths.VIEWER_DIST_DIR`（`scripts/build_viewer.py`の
    ビルド出力先と共通の定数）をそのまま返すこと。他のテストは全てこの関数を
    monkeypatchで上書きするため、実体の戻り値自体を検証するテストが無かった
    （単位7、test-coverage-reviewerレビュー2026-12-03：配信先とビルド出力先が別々に
    ハードコードされていた場合のズレを、どのテストも検知できなかった点の是正）。"""
    assert app_main.resolve_viewer_dist_dir() == VIEWER_DIST_DIR
    assert VIEWER_DIST_DIR.name == "static_viewer"


def _make_app_with_dist(monkeypatch, dist_dir, *, index_body="<html>michinari viewer</html>"):
    dist_dir.mkdir()
    (dist_dir / "index.html").write_text(index_body, encoding="utf-8")
    monkeypatch.setattr(app_main, "resolve_viewer_dist_dir", lambda: dist_dir)
    return app_main.create_app()


def _client(app):
    return TestClient(app, base_url="https://testserver")


def test_serves_index_html_at_root_when_dist_exists(tmp_path, monkeypatch):
    app = _make_app_with_dist(monkeypatch, tmp_path / "dist")

    with _client(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert "michinari viewer" in response.text


def test_falls_back_to_index_html_for_client_side_routes(tmp_path, monkeypatch):
    """React Routerのクライアント側ルート（例: /goals/1）は実ファイルが存在しないため、
    index.htmlへフォールバックしてフロント側のルーティングに委ねる。"""
    app = _make_app_with_dist(monkeypatch, tmp_path / "dist")

    with _client(app) as client:
        response = client.get("/goals/1")

    assert response.status_code == 200
    assert "michinari viewer" in response.text


def test_health_endpoint_takes_priority_over_static_mount(tmp_path, monkeypatch):
    app = _make_app_with_dist(monkeypatch, tmp_path / "dist")

    with _client(app) as client:
        response = client.get("/health")

    assert response.json() == {"status": "ok", "database": "ok"}


def test_api_routes_take_priority_over_static_mount(tmp_path, monkeypatch):
    app = _make_app_with_dist(monkeypatch, tmp_path / "dist")

    with _client(app) as client:
        response = client.post("/api/v1/auth/login", json={})

    # 静的配信（SPAフォールバックは200でindex.htmlを返す）ではなく、APIルーターが処理した
    # ことが分かればよい（入力検証エラーでも404〈未一致パス〉にはならないことを確認する）。
    assert response.status_code != 404
    assert response.headers["content-type"].startswith("application/json")


def test_does_not_mount_static_when_dist_dir_absent(tmp_path, monkeypatch):
    """ビューア未ビルドの環境（単位3の別オリジン構成、またはビルド前の開発環境）では
    静的配信をマウントせず、APIのみのサービスとして動作する。"""
    monkeypatch.setattr(app_main, "resolve_viewer_dist_dir", lambda: tmp_path / "missing")

    app = app_main.create_app()

    with _client(app) as client:
        response = client.get("/")

    assert response.status_code == 404


def test_index_html_has_no_cache_header_on_spa_fallback(tmp_path, monkeypatch):
    app = _make_app_with_dist(monkeypatch, tmp_path / "dist")

    with _client(app) as client:
        response = client.get("/goals/1")

    assert response.headers["cache-control"] == "no-cache"


def test_hashed_asset_does_not_get_no_cache_header(tmp_path, monkeypatch):
    dist_dir = tmp_path / "dist"
    app = _make_app_with_dist(monkeypatch, dist_dir)
    (dist_dir / "assets").mkdir()
    (dist_dir / "assets" / "index-abc123.js").write_text("console.log('x')", encoding="utf-8")

    with _client(app) as client:
        response = client.get("/assets/index-abc123.js")

    assert response.headers.get("cache-control") != "no-cache"


def test_reraises_non_404_errors_without_falling_back_to_index_html(tmp_path, monkeypatch):
    app = _make_app_with_dist(monkeypatch, tmp_path / "dist")

    with _client(app) as client:
        response = client.put("/some-static-path")

    assert response.status_code == 405


def test_viewer_response_has_relaxed_csp(tmp_path, monkeypatch):
    """単位7のCSP分離（`app/middleware/security_headers.py`）：公開ビューアのパスには
    `default-src 'self'`系のCSPが適用され、APIの`default-src 'none'`とは異なること。"""
    app = _make_app_with_dist(monkeypatch, tmp_path / "dist")

    with _client(app) as client:
        response = client.get("/")

    csp = response.headers["Content-Security-Policy"]
    assert "default-src 'self'" in csp
    assert "script-src 'self'" in csp


def test_viewer_response_still_has_common_security_headers(tmp_path, monkeypatch):
    """CSP以外の共通ヘッダ（`nosniff`等）は、同一オリジン配信になった後も静的配信の
    レスポンスへ引き続き付与されること（xss-reviewerレビュー2026-12-03で指摘された
    回帰防止テスト、MIMEスニッフィング対策）。"""
    app = _make_app_with_dist(monkeypatch, tmp_path / "dist")

    with _client(app) as client:
        response = client.get("/")

    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
