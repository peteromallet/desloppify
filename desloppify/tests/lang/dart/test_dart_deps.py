"""Tests for Dart dependency graph parsing."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from desloppify.languages.dart.detectors.deps import build_dep_graph


def _write(path: Path, relpath: str, content: str) -> Path:
    file_path = path / relpath
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content)
    return file_path


def test_build_dep_graph_resolves_relative_and_package_self_imports(tmp_path):
    _write(tmp_path, "pubspec.yaml", "name: sample_app\n")
    a = _write(
        tmp_path,
        "lib/a.dart",
        "import 'b.dart';\nimport 'package:sample_app/src/c.dart';\n",
    )
    b = _write(tmp_path, "lib/b.dart", "import 'dart:io';\n")
    c = _write(tmp_path, "lib/src/c.dart", "")

    with patch(
        "desloppify.languages.dart.detectors.deps.get_project_root",
        return_value=tmp_path,
    ):
        graph = build_dep_graph(tmp_path / "lib")

    a_key = str(a.resolve())
    b_key = str(b.resolve())
    c_key = str(c.resolve())
    assert a_key in graph
    assert b_key in graph
    assert c_key in graph
    assert graph[a_key]["imports"] == {b_key, c_key}
    assert graph[b_key]["importers"] == {a_key}
    assert graph[c_key]["importers"] == {a_key}


def test_build_dep_graph_ignores_external_package_imports(tmp_path):
    _write(tmp_path, "pubspec.yaml", "name: sample_app\n")
    main = _write(
        tmp_path,
        "lib/main.dart",
        "import 'package:flutter/material.dart';\nimport 'package:sample_app/lib2.dart';\n",
    )
    lib2 = _write(tmp_path, "lib/lib2.dart", "")

    with patch(
        "desloppify.languages.dart.detectors.deps.get_project_root",
        return_value=tmp_path,
    ):
        graph = build_dep_graph(tmp_path / "lib")

    main_key = str(main.resolve())
    lib2_key = str(lib2.resolve())
    assert graph[main_key]["imports"] == {lib2_key}


def test_build_dep_graph_resolves_self_imports_when_pubspec_has_bom(tmp_path):
    # Windows editors routinely save pubspec.yaml with a UTF-8 BOM; a BOM must
    # not stop the package name from being read, or every self import is lost.
    (tmp_path / "pubspec.yaml").write_bytes(b"\xef\xbb\xbfname: sample_app\n")
    main = _write(
        tmp_path,
        "lib/main.dart",
        "import 'package:sample_app/src/c.dart';\n",
    )
    c = _write(tmp_path, "lib/src/c.dart", "")

    with patch(
        "desloppify.languages.dart.detectors.deps.get_project_root",
        return_value=tmp_path,
    ):
        graph = build_dep_graph(tmp_path / "lib")

    main_key = str(main.resolve())
    c_key = str(c.resolve())
    assert graph[main_key]["imports"] == {c_key}
    assert graph[c_key]["importers"] == {main_key}


def test_build_dep_graph_resolves_bare_relative_imports_against_source_dir(tmp_path):
    # ``import 'center/page.dart'`` is file-relative in Dart, not lib-relative.
    _write(tmp_path, "pubspec.yaml", "name: sample_app\n")
    screen = _write(
        tmp_path,
        "lib/screens/dashboard/screen.dart",
        "import 'center/page.dart';\n",
    )
    page = _write(
        tmp_path,
        "lib/screens/dashboard/center/page.dart",
        "import '../../../data/model.dart';\n",
    )
    model = _write(tmp_path, "lib/data/model.dart", "")

    with patch(
        "desloppify.languages.dart.detectors.deps.get_project_root",
        return_value=tmp_path,
    ):
        graph = build_dep_graph(tmp_path / "lib")

    screen_key = str(screen.resolve())
    page_key = str(page.resolve())
    model_key = str(model.resolve())
    assert graph[screen_key]["imports"] == {page_key}
    assert graph[page_key]["imports"] == {model_key}
    assert graph[model_key]["importers"] == {page_key}
