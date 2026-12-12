"""SessionStart/Stop の各フックを実際にbashで実行してテストするための共通ヘルパー。

`test_session_start_git_hook.py`・`test_auto_commit_hook.py` の両方が使う
（CLAUDE.md DRYの原則＝同じ処理を2箇所に書かない）。
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def find_bash() -> str | None:
    """フックを実行する bash を返す。Windows では PATH 先頭の System32\\bash.exe（WSL の起動器）が
    見つかることがあり、ディストリビューション未導入だと起動できないため、Git for Windows の
    bash を git の場所から優先して探す（フックは Git Bash 前提で書かれている）。"""
    git_exe = shutil.which("git")
    if git_exe:
        candidate = Path(git_exe).resolve().parents[1] / "bin" / "bash.exe"
        if candidate.exists():
            return str(candidate)
    return shutil.which("bash")


BASH = find_bash()


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True, encoding="utf-8"
    )
    return result.stdout.strip()


def git_dir(repo: Path) -> Path:
    return Path(git(repo, "rev-parse", "--git-dir"))


def lock_path(repo: Path) -> Path:
    """`.git`（通常は repo 直下）の絶対パス。フックが `.git/` 配下に置くロック等の
    ファイルを検証するために使う。"""
    d = git_dir(repo)
    return d if d.is_absolute() else repo / d
