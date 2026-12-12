"""Stop フック `.claude/hooks/auto-commit.sh` の振る舞いテスト。

一時ディレクトリに作業リポジトリと bare の origin を作り、実フックを bash で実行して検証する。

`newtonx_adk/` はIP保護のため常に除外すべき外部ベンダーディレクトリだが、`.gitignore` へその
除外を追加する前から分岐した古いブランチでは記載が無く、`git add -A` が無視せず誤って
追跡してしまう事象が実際に起きた（dev/2026-11-11、2026-12-11。詳細は
`docs/OPERATIONS/07_デプロイ/7.4_配布パッケージのビルド.md`）。このテストは、ブランチの
`.gitignore` の記載に関わらず `newtonx_adk/` が常に除外されることを確認する。
"""

from __future__ import annotations

import datetime
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest
from _git_hook_test_support import BASH, git

REPO_ROOT = Path(__file__).resolve().parents[2]
HOOK = REPO_ROOT / ".claude" / "hooks" / "auto-commit.sh"
TODAY_BRANCH = f"dev/{datetime.date.today().isoformat()}"

pytestmark = pytest.mark.skipif(BASH is None or not HOOK.exists(), reason="bash と実フックが必要")


@dataclass
class Workspace:
    work: Path
    push_log: Path


def tracked_files(repo: Path) -> list[str]:
    return git(repo, "ls-files").splitlines()


@pytest.fixture
def ws(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Workspace:
    monkeypatch.setenv("GIT_AUTHOR_NAME", "test")
    monkeypatch.setenv("GIT_AUTHOR_EMAIL", "test@example.invalid")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "test")
    monkeypatch.setenv("GIT_COMMITTER_EMAIL", "test@example.invalid")

    bare = tmp_path / "origin.git"
    work = tmp_path / "work"
    push_log = tmp_path / "push.log"

    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True)
    (bare / "hooks" / "pre-receive").write_text(
        f'#!/bin/sh\necho pushed >> "{push_log.as_posix()}"\n', encoding="utf-8", newline="\n"
    )

    work.mkdir()
    git(work, "init", "-q", "-b", TODAY_BRANCH)
    (work / ".claude").mkdir()
    (work / ".claude" / ".git-automation-config").write_text(
        "enabled=true\nbranch_prefix=dev/\n", encoding="utf-8"
    )
    (work / "README.md").write_text("x\n", encoding="utf-8")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "initial")
    git(work, "remote", "add", "origin", f"file:///{bare.as_posix()}")
    git(work, "push", "-q", "-u", "origin", TODAY_BRANCH)
    push_log.unlink(missing_ok=True)  # セットアップ時のpushを消し、フック実行中の分だけ見る

    return Workspace(work=work, push_log=push_log)


def run_hook(ws: Workspace) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [BASH, str(HOOK)],
        cwd=ws.work,
        env={**os.environ},
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )


def test_commits_ordinary_untracked_files(ws: Workspace) -> None:
    (ws.work / "feature.py").write_text("x\n", encoding="utf-8")

    result = run_hook(ws)

    assert result.returncode == 0
    assert "feature.py" in tracked_files(ws.work)
    assert ws.push_log.exists()


def test_never_tracks_newtonx_adk_even_without_a_gitignore_entry(ws: Workspace) -> None:
    """このブランチの .gitignore には newtonx_adk/ の除外記載が無い（古いブランチを想定した
    再現条件）。それでもフックは newtonx_adk/ 配下を追跡しない。"""
    vendor_dir = ws.work / "newtonx_adk"
    vendor_dir.mkdir()
    (vendor_dir / "some_package.whl").write_text("binary-ish\n", encoding="utf-8")
    (ws.work / "feature.py").write_text("x\n", encoding="utf-8")

    result = run_hook(ws)

    assert result.returncode == 0
    files = tracked_files(ws.work)
    assert "feature.py" in files
    assert not any(f.startswith("newtonx_adk/") for f in files)
    # 追跡しないだけで、ローカルのファイル自体は残す(削除しない)
    assert (vendor_dir / "some_package.whl").exists()


def test_does_not_commit_when_only_newtonx_adk_changed(ws: Workspace) -> None:
    """newtonx_adk/ 以外に変更が無ければ、コミット対象が無いため何もしない。"""
    vendor_dir = ws.work / "newtonx_adk"
    vendor_dir.mkdir()
    (vendor_dir / "some_package.whl").write_text("binary-ish\n", encoding="utf-8")

    result = run_hook(ws)

    assert "コミット対象なし" in result.stdout
    assert git(ws.work, "log", "-1", "--format=%s") == "initial"
    assert not ws.push_log.exists()
