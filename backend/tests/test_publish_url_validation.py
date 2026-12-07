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

    def test_nat64_address_embedding_a_public_ipv4_is_not_internal(self):
        """単位8・2026-12-07実機で発生：DNS64/NAT64環境（IPv6専用ネットワーク）から
        `*.onrender.com`（Render、公開IPv4）へ接続しようとすると、RFC 6052のWell-Known
        Prefix（`64:ff9b::/96`）を使ったIPv4埋め込みIPv6アドレスが解決結果に含まれる。
        このIPv6表現自体は`ipaddress`で`is_reserved=True`になる
        （`987:f0a2:...`のケースと同じ分類）が、埋め込まれたIPv4（公開アドレス）を
        取り出して判定すれば内部アドレス扱いにならないこと。"""
        address = "64:ff9b::d818:3912"  # 末尾32bit = 216.24.57.18（公開、Renderの実アドレス）
        ip = ipaddress.ip_address(address)
        assert ip.is_reserved is True
        assert _is_internal_address(address) is False

    def test_nat64_address_embedding_a_private_ipv4_is_still_internal(self):
        """RFC 6052 §3.1はWell-Known Prefixが非グローバルなIPv4アドレスを表現しては
        ならないと定めているが、この前提を無条件に信頼せず、埋め込みアドレスが実際に
        プライベートであれば引き続き拒否すること（多層防御）。"""
        address = "64:ff9b::7f00:1"  # 末尾32bit = 127.0.0.1（ループバック）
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

    def test_accepts_render_style_dns64_resolution(self, monkeypatch):
        """単位8・2026-12-07実機で発生した構成を再現する：DNS64環境では、同じホスト名の
        解決結果にNAT64合成アドレス（IPv6）と素のIPv4アドレスが混在して返る
        （`nslookup`実機確認、`michinari.onrender.com`→`64:ff9b::d818:3912`等と
        `216.24.57.18`等）。これらはいずれも同じ公開アドレスを指しており、拒否されない
        こと。"""
        monkeypatch.setattr(
            publish_url_validation.socket,
            "getaddrinfo",
            lambda *a, **k: [
                (10, 1, 6, "", ("64:ff9b::d818:3912", 0, 0, 0)),
                (10, 1, 6, "", ("64:ff9b::d818:3910", 0, 0, 0)),
                (2, 1, 6, "", ("216.24.57.18", 0)),
                (2, 1, 6, "", ("216.24.57.16", 0)),
            ],
        )
        validate_server_url("https://michinari.onrender.com")  # 例外が出ないこと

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
