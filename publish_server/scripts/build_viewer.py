"""公開ビューア（`publish_viewer/`）をビルドし、publish_server内の配信先
（`static_viewer/`）へ配置する（開発Todo_Web公開_v1.0 単位7、D-30）。

publish_serverのホスティング先（Render Python Native Environment）にはNode.js/npmが
無い前提のため、ビューアのビルドはこのスクリプトを使って開発者の手元（または別途Node.jsが
使えるCI環境）で行い、ビルド結果（`static_viewer/`）をリポジトリへコミットしてデプロイする
（`backend/scripts/build_package.py`がPyInstaller配布物へ`frontend/dist`を事前ビルドして
同梱するのと同じ考え方）。

公開ビューアを同一オリジン配信（既定・推奨、独自ドメイン不要）ではなく単位3の別オリジン
構成（独自ドメインを持つ利用者向け）で使う場合は、このスクリプトは不要（`publish_viewer/dist/`
を直接、別の静的ホスティングへデプロイする。`docs/INFRASTRUCTURE.md` 9章参照）。

使い方（publish_server/ をカレントディレクトリとして実行）::

    uv run python scripts/build_viewer.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import time
from pathlib import Path

_PUBLISH_SERVER_DIR = Path(__file__).resolve().parents[1]
_REPO_ROOT = _PUBLISH_SERVER_DIR.parent
_VIEWER_DIR = _REPO_ROOT / "publish_viewer"
_VIEWER_DIST_DIR = _VIEWER_DIR / "dist"
_TARGET_DIR = _PUBLISH_SERVER_DIR / "static_viewer"

#: Windowsではnpmの実行ファイル名が`npm.cmd`になる（`subprocess`はシェル解決に頼らず
#: 明示的な実行ファイル名を渡す方が、PATH解決の環境差に左右されず確実なため）。
_NPM_EXECUTABLE = "npm.cmd" if sys.platform == "win32" else "npm"

#: OneDriveがディレクトリそのものに同期用のハンドルを残し続け、中身のファイルは削除できても
#: 空になったディレクトリ自体の`rmdir`だけが`PermissionError`で失敗し続けることがある
#: （本リポジトリの既知の事象、`docs/OPERATIONS/07_デプロイ/7.4_配布パッケージのビルド.md`の
#: `uv sync`再試行と同根だが、再試行では解消しないことを実機で確認済み）。そのため
#: ディレクトリ自体は`rmtree`で消さず、**中身だけ**を消してから`copytree(dirs_exist_ok=True)`
#: で上書きする方式にする。
_RMDIR_MAX_ATTEMPTS = 5
_RMDIR_RETRY_WAIT_SECONDS = 3


def _clear_directory_contents(path: Path) -> None:
    """ディレクトリ自体は残し、直下のファイル・サブディレクトリだけを削除する。"""
    for child in path.iterdir():
        if child.is_dir():
            for attempt in range(1, _RMDIR_MAX_ATTEMPTS + 1):
                try:
                    shutil.rmtree(child)
                    break
                except PermissionError:
                    if attempt == _RMDIR_MAX_ATTEMPTS:
                        raise
                    print(
                        f"{child} の削除に失敗しました（OneDriveの同期待ちの可能性）。"
                        f"{_RMDIR_RETRY_WAIT_SECONDS}秒待って再試行します"
                        f"（{attempt}/{_RMDIR_MAX_ATTEMPTS}）"
                    )
                    time.sleep(_RMDIR_RETRY_WAIT_SECONDS)
        else:
            child.unlink()


def main() -> None:
    """同一オリジン配信（既定、独自ドメイン不要）向けにビューアをビルドする。

    `VITE_API_BASE_URL`は意図的に設定しない（既定の相対パス`/api/v1`のままにし、
    publish_server自身への同一オリジンリクエストにする。別オリジン構成で使う場合は
    このスクリプトではなく`publish_viewer/`で直接`VITE_API_BASE_URL`を指定してビルドする、
    `docs/INFRASTRUCTURE.md` 9章参照）。
    """
    subprocess.run(
        [_NPM_EXECUTABLE, "install"],
        cwd=_REPO_ROOT,
        check=True,
    )
    subprocess.run(
        [_NPM_EXECUTABLE, "run", "generate:api-types"],
        cwd=_VIEWER_DIR,
        check=True,
    )
    subprocess.run(
        [_NPM_EXECUTABLE, "run", "build"],
        cwd=_VIEWER_DIR,
        check=True,
    )

    if _TARGET_DIR.exists():
        _clear_directory_contents(_TARGET_DIR)
        shutil.copytree(_VIEWER_DIST_DIR, _TARGET_DIR, dirs_exist_ok=True)
    else:
        shutil.copytree(_VIEWER_DIST_DIR, _TARGET_DIR)
    print(f"wrote {_TARGET_DIR}")


if __name__ == "__main__":
    main()
