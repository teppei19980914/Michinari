"""publish_url_validation のテスト（開発Todo_Web公開_v1.0 単位6、injection-reviewerレビュー
2026-12-01のCRITICAL・HIGH対応）。接続フロー経由の確認（正常系・既存の統合テスト）は
`tests/test_publish_local_service.py`・`tests/test_settings_service.py`に委ね、本ファイルは
この関数自体の境界値・例外経路を直接確認する。
"""

import socket

import pytest

from app.services import publish_url_validation
from app.services.exceptions import ValidationError
from app.services.publish_url_validation import _is_internal_address, validate_server_url


class TestIsInternalAddress:
    def test_private_ipv4_is_internal(self):
        assert _is_internal_address("10.0.0.5") is True

    def test_public_ipv4_is_not_internal(self):
        assert _is_internal_address("93.184.216.34") is False

    def test_ipv6_zone_id_suffix_is_stripped_before_parsing(self):
        """`fe80::1%eth0`のようなゾーンID付き表記でも、`ipaddress`が解釈できる形に
        正規化してからlink-local判定すること。"""
        assert _is_internal_address("fe80::1%eth0") is True

    def test_unparseable_address_is_treated_as_internal(self):
        """`ipaddress`が解釈できない形式は安全側（内部アドレス扱い＝拒否）に倒すこと。"""
        assert _is_internal_address("not-an-ip-address") is True


class TestValidateServerUrl:
    def test_resolves_hostname_and_accepts_public_address(self, monkeypatch):
        monkeypatch.setattr(
            publish_url_validation.socket,
            "getaddrinfo",
            lambda *a, **k: [(2, 1, 6, "", ("93.184.216.34", 0))],
        )
        validate_server_url("http://example.test")  # 例外が出ないこと

    def test_rejects_hostname_resolving_to_an_internal_address(self, monkeypatch):
        monkeypatch.setattr(
            publish_url_validation.socket,
            "getaddrinfo",
            lambda *a, **k: [(2, 1, 6, "", ("127.0.0.1", 0))],
        )
        with pytest.raises(ValidationError):
            validate_server_url("http://attacker-controlled.example")

    def test_rejects_unresolvable_hostname(self, monkeypatch):
        def _raise_gaierror(*_args, **_kwargs):
            raise socket.gaierror("Name or service not known")

        monkeypatch.setattr(publish_url_validation.socket, "getaddrinfo", _raise_gaierror)

        with pytest.raises(ValidationError):
            validate_server_url("http://does-not-resolve.invalid")

    def test_rejects_trailing_dot_localhost(self):
        with pytest.raises(ValidationError):
            validate_server_url("http://localhost.")

    def test_rejects_non_http_scheme(self):
        with pytest.raises(ValidationError):
            validate_server_url("ftp://example.test")

    def test_rejects_missing_hostname(self):
        with pytest.raises(ValidationError):
            validate_server_url("https:///path")
