"""scripts/build_viewer.py のテスト（開発Todo_Web公開_v1.0 単位7）。

`main()`自体（npm install/build等の外部プロセス呼び出し）はテストせず、OneDrive同期待ちへの
耐性を持たせた削除ロジック（`_remove_with_retry`・`_clear_directory_contents`）のみを検証する
（`backend/tests/test_build_package_archive.py`の`_rmtree_with_retry`テストと同じ観点・同じ
パターン、test-coverage-reviewerレビュー2026-12-03：以前はこのロジックに単体テストが
無かった点の是正）。
"""

from pathlib import Path

import build_viewer
import pytest


def test_remove_with_retry_succeeds_on_first_attempt(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    sleep_calls: list[float] = []
    monkeypatch.setattr(build_viewer.time, "sleep", sleep_calls.append)

    build_viewer._remove_with_retry(lambda: calls.append("removed"), "対象")

    assert calls == ["removed"]
    assert sleep_calls == []


def test_remove_with_retry_succeeds_after_transient_permission_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`_RMDIR_MAX_ATTEMPTS`以内に成功すれば、例外を外へ伝播させないこと。"""
    attempts = {"count": 0}

    def flaky_remove() -> None:
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise PermissionError("アクセスが拒否されました")

    sleep_calls: list[float] = []
    monkeypatch.setattr(build_viewer.time, "sleep", sleep_calls.append)

    build_viewer._remove_with_retry(flaky_remove, "対象")

    assert attempts["count"] == 3
    assert sleep_calls == [
        build_viewer._RMDIR_RETRY_WAIT_SECONDS,
        build_viewer._RMDIR_RETRY_WAIT_SECONDS,
    ]


def test_remove_with_retry_reraises_after_exhausting_all_attempts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def always_fail() -> None:
        raise PermissionError("アクセスが拒否されました")

    sleep_calls: list[float] = []
    monkeypatch.setattr(build_viewer.time, "sleep", sleep_calls.append)

    with pytest.raises(PermissionError):
        build_viewer._remove_with_retry(always_fail, "対象")

    assert len(sleep_calls) == build_viewer._RMDIR_MAX_ATTEMPTS - 1


def test_clear_directory_contents_removes_files_and_subdirectories(tmp_path) -> None:
    (tmp_path / "index.html").write_text("<html></html>", encoding="utf-8")
    assets_dir = tmp_path / "assets"
    assets_dir.mkdir()
    (assets_dir / "index.js").write_text("console.log('x')", encoding="utf-8")

    build_viewer._clear_directory_contents(tmp_path)

    assert list(tmp_path.iterdir()) == []
    assert tmp_path.exists()  # ディレクトリ自体は残す


def test_clear_directory_contents_routes_both_files_and_directories_through_retry(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    """ディレクトリだけでなくファイルの削除も`_remove_with_retry`経由であること（単位7、
    test-coverage-reviewerレビュー2026-12-03：以前はファイル側だけ再試行機構を経由せず
    `child.unlink()`を直接呼んでいた非対称な実装だった点の是正）。再試行の挙動自体は
    上記の`_remove_with_retry`単体テストで検証済みのため、ここでは「ファイル・
    ディレクトリのどちらも同じ再試行経路を通ること」の配線を確認する。"""
    (tmp_path / "index.html").write_text("<html></html>", encoding="utf-8")
    (tmp_path / "assets").mkdir()

    recorded_descriptions: list[str] = []
    original_remove_with_retry = build_viewer._remove_with_retry

    def recording_remove_with_retry(remove, description):
        recorded_descriptions.append(description)
        return original_remove_with_retry(remove, description)

    monkeypatch.setattr(build_viewer, "_remove_with_retry", recording_remove_with_retry)

    build_viewer._clear_directory_contents(tmp_path)

    assert sorted(Path(d).name for d in recorded_descriptions) == ["assets", "index.html"]
    assert list(tmp_path.iterdir()) == []
