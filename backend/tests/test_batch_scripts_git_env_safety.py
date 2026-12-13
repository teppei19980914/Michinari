"""`build.bat`・`release.bat`・`smoke.bat`がgit予約の環境変数名を`set`していないことを保証する。

2026-12-13、これら3ファイルがロックファイルのパスを組むためだけに`set GIT_DIR=...`して
いたことが発覚した。`GIT_DIR`はgit予約の環境変数で、設定すると以降にこのプロセスから
起動する**すべての**git子プロセス（`uv run` → `python` → `pytest` → pytestのテスト
フィクスチャが一時ディレクトリに作る使い捨てリポジトリへの`git`呼び出しを含む）のgit-dirを
強制的にこの値へ差し替える。これにより、テストフィクスチャの`git init --bare`が本物の
リポジトリの`.git`に対して実行され、`core.bare = true`を書き込んで本物のリポジトリを
壊す事故が発生した（ユーザー環境で`git status`等が"fatal: this operation must be run
in a work tree"で失敗する形で発覚）。再発防止のため、同じ誤りを機械的に検出する。
"""

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent

# git自身が特別扱いする環境変数名（参照: git(1) "ENVIRONMENT VARIABLES"）。
# これらをバッチ内で`set`すると、以降に起動する子プロセスのgitがその値を
# 強制的に使うようになり、cwdからの通常のリポジトリ探索を乗っ取ってしまう。
_GIT_RESERVED_ENV_VARS = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_COMMON_DIR",
)


@pytest.mark.parametrize("batch_file", ["build.bat", "release.bat", "smoke.bat"])
def test_batch_script_does_not_leak_git_reserved_env_var(batch_file: str) -> None:
    path = REPO_ROOT / "backend" / batch_file
    text = path.read_text(encoding="utf-8")

    for name in _GIT_RESERVED_ENV_VARS:
        assert f"set {name}=" not in text, (
            f"{batch_file}が `{name}` を set している。git予約の環境変数名のため、"
            "以降に起動するgit子プロセス（uv run経由のpytestが使い捨てリポジトリに"
            "対して行うgit呼び出しを含む）のgit-dirを乗っ取り、本物のリポジトリを"
            "壊しかねない。ロックファイルのパスには別名の変数（例: REPO_GIT_DIR）を使うこと。"
        )
