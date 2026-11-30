"""公開APIトークンの保管（開発Todo_Web公開_v1.0 単位4、D-19）。

Windows DPAPI（`CryptProtectData`/`CryptUnprotectData`、`crypt32.dll`）をctypesで直接呼ぶ。
`keyring`+`pywin32`は使わない（新規サードパーティ依存・PyInstaller同梱時の既知の
`NoKeyringError`報告を避けるため）。署名・鍵管理をOS（ログオン資格情報）に委ねるため、
このアプリ自身は暗号鍵を持たない。

一次ソース（公式）で確認済み：
- 関数シグネチャ・DATA_BLOB構造体: https://learn.microsoft.com/en-us/windows/win32/api/dpapi/
- `CRYPTPROTECT_UI_FORBIDDEN`の値（0x1）: Windows 10 SDKヘッダ
  `Windows Kits/10/Include/10.0.26100.0/um/dpapi.h`（Microsoft Learn記載のフラグ名と一致）。
- このマシンでラウンドトリップの実機検証済み（2026-11-29、単位4着手前）。

`CRYPTPROTECT_LOCAL_MACHINE`は使わない（ユーザー単位の暗号化。同じWindowsログオン
資格情報を持つ利用者のみ復号できる。CryptProtectDataの既定挙動）。
"""

import ctypes
import ctypes.wintypes as wintypes
import logging

from app.config import DEFAULT_DATA_DIR

_logger = logging.getLogger(__name__)

_CRYPTPROTECT_UI_FORBIDDEN = 0x1
_TOKEN_FILE_NAME = "publish_token.bin"


class _DataBlob(ctypes.Structure):
    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_byte)),
    ]


def _token_file_path():
    return DEFAULT_DATA_DIR / _TOKEN_FILE_NAME


def _to_blob(data: bytes) -> tuple[_DataBlob, ctypes.Array]:
    # bufの参照をCPythonのGCに回収させない（blob.pbDataはbufの内部バッファを指すだけで
    # 所有権を持たないため、呼び出し元がbufを生存させている間だけblobは有効）。
    buf = ctypes.create_string_buffer(data, len(data))
    return _DataBlob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_byte))), buf


def _crypt_protect(data: bytes) -> bytes:
    blob_in, _keep_alive = _to_blob(data)
    blob_out = _DataBlob()
    ok = ctypes.windll.crypt32.CryptProtectData(
        ctypes.byref(blob_in),
        None,
        None,
        None,
        None,
        _CRYPTPROTECT_UI_FORBIDDEN,
        ctypes.byref(blob_out),
    )
    if not ok:  # pragma: no cover (OS側の暗号化失敗はテストで意図的に再現できない異常系)
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(blob_out.pbData)


def _crypt_unprotect(data: bytes) -> bytes:
    blob_in, _keep_alive = _to_blob(data)
    blob_out = _DataBlob()
    ok = ctypes.windll.crypt32.CryptUnprotectData(
        ctypes.byref(blob_in),
        None,
        None,
        None,
        None,
        _CRYPTPROTECT_UI_FORBIDDEN,
        ctypes.byref(blob_out),
    )
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(blob_out.pbData)


def save_token(token: str) -> None:
    """トークンをDPAPIで暗号化してファイルへ保存する。既存ファイルは上書きする。"""
    DEFAULT_DATA_DIR.mkdir(parents=True, exist_ok=True)
    encrypted = _crypt_protect(token.encode("utf-8"))
    _token_file_path().write_bytes(encrypted)


def load_token() -> str | None:
    """保存済みトークンを復号して返す。

    未保存・復号失敗（破損・別ユーザー作成等）は例外を出さずNoneを返す
    （接続状態の判定は呼び出し側が「未接続」として扱う）。
    """
    path = _token_file_path()
    if not path.exists():
        return None
    try:
        encrypted = path.read_bytes()
        return _crypt_unprotect(encrypted).decode("utf-8")
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        _logger.warning("公開APIトークンの復号に失敗しました（type=%s）", type(exc).__name__)
        return None


def clear_token() -> None:
    """保存済みトークンを削除する（切断時）。ファイルが無い場合も例外にしない。"""
    _token_file_path().unlink(missing_ok=True)
