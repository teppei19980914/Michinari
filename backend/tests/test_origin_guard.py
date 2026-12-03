"""origin_guard ミドルウェアのテスト（開発Todo_Web公開_v1.0.md 10章項目10、単位6）。

`client`フィクスチャ（conftest.py）経由で実際にアプリへリクエストを送る。ミドルウェアは
ルーティングより前段で動くため、実在しないパスへのリクエストでも検証できる。ただし
未一致パスは最終的にSPA静的配信（`_SpaStaticFiles`、main.py）へ落ち、メソッドにより
200（GET、index.htmlへのフォールバック）や405（POST等、静的配信はGET/HEADのみ対応）を
返す。拒否されていないことの確認は「403ではない」ことで判定し、具体的な成功コードには
依存しない（静的配信側の実装詳細と結合させないため）。
"""

from app.middleware.origin_guard import _is_allowed_origin

_NONEXISTENT_PATH = "/api/v1/__origin_guard_test__"


class TestIsAllowedOrigin:
    def test_loopback_ipv4_is_allowed(self):
        assert _is_allowed_origin("http://127.0.0.1:8100") is True

    def test_localhost_is_allowed(self):
        assert _is_allowed_origin("http://localhost:5173") is True

    def test_localhost_is_case_insensitive(self):
        assert _is_allowed_origin("http://LOCALHOST:5173") is True

    def test_ipv6_loopback_is_allowed(self):
        assert _is_allowed_origin("http://[::1]:8100") is True

    def test_external_origin_is_not_allowed(self):
        assert _is_allowed_origin("https://evil.example.com") is False

    def test_literal_null_origin_is_not_allowed(self):
        """サンドボックス化されたiframe等が送る`Origin: null`も許可しない。"""
        assert _is_allowed_origin("null") is False

    def test_malformed_ipv6_bracket_origin_is_not_allowed(self):
        """閉じ括弧の無いIPv6ブラケット表記は`urlsplit`が`ValueError`を送出する
        （単位6、injection-reviewerレビュー2026-12-01、MEDIUM）。例外を伝播させず
        安全側（拒否）に倒すこと。"""
        assert _is_allowed_origin("http://[::1") is False


class TestOriginGuardMiddleware:
    def test_post_without_origin_header_is_not_blocked(self, client):
        """非ブラウザクライアント（curl・pytestのTestClient等）はOriginヘッダを送らない。"""
        response = client.post(_NONEXISTENT_PATH)

        assert response.status_code != 403

    def test_post_from_loopback_origin_is_not_blocked(self, client):
        response = client.post(_NONEXISTENT_PATH, headers={"Origin": "http://127.0.0.1:8100"})

        assert response.status_code != 403

    def test_post_from_vite_dev_server_origin_is_not_blocked(self, client):
        response = client.post(_NONEXISTENT_PATH, headers={"Origin": "http://localhost:5173"})

        assert response.status_code != 403

    def test_post_from_external_origin_is_rejected(self, client):
        response = client.post(_NONEXISTENT_PATH, headers={"Origin": "https://evil.example.com"})

        assert response.status_code == 403
        body = response.json()
        assert body["error"]["code"] == "ORIGIN_NOT_ALLOWED"

    def test_put_from_external_origin_is_rejected(self, client):
        response = client.put(_NONEXISTENT_PATH, headers={"Origin": "https://evil.example.com"})

        assert response.status_code == 403

    def test_patch_from_external_origin_is_rejected(self, client):
        response = client.patch(_NONEXISTENT_PATH, headers={"Origin": "https://evil.example.com"})

        assert response.status_code == 403

    def test_delete_from_external_origin_is_rejected(self, client):
        response = client.delete(_NONEXISTENT_PATH, headers={"Origin": "https://evil.example.com"})

        assert response.status_code == 403

    def test_get_from_external_origin_is_not_blocked(self, client):
        """安全なメソッド（GET）は対象外（状態変更を伴わないため）。"""
        response = client.get(_NONEXISTENT_PATH, headers={"Origin": "https://evil.example.com"})

        assert response.status_code != 403

    def test_post_with_malformed_origin_header_is_rejected_not_500(self, client):
        """不正な形式のOriginでも、設計意図どおり403（FastAPI既定の500ではなく）になること。"""
        response = client.post(_NONEXISTENT_PATH, headers={"Origin": "http://[::1"})

        assert response.status_code == 403
        assert response.json()["error"]["code"] == "ORIGIN_NOT_ALLOWED"

    def test_rejected_request_still_gets_a_request_id_header(self, client):
        """拒否されたリクエストもアクセスログ・相関IDの対象に残ること（ミドルウェアの登録順）。"""
        from app.middleware.request_context import REQUEST_ID_HEADER

        response = client.post(_NONEXISTENT_PATH, headers={"Origin": "https://evil.example.com"})

        assert response.status_code == 403
        assert response.headers[REQUEST_ID_HEADER]
