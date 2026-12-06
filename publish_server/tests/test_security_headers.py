"""app/middleware/security_headers.py のテスト（D-18、単位7でCSPをパス別に分離）。"""


def test_security_headers_present_on_every_response(client):
    response = client.get("/health")

    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert "default-src 'none'" in response.headers["Content-Security-Policy"]
    assert "max-age=" in response.headers["Strict-Transport-Security"]


def test_api_v1_prefixed_path_gets_the_strict_api_csp(client):
    """`_is_api_path`の前方一致ブランチ（`/api/`接頭辞）が、`/health`の完全一致ブランチとは
    別に、確実に厳格なAPI用CSPを適用すること（単位7、test-coverage-reviewerレビュー
    2026-12-03：従来は`/health`でしか直接検証されておらず、`/api/v1/*`側は`status_code`・
    `content-type`のみの確認でCSP値自体は未検証だった）。"""
    response = client.post("/api/v1/auth/login", json={})

    assert "default-src 'none'" in response.headers["Content-Security-Policy"]


def test_healthz_gets_the_strict_api_csp(client):
    """`_API_EXACT_PATHS`に`/healthz`が入っていることを直接検証する（単位8、
    test-coverage-reviewerレビュー2026-12-06：`/health`と同様の完全一致ブランチだが、
    `_API_EXACT_PATHS`から`/healthz`が誤って外れても検知できるテストが無かった）。"""
    response = client.get("/healthz")

    assert "default-src 'none'" in response.headers["Content-Security-Policy"]
