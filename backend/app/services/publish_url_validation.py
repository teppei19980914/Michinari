"""Web公開サーバーの接続先URL検証（SSRF対策、開発Todo_Web公開_v1.0 単位4・単位6）。

`publish_local_service.py`（接続時）と`settings_service.py`（`PATCH /settings`での
単独更新時）の両方から呼ばれる。両モジュールが互いをimportし合う関係にあるため
（`publish_local_service`が`settings_service`をimportする）、検証ロジックはどちらにも
属さない本モジュールへ切り出した。単位4時点では`settings_service._update_publish_connection`
がこの検証を一切呼んでおらず、`PATCH /settings`経由で`server_url`だけを単独更新すれば
検証を完全にバイパスできた（単位6、injection-reviewerレビュー2026-12-01、CRITICAL）。

ホスト名がIPリテラルでない場合、単位4時点の実装は`ipaddress.ip_address()`が
`ValueError`になった時点で無条件に検証OKとしていた。実際にDNSへ問い合わせて解決後の
全アドレスを検査する方式へ変更した（単位6、同レビューで指摘されたHIGH：
`127.0.0.1.nip.io`のような、ループバック等の内部アドレスへ解決する公開ドメイン名で
検証を迂回できた）。

**既知の制約（意図的に対応しない）**: この検証は接続時・設定更新時にのみ行い、以後の
公開・同期・取込等の送信ごとには再検証しない。保存後にDNSの指す先を変える古典的な
DNSリバインディング（検証時は安全なIP、送信時だけ内部IPに切り替える攻撃）は防げない。
送信ごとに検証すると、既存の自動テストが使う解決不能なテスト用ホスト名
（`*.example.test`、RFC 2606）とDNS解決が噛み合わず、オフラインでの動作も妨げるため
採用しなかった（単位4の`_load_connection`はこの検証を呼ばない）。
"""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

from app.services.exceptions import ValidationError

_ALLOWED_URL_SCHEMES = frozenset({"http", "https"})
#: ローカルホスト相当の名前（末尾ドット付きFQDN表記は`hostname.rstrip(".")`で吸収する）。
_BLOCKED_HOSTNAMES = frozenset({"localhost"})


def _is_internal_address(ip_str: str) -> bool:
    """IPアドレス文字列を解析し、内部アドレス（SSRF対策上拒否すべき範囲）かを判定する。

    `ipaddress.ip_address()`はIPv6のゾーンID付き表記（`fe80::1%eth0`等）もPython 3.9以降
    ネイティブに解釈できる（本プロジェクトは3.12+が前提、`pyproject.toml`）ため、手動で
    `%`以降を取り除く処理は不要（単位6、test-coverage-reviewerレビュー2026-12-02：以前の
    実装にあった手動split処理は、実際の`socket.getaddrinfo`の戻り値〈`info[4][0]`〉には
    ゾーンIDが含まれないため到達不能で、かつ`ipaddress`側の対応と重複していた）。

    解決結果が`ipaddress`で解釈できない形式だった場合は、安全側（内部アドレス扱い＝拒否）
    に倒す。
    """
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    )


def validate_server_url(server_url: str) -> None:
    """接続先URLを検証する（SSRF対策）。

    この関数が受け付けたURLへ、ローカルの実データを添えて外部へPOSTする
    （`publish_client_service`）ため、ループバック・プライベート・リンクローカル等の
    内部アドレスは拒否し、意図しない内部サービスへの到達（SSRF）を防ぐ。ホスト名がIPリテラル
    でない場合もDNS解決した全アドレスを同じ基準で検査する（上記モジュールdocstring参照）。
    """
    parsed = urlparse(server_url)
    if parsed.scheme not in _ALLOWED_URL_SCHEMES:
        raise ValidationError("Publish server URL must use http or https")
    hostname = parsed.hostname
    if not hostname:
        raise ValidationError("Publish server URL must include a hostname")
    if hostname.lower().rstrip(".") in _BLOCKED_HOSTNAMES:
        raise ValidationError("Publish server URL must not point to a local address")
    try:
        resolved = socket.getaddrinfo(hostname, None)
    except socket.gaierror as error:
        raise ValidationError("Publish server URL hostname could not be resolved") from error
    if any(_is_internal_address(info[4][0]) for info in resolved):
        raise ValidationError("Publish server URL must not point to a private or internal address")
