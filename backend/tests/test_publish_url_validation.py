"""publish_url_validation のテスト（開発Todo_Web公開_v1.0 単位6、injection-reviewerレビュー
2026-12-01のCRITICAL・HIGH対応）。接続フロー経由の確認（正常系・既存の統合テスト）は
`tests/test_publish_local_service.py`・`tests/test_settings_service.py`に委ね、本ファイルは
この関数自体の境界値・例外経路を直接確認する。
"""

import ipaddress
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

    def test_ipv6_zone_id_suffix_is_handled(self):
        """`fe80::1%eth0`のようなゾーンID付き表記（Python 3.9以降`ipaddress`がネイティブに
        解釈できる）でも、正しくlink-localと判定されること。"""
        assert _is_internal_address("fe80::1%eth0") is True

    def test_unparseable_address_is_treated_as_internal(self):
        """`ipaddress`が解釈できない形式は安全側（内部アドレス扱い＝拒否）に倒すこと。"""
        assert _is_internal_address("not-an-ip-address") is True

    def test_reserved_only_address_is_internal(self):
        """`is_private`等の他の判定が全てFalseでも`is_reserved`だけで内部アドレス扱いに
        なること（単位6、test-coverage-reviewerレビュー2026-12-02：`is_reserved`項が
        既存のテストでは他の判定条件に隠れて一度も単独の決定要因になっていなかった）。
        実機で確認済み：このIPv6アドレスは`is_reserved=True`でそれ以外の判定は全てFalse。"""
        address = "987:f0a2:3986:e0d8:59ce:c233:ade5:5e0f"
        ip = ipaddress.ip_address(address)
        assert ip.is_reserved is True
        assert not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast)
        assert _is_internal_address(address) is True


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

    def test_rejects_when_any_of_several_resolved_addresses_is_internal(self, monkeypatch):
        """DNSラウンドロビン等で複数アドレスが返る場合、1件でも内部アドレスなら拒否する
        こと（単位6、test-coverage-reviewerレビュー2026-12-02：`any()`の分岐が単一要素の
        モックでしか検証されておらず、複数件返るケースが未検証だった）。"""
        monkeypatch.setattr(
            publish_url_validation.socket,
            "getaddrinfo",
            lambda *a, **k: [
                (2, 1, 6, "", ("93.184.216.34", 0)),
                (2, 1, 6, "", ("127.0.0.1", 0)),
            ],
        )
        with pytest.raises(ValidationError):
            validate_server_url("http://partially-internal.example")

    def test_accepts_when_all_of_several_resolved_addresses_are_public(self, monkeypatch):
        monkeypatch.setattr(
            publish_url_validation.socket,
            "getaddrinfo",
            lambda *a, **k: [
                (2, 1, 6, "", ("93.184.216.34", 0)),
                (2, 1, 6, "", ("8.8.8.8", 0)),
            ],
        )
        validate_server_url("http://multiple-public.example")  # 例外が出ないこと

    def test_resolves_the_hostname_from_the_url_not_a_different_value(self, monkeypatch):
        """`socket.getaddrinfo`へ渡すホスト名が、URLから実際に取り出した値であること
        （単位6、test-coverage-reviewerレビュー2026-12-02：引数を検査しないモックだけでは
        誤ったホスト名を渡すバグを検知できない）。"""
        received_hostnames = []

        def _fake_getaddrinfo(hostname, *_args, **_kwargs):
            received_hostnames.append(hostname)
            return [(2, 1, 6, "", ("93.184.216.34", 0))]

        monkeypatch.setattr(publish_url_validation.socket, "getaddrinfo", _fake_getaddrinfo)
        validate_server_url("http://publish.example.test:8200/path")

        assert received_hostnames == ["publish.example.test"]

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
