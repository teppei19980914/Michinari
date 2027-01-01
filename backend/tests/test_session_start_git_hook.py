"""SessionStart フック `.claude/hooks/session-start-git.sh` の振る舞いテスト。

一時ディレクトリに作業リポジトリ・bare の origin・偽の gh を作り、実フックを bash で実行して
ブランチ判定・push の有無・gh 呼び出し・通信の時間上限を検証する。
origin は `url.<bare>.insteadOf` で GitHub の URL を bare へ向けるため外部通信は発生しない。
偽の gh は `GH_BIN` 経由で差し替え、PR 状態は環境変数で切り替える。

フックは2026-10-07に全面改訂した（暴走の再発防止、`.claude/hooks/session-start-git.sh` の
冒頭コメント参照）。ブランチを決めて切り替えるところまで（A）だけを起動時に同期で行い、
push・PRの確認/作成・削除（B）は起動の完了を待たせず裏で行う。このテストでは、Bの結果を
検証できるよう既定で `GIT_AUTOMATION_SYNC=1`（Bをその場で同期実行する）を渡す。Bが実際に
裏へ切り離されることを確かめるテストだけ、明示的にこれを外す。
"""

import datetime
import os
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

import pytest
from _git_hook_test_support import BASH, git, lock_path

REPO_ROOT = Path(__file__).resolve().parents[2]
HOOK = REPO_ROOT / ".claude" / "hooks" / "session-start-git.sh"

PREV_BRANCH = "dev/2000-01-01"
PREV_BRANCH_2 = "dev/2000-01-02"
TODAY = datetime.date.today().isoformat()

pytestmark = pytest.mark.skipif(BASH is None or not HOOK.exists(), reason="bash と実フックが必要")

FAKE_GH = """#!/usr/bin/env bash
echo "$*" >> "$FAKE_GH_LOG"
case "$1 $2" in
  "auth status") exit 0 ;;
  "pr view")
    if [ -n "${FAKE_GH_SLEEP:-}" ]; then exec sleep "$FAKE_GH_SLEEP"; fi
    printf '%s' "${FAKE_PR_STATE:-}" ;;
  "pr create") echo "https://example.invalid/pull/1" ;;
  *) exit 1 ;;
esac
"""


@dataclass
class Workspace:
    work: Path
    bare: Path
    gh: Path
    gh_log: Path
    push_log: Path


def current_branch(repo: Path) -> str:
    return git(repo, "branch", "--show-current")


def branches(repo: Path) -> list[str]:
    return git(repo, "branch", "--format=%(refname:short)").split()


def commit_file(repo: Path, name: str) -> None:
    (repo / name).write_text("x\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", f"add {name}")


def make_branch(repo: Path, name: str, *, push: bool = False) -> None:
    git(repo, "branch", name)
    if push:
        git(repo, "push", "-q", "-u", "origin", name)


@pytest.fixture
def ws(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Workspace:
    monkeypatch.setenv("GIT_AUTHOR_NAME", "test")
    monkeypatch.setenv("GIT_AUTHOR_EMAIL", "test@example.invalid")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "test")
    monkeypatch.setenv("GIT_COMMITTER_EMAIL", "test@example.invalid")

    # フックは origin の URL に github.com を含むことを要求するため、パスに含めて判定を通す
    bare = tmp_path / "github.com" / "origin.git"
    bare.parent.mkdir()
    work = tmp_path / "work"
    gh = tmp_path / "fakegh"
    gh.write_text(FAKE_GH, encoding="utf-8", newline="\n")
    gh.chmod(0o755)
    push_log = tmp_path / "push.log"

    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True)
    # 受信時に記録する（push が実際に起きたかを確認するため）
    (bare / "hooks" / "pre-receive").write_text(
        f'#!/bin/sh\necho pushed >> "{push_log.as_posix()}"\n', encoding="utf-8", newline="\n"
    )

    work.mkdir()
    git(work, "init", "-q", "-b", "main")
    (work / ".claude").mkdir()
    (work / ".claude" / ".git-automation-config").write_text(
        "enabled=true\nbranch_prefix=dev/\nbase_branch=main\n", encoding="utf-8"
    )
    commit_file(work, "README.md")
    git(work, "remote", "add", "origin", f"file:///{bare.as_posix()}")
    git(work, "push", "-q", "-u", "origin", "main")

    return Workspace(work=work, bare=bare, gh=gh, gh_log=tmp_path / "gh.log", push_log=push_log)


def run_hook(ws: Workspace, **env: str) -> subprocess.CompletedProcess[str]:
    base_env = {
        **os.environ,
        "GH_BIN": str(ws.gh),
        "FAKE_GH_LOG": str(ws.gh_log),
        "FAKE_PR_STATE": "",
        "NET_TIMEOUT": "10",
        # 既定ではBをその場で同期実行し、結果を検証できるようにする（下記docstring参照）。
        "GIT_AUTOMATION_SYNC": "1",
    }
    return subprocess.run(
        [BASH, str(HOOK)],
        cwd=ws.work,
        env={**base_env, **env},
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
    )


def wait_for(predicate, *, timeout_seconds: float = 20.0, interval_seconds: float = 0.5) -> bool:
    """条件が満たされるまで待つ（裏で動く処理の完了をポーリングで確認するため）。"""
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval_seconds)
    return predicate()


def test_disabled_config_does_nothing(ws: Workspace) -> None:
    (ws.work / ".claude" / ".git-automation-config").write_text("enabled=false\n", encoding="utf-8")

    result = run_hook(ws)

    assert result.returncode == 0
    assert "Git Automation" not in result.stdout
    assert current_branch(ws.work) == "main"
    assert not ws.gh_log.exists()


def test_creates_today_branch_when_no_previous_branch(ws: Workspace) -> None:
    result = run_hook(ws)

    assert result.returncode == 0
    assert current_branch(ws.work) == f"dev/{TODAY}"
    assert f"当日ブランチ dev/{TODAY} を作成" in result.stdout


def test_stays_on_unmerged_previous_branch(ws: Workspace) -> None:
    make_branch(ws.work, PREV_BRANCH)

    result = run_hook(ws, FAKE_PR_STATE="OPEN")

    assert current_branch(ws.work) == PREV_BRANCH
    assert f"dev/{TODAY}" not in branches(ws.work)
    assert "作業中と判断" in result.stdout
    assert "pr view" in ws.gh_log.read_text(encoding="utf-8")


def test_stays_on_the_branch_already_checked_out_among_several_unmerged(ws: Workspace) -> None:
    """前日ブランチが複数残っていても、起動時のブランチがその1つならチェックアウトしない
    （暴走の再発防止：切り替えは起動につき最大1回。2026-10-07の事象の回帰テスト）。
    他方のブランチには一切触れていないこと（先端が変わっていないこと）もあわせて確認する。
    起動時のブランチ（`PREV_BRANCH_2`）が候補の中で最新であるため「居座り」警告
    （2026-12-24対策）は出ないが、日付が古い（2000年）ため古さの警告は出ることも確認する。
    """
    make_branch(ws.work, PREV_BRANCH)
    make_branch(ws.work, PREV_BRANCH_2)
    git(ws.work, "checkout", "-q", PREV_BRANCH_2)
    other_branch_tip_before = git(ws.work, "rev-parse", PREV_BRANCH)

    result = run_hook(ws, FAKE_PR_STATE="OPEN")

    assert current_branch(ws.work) == PREV_BRANCH_2
    assert git(ws.work, "rev-parse", PREV_BRANCH) == other_branch_tip_before
    assert "作業中と判断し dev/2000-01-02" in result.stdout
    assert "居座らず" not in result.stdout
    assert "日前の日付のブランチ" in result.stdout


def test_warns_when_continuing_on_a_branch_far_older_than_today(ws: Workspace) -> None:
    """継続先ブランチの日付が今日から大きく離れている場合、警告を出す（2026-12-11・
    2026-12-24に、マージ済みブランチへの孤立コミットが原因で何日・何ヶ月も気づかれずに
    作業基点であり続けた事象の再発防止。PREV_BRANCH は dev/2000-01-01 で常に閾値を超える）。
    """
    make_branch(ws.work, PREV_BRANCH)

    result = run_hook(ws, FAKE_PR_STATE="OPEN")

    assert current_branch(ws.work) == PREV_BRANCH
    assert "警告" in result.stdout
    assert "日前の日付のブランチ" in result.stdout


def test_does_not_warn_when_continuing_on_a_recent_branch(ws: Workspace) -> None:
    """閾値未満なら警告は出さない（通常の日次継続では毎回ノイズにならないようにする）。"""
    yesterday = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    recent_branch = f"dev/{yesterday}"
    make_branch(ws.work, recent_branch)

    result = run_hook(ws, FAKE_PR_STATE="OPEN")

    assert current_branch(ws.work) == recent_branch
    assert "警告" not in result.stdout


def test_switches_to_the_newer_unmerged_branch_when_an_older_one_is_checked_out(
    ws: Workspace,
) -> None:
    """起動時のブランチが未マージの前日ブランチの中で「古い方」だった場合、そこに居座らず
    最新の未マージブランチへ切り替える（2026-12-24の事故の回帰テスト。原因は
    セッション間・worktree間での想定外のチェックアウトだったが、ここでは起動時のブランチが
    古い方である状況そのものを直接再現して検証する）。
    """
    make_branch(ws.work, PREV_BRANCH)
    make_branch(ws.work, PREV_BRANCH_2)
    git(ws.work, "checkout", "-q", PREV_BRANCH)

    result = run_hook(ws, FAKE_PR_STATE="OPEN")

    assert current_branch(ws.work) == PREV_BRANCH_2
    assert "警告" in result.stdout
    assert PREV_BRANCH in result.stdout and PREV_BRANCH_2 in result.stdout
    assert "作業中と判断し dev/2000-01-02" in result.stdout


def test_reconsiders_a_mergeable_marked_branch_once_new_commits_land_on_it(
    ws: Workspace,
) -> None:
    """「マージ済みだが今チェックアウト中」の印（mark_mergeable）を付けたブランチでも、
    その後に新しいコミットが積まれれば、次回起動時に印を無効とみなして作業継続の候補へ
    戻す（2026-12-27の事故の回帰テスト。同一ブランチ名で複数PRを順に重ねる運用で、印が
    コミットの更新を検知できず、本来継続すべき最新の作業ブランチが候補から外れ、残って
    いた別の古いブランチへ切り替わってしまった）。
    """
    make_branch(ws.work, PREV_BRANCH)
    make_branch(ws.work, PREV_BRANCH_2, push=True)
    git(ws.work, "checkout", "-q", PREV_BRANCH_2)

    first = run_hook(ws, FAKE_PR_STATE="MERGED")
    assert current_branch(ws.work) == PREV_BRANCH_2
    assert "削除を見送ります" in first.stdout

    # 印を付けた後も同じブランチで作業が継続し、新しいコミットが積まれた状況を再現する。
    commit_file(ws.work, "extra.txt")

    second = run_hook(ws, FAKE_PR_STATE="MERGED")

    assert current_branch(ws.work) == PREV_BRANCH_2
    assert PREV_BRANCH_2 in branches(ws.work)
    assert "居座らず" not in second.stdout
    assert "作業中と判断し dev/2000-01-02" in second.stdout


def test_does_not_fall_back_to_an_unrelated_stale_branch_when_orig_branch_is_mergeable(
    ws: Workspace,
) -> None:
    """起動時のブランチが「マージ済みと確認済み」(mark_mergeable) の場合、無関係な別の
    古いブランチがEFFECTIVE_PREV_BRANCHESに残っていても、そちらへ継続してはならない
    （2027-01-01の事故の回帰テスト。dev/2026-12-30がmark_mergeableで除外された結果、
    51日前・mainから349コミット乖離していたdev/2026-11-11が「唯一残った候補」として
    繰り上がり選ばれた）。PREV_BRANCH は本物の未マージ差分を持たせ、2回目の起動後も
    削除されずに残ることを確認し、「無関係な古いブランチには触れない」ことも検証する。
    """
    make_branch(ws.work, PREV_BRANCH)
    git(ws.work, "checkout", "-q", PREV_BRANCH)
    commit_file(ws.work, "unrelated_unmerged.txt")
    git(ws.work, "checkout", "-q", "main")

    make_branch(ws.work, PREV_BRANCH_2, push=True)
    git(ws.work, "checkout", "-q", PREV_BRANCH_2)

    first = run_hook(ws, FAKE_PR_STATE="MERGED")
    assert current_branch(ws.work) == PREV_BRANCH_2
    assert "削除を見送ります" in first.stdout  # PREV_BRANCH_2がmark_mergeableされる

    second = run_hook(ws, FAKE_PR_STATE="MERGED")

    assert current_branch(ws.work) == f"dev/{TODAY}"
    assert PREV_BRANCH_2 not in branches(ws.work)  # mark_mergeable済みなので削除される
    assert PREV_BRANCH in branches(ws.work)  # 本物の未マージ差分は消さない
    assert "当日ブランチ" in second.stdout and "を作成" in second.stdout
    assert "起動時のブランチ" in second.stdout and "進みます" in second.stdout


def test_commits_wip_only_on_the_branch_it_belongs_to(ws: Workspace) -> None:
    """未コミット変更は、起動時のブランチにだけコミットする。チェックアウトしていない
    他の前日ブランチには（作業ツリーを持たないため）コミットが起きないことを確認する。
    """
    make_branch(ws.work, PREV_BRANCH)
    make_branch(ws.work, PREV_BRANCH_2)
    git(ws.work, "checkout", "-q", PREV_BRANCH_2)
    (ws.work / "untracked.txt").write_text("x\n", encoding="utf-8")
    other_branch_tip_before = git(ws.work, "rev-parse", PREV_BRANCH)

    run_hook(ws, FAKE_PR_STATE="OPEN")

    assert "chore: auto-commit on session start" in git(ws.work, "log", "-1", "--format=%s")
    assert current_branch(ws.work) == PREV_BRANCH_2
    assert git(ws.work, "rev-parse", PREV_BRANCH) == other_branch_tip_before


def test_merge_and_today_branch_creation_take_one_more_session_each(ws: Workspace) -> None:
    """マージ済みと確認できても、今チェックアウト中のブランチはその場では削除しない
    （`test_does_not_delete_the_branch_currently_checked_out`）。削除・当日ブランチの作成は、
    次回の起動（このブランチから離れた回）まで1回遅れる（承認済みのトレードオフ。
    `.claude/hooks/session-start-git.sh` 冒頭コメント）。デッドロック（唯一残った前日ブランチが
    『マージ済みだが今チェックアウト中』を理由に、次回もまた同じブランチへ留まり続けて
    永久に削除できなくなること）が起きないことを、1回目・2回目の両方で確認する。
    """
    make_branch(ws.work, PREV_BRANCH, push=True)

    first = run_hook(ws, FAKE_PR_STATE="MERGED")
    assert current_branch(ws.work) == PREV_BRANCH
    assert PREV_BRANCH in branches(ws.work)  # 今チェックアウト中のため、1回目では削除しない
    assert "削除を見送ります" in first.stdout

    # 2回目：マージ済みの印が付いているため、このブランチへは留まらず当日ブランチを作る。
    # チェックアウトから外れたことで、片付けが同じ回のうちに削除まで終える（同期実行のため）。
    # FAKE_PR_STATE は偽のghが状態を覚えないためのテスト上の都合で、1回目と同じ値を渡す
    # （実際のGitHubでは、マージ済みのPRが未マージに戻ることはない）。
    second = run_hook(ws, FAKE_PR_STATE="MERGED")
    assert current_branch(ws.work) == f"dev/{TODAY}"
    assert f"当日ブランチ dev/{TODAY} を作成" in second.stdout
    assert PREV_BRANCH not in branches(ws.work)
    assert "ブランチ削除" in second.stdout


def test_keeps_merged_branch_that_has_commits_outside_base(ws: Workspace) -> None:
    make_branch(ws.work, PREV_BRANCH, push=True)
    git(ws.work, "checkout", "-q", PREV_BRANCH)
    commit_file(ws.work, "extra.txt")

    result = run_hook(ws, FAKE_PR_STATE="MERGED")

    assert PREV_BRANCH in branches(ws.work)
    assert current_branch(ws.work) == PREV_BRANCH
    assert "基準ブランチに無い変更が残っています" in result.stdout


def test_deletes_branch_whose_whole_diff_was_squash_merged_under_a_different_commit(
    ws: Workspace,
) -> None:
    """GitHubの「Squash and merge」で前日ブランチの複数コミットが基準ブランチ上の1コミットに
    まとまった場合、コミット単位でしか比較しない通常の判定（`git cherry`）では、基準ブランチ側に
    一致するコミットが1つも無いため「未取り込み」に見えてしまう（2026-12-29、PR#127で
    squashマージ済みのdev/2026-10-29が、後から同名ブランチのPR#177として再度開かれコンフリクト
    だらけになった事故の再現）。ブランチ全体の差分のパッチIDが基準ブランチ上の1コミットと
    一致すれば、マージ済みとして削除できることを確認する。
    """
    make_branch(ws.work, PREV_BRANCH, push=True)
    git(ws.work, "checkout", "-q", PREV_BRANCH)
    commit_file(ws.work, "feature.txt")

    # 基準ブランチ側に、ブランチの差分と同一パッチIDを持つ「squashマージ」コミットを用意する
    # （`create_pr` のPRタイトル規約 "<branch>: 日次変更" を含むコミットメッセージにする）。
    git(ws.work, "checkout", "-q", "main")
    commit_file(ws.work, "feature.txt")
    git(ws.work, "commit", "--amend", "-q", "-m", f"{PREV_BRANCH}: 日次変更 (#1)")
    git(ws.work, "push", "-q", "origin", "main")

    first = run_hook(ws, FAKE_PR_STATE="MERGED")
    assert current_branch(ws.work) == PREV_BRANCH
    assert "削除を見送ります" in first.stdout

    second = run_hook(ws, FAKE_PR_STATE="MERGED")
    assert current_branch(ws.work) == f"dev/{TODAY}"
    assert PREV_BRANCH not in branches(ws.work)
    assert "ブランチ削除" in second.stdout


def test_does_not_delete_the_branch_currently_checked_out(ws: Workspace) -> None:
    """マージ済みと確認できても、今チェックアウトしているブランチは削除しない
    （`git branch -D` が失敗するうえ、作業中の可能性があるため）。"""
    make_branch(ws.work, PREV_BRANCH, push=True)
    git(ws.work, "checkout", "-q", PREV_BRANCH)

    result = run_hook(ws, FAKE_PR_STATE="MERGED")

    assert PREV_BRANCH in branches(ws.work)
    assert current_branch(ws.work) == PREV_BRANCH
    assert "削除を見送ります" in result.stdout


def test_does_not_push_when_nothing_is_ahead(ws: Workspace) -> None:
    make_branch(ws.work, PREV_BRANCH, push=True)
    # セットアップ時の push で記録された分を消し、フック実行中の push だけを見る
    ws.push_log.unlink(missing_ok=True)

    run_hook(ws, FAKE_PR_STATE="OPEN")

    assert not ws.push_log.exists()


def test_pushes_when_previous_branch_is_ahead_of_upstream(ws: Workspace) -> None:
    make_branch(ws.work, PREV_BRANCH, push=True)
    git(ws.work, "checkout", "-q", PREV_BRANCH)
    commit_file(ws.work, "extra.txt")

    run_hook(ws, FAKE_PR_STATE="OPEN")

    assert ws.push_log.exists()


def test_network_calls_are_time_limited(ws: Workspace) -> None:
    make_branch(ws.work, PREV_BRANCH, push=True)

    start = time.monotonic()
    # 上限は gh の起動時間（約1秒）より長くし、sleep 中の pr view だけを打ち切る
    result = run_hook(ws, FAKE_GH_SLEEP="120", NET_TIMEOUT="5")
    elapsed = time.monotonic() - start

    # 上限が効かなければ gh pr view の sleep 120 秒を待つ。上限で打ち切られ PR 作成経路へ進む
    assert elapsed < 100
    assert "PR 作成" in result.stdout


def test_cleanup_runs_in_the_background_without_blocking_startup(ws: Workspace) -> None:
    """既定（GIT_AUTOMATION_SYNC を渡さない）では、片付け（B）は起動の完了を待たせない。
    gh の呼び出しが長時間かかっても、起動自体はすぐ終わり、結果は後から裏ログに記録される。
    """
    make_branch(ws.work, PREV_BRANCH, push=True)

    start = time.monotonic()
    result = run_hook(ws, FAKE_GH_SLEEP="40", NET_TIMEOUT="30", GIT_AUTOMATION_SYNC="")
    elapsed = time.monotonic() - start

    # 起動自体は、gh の sleep(40秒)やNET_TIMEOUT(30秒)を待たずに終わる。
    # このマシンでの外部コマンド起動オーバーヘッドは一定ではなく、他のテストと合わせて
    # 実行すると（プロセス数の蓄積等で）単体実行時より大きく振れる（実測で最大11秒程度）。
    # 上限はその振れに十分な余裕を持たせつつ、sleepより大きく小さく保つことで
    # 「待たずに終わる」ことの検出力を維持する（FAKE_GH_SLEEPを2/4/8/16秒と変えても
    # elapsedが追従しないことから、実際のブロッキングではなく起動オーバーヘッドだと確認済み）。
    assert elapsed < 20
    assert current_branch(ws.work) == PREV_BRANCH
    # この時点ではまだ裏の処理中のため、PR作成の結果は起動の出力には出ていない
    assert "PR 作成" not in result.stdout

    # 裏の sleep(40秒)が終わるまで待てるよう、wait_for の既定20秒より長めに取る
    cleanup_log = lock_path(ws.work) / "git-automation-cleanup.log"
    assert wait_for(
        lambda: cleanup_log.exists() and "PR 作成" in cleanup_log.read_text(encoding="utf-8"),
        timeout_seconds=60.0,
    )
    # 裏の処理が終わればロックは解放される
    assert wait_for(
        lambda: not (lock_path(ws.work) / "git-automation.lock").exists(),
        timeout_seconds=60.0,
    )


def test_concurrent_run_is_skipped_while_lock_is_held(ws: Workspace) -> None:
    lock = lock_path(ws.work) / "git-automation.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text(f"999999 {int(time.time())}\n", encoding="utf-8", newline="")

    result = run_hook(ws)

    assert "別の実行が進行中のためスキップ" in result.stdout
    assert current_branch(ws.work) == "main"
    assert not ws.gh_log.exists()


def test_stale_lock_is_reclaimed(ws: Workspace) -> None:
    """古いロック（既定10分以上）は、前回の実行が異常終了した残骸とみなして取り直す。"""
    lock = lock_path(ws.work) / "git-automation.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text("999999 0\n", encoding="utf-8", newline="")  # epoch 0 = 確実に期限切れ

    result = run_hook(ws)

    assert "別の実行が進行中のためスキップ" not in result.stdout
    assert current_branch(ws.work) == f"dev/{TODAY}"


def test_proceeds_with_local_branch_management_when_gh_is_unusable(ws: Workspace) -> None:
    """gh が使えなくても、ローカルだけで完結するブランチの作成・切り替えは行う
    （push・PRの管理だけが対象外になる。gh 未導入でも開発を止めない）。
    """
    make_branch(ws.work, PREV_BRANCH)

    result = run_hook(ws, GH_BIN="/no/such/gh-binary")

    assert "初回セットアップが必要な場合があります" in result.stdout
    assert "gh が使えないため" in result.stdout
    assert current_branch(ws.work) == PREV_BRANCH
    assert not ws.gh_log.exists()


def test_checkout_lock_is_cleared_after_checkout(ws: Workspace) -> None:
    """checkout中に一時的に作る CHECKOUT_LOCK_FILE は、フック終了後には残らない
    （build.bat/release.bat 側が待ち続けないようにするため）。"""
    make_branch(ws.work, PREV_BRANCH)

    run_hook(ws, FAKE_PR_STATE="OPEN")

    assert not (lock_path(ws.work) / "git-automation-checkout.lock").exists()


def test_waits_briefly_when_build_lock_is_held(ws: Workspace) -> None:
    """build.bat/release.bat が作業ツリーを読んでいる間（build-in-progress.lock）は、
    checkout を少し待つ。放置された残骸ではなく「現在進行中」とみなせる新しいロックの場合。
    待っても解放されなければ、ブロックしたままにはせず進む（セッション開始が永久に
    止まらないようにする）。2026-12-12、逆方向（checkout中にbuild.batが読む）の競合で
    「指定されたファイルが見つかりません」が実際に発生した事象の再発防止。"""
    make_branch(ws.work, PREV_BRANCH)
    build_lock = lock_path(ws.work) / "build-in-progress.lock"
    build_lock.write_text(f"{int(time.time())}\n", encoding="utf-8")

    start = time.monotonic()
    result = run_hook(ws, FAKE_PR_STATE="OPEN", CHECKOUT_WAIT_SECONDS="1")
    elapsed = time.monotonic() - start

    assert "実行中のようです" in result.stdout
    assert elapsed >= 1.0
    # 待っても解放されなければ、ブロックせずに進む
    assert current_branch(ws.work) == PREV_BRANCH


def test_does_not_wait_for_a_stale_build_lock(ws: Workspace) -> None:
    """build-in-progress.lock が既定の失効時間より古ければ、前回の異常終了の残骸とみなして
    待たずに進む（build.bat/release.bat が削除に失敗してロックを残したまま終わった場合に、
    その後のセッション開始を永久に遅らせないため）。"""
    make_branch(ws.work, PREV_BRANCH)
    build_lock = lock_path(ws.work) / "build-in-progress.lock"
    build_lock.write_text("0\n", encoding="utf-8")  # epoch 0 = 確実に期限切れ

    start = time.monotonic()
    result = run_hook(
        ws, FAKE_PR_STATE="OPEN", CHECKOUT_WAIT_SECONDS="30", BUILD_LOCK_STALE_SECONDS="60"
    )
    elapsed = time.monotonic() - start

    assert "実行中のようです" not in result.stdout
    assert elapsed < 10
    assert current_branch(ws.work) == PREV_BRANCH
