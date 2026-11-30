"""detect_python_security passes absolute --exclude paths to bandit, also when the file list is relative."""

from __future__ import annotations

from pathlib import Path

from desloppify.base.discovery.source import set_exclusions
from desloppify.base.runtime_state import runtime_scope
from desloppify.languages.python import _security as security_mod
from desloppify.languages.python.detectors.bandit_adapter import BanditRunStatus, BanditScanResult


def test_relative_files_give_absolute_exclude_dirs(tmp_path, monkeypatch):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("x = 1\n")
    (tmp_path / "vendor").mkdir()
    (tmp_path / "vendor" / "b.py").write_text("y = 1\n")
    monkeypatch.chdir(tmp_path)
    seen = {}

    def fake_bandit(path, zone_map, *, exclude_dirs=None, skip_tests=None):
        seen["path"], seen["exclude_dirs"] = path, exclude_dirs
        return BanditScanResult(entries=[], files_scanned=0, status=BanditRunStatus(state="ok"))

    monkeypatch.setattr(security_mod, "detect_with_bandit", fake_bandit)
    with runtime_scope():
        set_exclusions(["vendor"])
        security_mod.detect_python_security(["src/a.py", "vendor/b.py"], None)
    excludes = seen["exclude_dirs"]
    assert str((tmp_path / "vendor").resolve()) in excludes
    assert all(Path(p).is_absolute() for p in excludes)
